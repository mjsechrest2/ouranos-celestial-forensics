#!/usr/bin/env python3
"""
OURANOS Scalable Multi-Archive Vetting Pipeline (v1.0)
Resumable, chunked, rate-limit-aware cross-match engine scaling from shortlist
batches up to the full 7,596-candidate unified registry.

Design guarantees:
- Pure Python standard library (zero pip dependencies).
- Atomic resumable JSON checkpointing keyed by Gaia source_id.
- Per-archive provenance timestamps (UTC ISO-8601), endpoint, and status.
- Graceful DR4 -> DR3 gaia_source fallback (explicitly tagged, never mixed silently).
- Zero fabricated values when any external endpoint is unreachable or empty.
- Deterministic, transparent tiering rules aligned with OURANOS standing audit policy.
"""

from __future__ import annotations

import datetime as _dt
import json
import math
import os
import random
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

USER_AGENT = (
    "Mozilla/5.0 (compatible; Google-Agent; "
    "+https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
)

GAIA_TAP_URL = "https://gea.esac.esa.int/tap-server/tap/sync"
SIMBAD_SCRIPT_URLS = (
    "https://simbad.cds.unistra.fr/simbad/sim-script",
    "https://simbad.u-strasbg.fr/simbad/sim-script",
)
VIZIER_ASU_URL = "https://vizier.cds.unistra.fr/viz-bin/asu-tsv"

RETRYABLE_HTTP_CODES = {429, 500, 502, 503, 504}
KNOWN_SIMBAD_BINARY_OR_VAR_TOKENS = (
    "SB*", "EB*", "Ecl", "Bin", "**", "CV*", "XR*", "LMX", "HMX", "BY*", "RS*",
    "V*", "Al*", "bL*", "WU*", "El*", "SY*", "WR*",
)


def utc_now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def chunked(items: Sequence[Any], size: int) -> List[List[Any]]:
    if size <= 0:
        raise ValueError("chunk size must be positive")
    return [list(items[i : i + size]) for i in range(0, len(items), size)]


def atomic_write_json(path: str, data: Any) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".ouranos_tmp_", suffix=".json", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=False)
            f.write("\n")
        os.replace(tmp_path, path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def load_checkpoint(path: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        return {
            "schema": "ouranos_vetting_checkpoint_v1",
            "created_utc": utc_now_iso(),
            "updated_utc": utc_now_iso(),
            "targets": {},
        }
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("schema", "ouranos_vetting_checkpoint_v1")
    data.setdefault("targets", {})
    return data


def save_checkpoint(path: str, ckpt: Dict[str, Any]) -> None:
    ckpt["updated_utc"] = utc_now_iso()
    atomic_write_json(path, ckpt)


def _http_fetch_with_backoff(
    req_factory: Callable[[], urllib.request.Request],
    *,
    timeout: int = 60,
    max_retries: int = 3,
    base_delay: float = 2.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> bytes:
    last_err: Optional[Exception] = None
    for attempt in range(max_retries):
        try:
            req = req_factory()
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in RETRYABLE_HTTP_CODES and attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt) + random.uniform(0.0, 0.75)
                sleep_fn(delay)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last_err = e
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt) + random.uniform(0.0, 0.75)
                sleep_fn(delay)
                continue
            raise
    assert last_err is not None
    raise last_err


def gaia_tap_query(
    adql: str,
    *,
    timeout: int = 60,
    max_retries: int = 3,
    base_delay: float = 2.5,
    tap_url: str = GAIA_TAP_URL,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> List[Dict[str, Any]]:
    def make_req() -> urllib.request.Request:
        payload = urllib.parse.urlencode({
            "REQUEST": "doQuery",
            "LANG": "ADQL",
            "FORMAT": "json",
            "QUERY": adql,
        }).encode("utf-8")
        return urllib.request.Request(tap_url, data=payload, headers={"User-Agent": USER_AGENT})

    raw = _http_fetch_with_backoff(
        make_req, timeout=timeout, max_retries=max_retries, base_delay=base_delay, sleep_fn=sleep_fn
    )
    parsed = json.loads(raw.decode("utf-8"))
    cols = [m["name"] for m in parsed.get("metadata", [])]
    return [dict(zip(cols, row)) for row in parsed.get("data", [])]


def fetch_gaia_source_with_fallback(
    source_ids: Sequence[str],
    *,
    query_fn: Callable[..., List[Dict[str, Any]]] = gaia_tap_query,
) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Any]]:
    """
    Fetch astrometry/photometry/GSP-Phot parameters from gaiadr4.gaia_source,
    falling back gracefully to gaiadr3.gaia_source if DR4 returns 503/error.
    """
    if not source_ids:
        return {}, {"status": "EMPTY", "endpoint": "none", "fetched_utc": utc_now_iso()}

    ids_csv = ",".join(str(s) for s in source_ids)
    dr4_sql = (
        "SELECT source_id, ra, dec, parallax, parallax_error, parallax_over_error, "
        "pmra, pmdec, ruwe, astrometric_excess_noise_sig, ipd_frac_multi_peak, "
        "phot_g_mean_mag, bp_rp, phot_bp_rp_excess_factor, radial_velocity, "
        "radial_velocity_error, rv_nb_transits, non_single_star, phot_variable_flag, "
        "teff_gspphot, logg_gspphot, mh_gspphot, ag_gspphot "
        f"FROM gaiadr4.gaia_source WHERE source_id IN ({ids_csv})"
    )
    dr3_sql = (
        "SELECT source_id, ra, dec, parallax, parallax_error, parallax_over_error, "
        "pmra, pmdec, ruwe, astrometric_excess_noise_sig, ipd_frac_multi_peak, "
        "phot_g_mean_mag, bp_rp, phot_bp_rp_excess_factor, radial_velocity, "
        "radial_velocity_error, rv_nb_transits, non_single_star, phot_variable_flag, "
        "teff_gspphot, logg_gspphot, mh_gspphot, ag_gspphot "
        f"FROM gaiadr3.gaia_source WHERE source_id IN ({ids_csv})"
    )
    # Try DR4 first
    try:
        rows = query_fn(dr4_sql, max_retries=2)
        mapped = {str(r["source_id"]): r for r in rows}
        return mapped, {
            "status": "OK",
            "release": "DR4",
            "endpoint": "gaiadr4.gaia_source",
            "rows": len(rows),
            "fetched_utc": utc_now_iso(),
        }
    except Exception as dr4_err:
        # Explicit fallback to DR3 (tagged as DR3_FALLBACK)
        try:
            rows = query_fn(dr3_sql, max_retries=2)
            mapped = {str(r["source_id"]): r for r in rows}
            return mapped, {
                "status": "OK_FALLBACK",
                "release": "DR3_FALLBACK",
                "endpoint": "gaiadr3.gaia_source",
                "dr4_error": str(dr4_err)[:180],
                "rows": len(rows),
                "fetched_utc": utc_now_iso(),
            }
        except Exception as dr3_err:
            return {}, {
                "status": "UNAVAILABLE",
                "release": None,
                "endpoint": "gaiadr4/gaiadr3.gaia_source",
                "dr4_error": str(dr4_err)[:180],
                "dr3_error": str(dr3_err)[:180],
                "fetched_utc": utc_now_iso(),
            }


def fetch_gaia_table_map(
    table: str,
    columns: str,
    source_ids: Sequence[str],
    *,
    query_fn: Callable[..., List[Dict[str, Any]]] = gaia_tap_query,
) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Any]]:
    if not source_ids:
        return {}, {"status": "EMPTY", "endpoint": table, "fetched_utc": utc_now_iso()}
    ids_csv = ",".join(str(s) for s in source_ids)
    sql = f"SELECT {columns} FROM {table} WHERE source_id IN ({ids_csv})"
    try:
        rows = query_fn(sql, max_retries=2)
        return {str(r["source_id"]): r for r in rows}, {
            "status": "OK",
            "endpoint": table,
            "rows": len(rows),
            "fetched_utc": utc_now_iso(),
        }
    except Exception as err:
        return {}, {
            "status": "UNAVAILABLE",
            "endpoint": table,
            "error": str(err)[:180],
            "fetched_utc": utc_now_iso(),
        }


def query_simbad_cone(
    ra_deg: float,
    dec_deg: float,
    radius_arcsec: float = 10.0,
    *,
    timeout: int = 20,
) -> Dict[str, Any]:
    """Query CDS SIMBAD sim-script cone search; returns structured dict with provenance."""
    script = (
        "output console=off script=off\n"
        'format object "%IDLIST(1)|%OTYPE(S)|%SP| %BIBCODELIST(1)"\n'
        f"query coo {ra_deg:.6f} {dec_deg:+.6f} radius={radius_arcsec:.1f}s\n"
    )
    last_err: Optional[str] = None
    for url in SIMBAD_SCRIPT_URLS:
        try:
            def make_req() -> urllib.request.Request:
                body = urllib.parse.urlencode({"script": script}).encode("utf-8")
                return urllib.request.Request(url, data=body, headers={"User-Agent": USER_AGENT})

            raw = _http_fetch_with_backoff(make_req, timeout=timeout, max_retries=2, base_delay=1.0)
            text = raw.decode("utf-8", errors="replace")
            matches: List[Dict[str, str]] = []
            for line in text.splitlines():
                line = line.strip()
                if not line or line.startswith("::") or line.startswith("No astronomical") or "|" not in line:
                    continue
                parts = [p.strip() for p in line.split("|")]
                if len(parts) >= 2 and parts[0]:
                    matches.append({
                        "main_id": parts[0],
                        "otype": parts[1] if len(parts) > 1 else "",
                        "sp_type": parts[2] if len(parts) > 2 else "",
                        "bibcodes": parts[3] if len(parts) > 3 else "",
                    })
            return {
                "status": "OK",
                "endpoint": url,
                "radius_arcsec": radius_arcsec,
                "match_count": len(matches),
                "matches": matches[:5],
                "fetched_utc": utc_now_iso(),
            }
        except Exception as e:
            last_err = str(e)[:180]
    return {
        "status": "UNAVAILABLE",
        "endpoint": SIMBAD_SCRIPT_URLS[0],
        "radius_arcsec": radius_arcsec,
        "error": last_err,
        "matches": [],
        "fetched_utc": utc_now_iso(),
    }


def query_vizier_catalog_cone(
    catalog: str,
    ra_deg: float,
    dec_deg: float,
    radius_arcsec: float = 5.0,
    out_cols: str = "*",
    *,
    timeout: int = 20,
) -> Dict[str, Any]:
    """Query CDS VizieR asu-tsv for 2MASS (II/246/out) or AllWISE (II/328/allwise)."""
    params = {
        "-source": catalog,
        "-c": f"{ra_deg:.6f} {dec_deg:+.6f}",
        "-c.rs": f"{radius_arcsec:.1f}",
        "-out": out_cols,
        "-out.max": "3",
    }
    url = f"{VIZIER_ASU_URL}?{urllib.parse.urlencode(params)}"
    try:
        def make_req() -> urllib.request.Request:
            return urllib.request.Request(url, headers={"User-Agent": USER_AGENT})

        raw = _http_fetch_with_backoff(make_req, timeout=timeout, max_retries=2, base_delay=1.0)
        lines = [ln for ln in raw.decode("utf-8", errors="replace").splitlines() if ln and not ln.startswith("#")]
        if len(lines) < 3:
            return {
                "status": "OK",
                "catalog": catalog,
                "match_count": 0,
                "best": None,
                "fetched_utc": utc_now_iso(),
            }
        headers = [h.strip() for h in lines[0].split("\t")]
        # lines[1] is units, lines[2] is dashed separator in some ASU responses; skip non-data
        data_lines = []
        for ln in lines[1:]:
            if re.match(r"^[-\s\t]+$", ln):
                continue
            if any(tok in ln for tok in ("deg", "mag", "arcsec", "mas")) and not re.search(r"\d+\.\d+", ln):
                continue
            data_lines.append(ln)
        if not data_lines:
            return {
                "status": "OK",
                "catalog": catalog,
                "match_count": 0,
                "best": None,
                "fetched_utc": utc_now_iso(),
            }
        vals = [v.strip() for v in data_lines[0].split("\t")]
        best = {h: (v if v != "" else None) for h, v in zip(headers, vals)}
        return {
            "status": "OK",
            "catalog": catalog,
            "match_count": len(data_lines),
            "best": best,
            "fetched_utc": utc_now_iso(),
        }
    except Exception as e:
        return {
            "status": "UNAVAILABLE",
            "catalog": catalog,
            "error": str(e)[:180],
            "best": None,
            "fetched_utc": utc_now_iso(),
        }


def compute_abs_z_pc(dist_pc: Optional[float], gal_b_deg: Optional[float]) -> Optional[float]:
    if dist_pc is None or gal_b_deg is None:
        return None
    return round(abs(float(dist_pc) * math.sin(math.radians(float(gal_b_deg)))), 1)


def _safe_float(v: Any) -> Optional[float]:
    if v is None or v == "":
        return None
    try:
        x = float(v)
        return None if math.isnan(x) or math.isinf(x) else x
    except (TypeError, ValueError):
        return None


def classify_candidate(record: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deterministic, honest OURANOS vetting classifier.
    Input record combines registry/nss_masses fields with optional gaia_source and SIMBAD checks.
    """
    m1 = _safe_float(record.get("m1_msun"))
    m2 = _safe_float(record.get("m2_msun"))
    fr = _safe_float(record.get("fluxratio_g"))
    fr_l = _safe_float(record.get("fluxratio_lower"))
    fr_u = _safe_float(record.get("fluxratio_upper"))
    p4 = _safe_float(record.get("period_d_dr4"))
    p3 = _safe_float(record.get("dr3_period_d"))
    dgof = _safe_float(record.get("dr3_gof"))
    ruwe = _safe_float(record.get("ruwe"))
    ipd = _safe_float(record.get("ipd_frac_multi_peak"))
    cat = str(record.get("shortlist_category") or "REGISTRY")

    q = (m2 / m1) if (m1 and m2 and m1 > 0) else _safe_float(record.get("mass_ratio_q"))
    dp_pct = (abs(p4 - p3) / p3 * 100.0) if (p4 is not None and p3 and p3 > 0) else _safe_float(record.get("dr3_dr4_period_diff_pct"))

    flags: List[str] = []
    if record.get("dr4_bh_two_body_orbit_match"):
        flags.append("KNOWN_DR4_BH_CATALOG")
    if record.get("dr4_vari_eclipsing_binary_match"):
        flags.append("KNOWN_DR4_EB")
    if record.get("dr4_nss_multiple_orbits_match"):
        flags.append("KNOWN_DR4_MULTIPLE")

    if fr_u is not None and fr_u < 0.0:
        flags.append("NEG_FLUX_CI_UNPHYSICAL")
    if fr_l is not None and fr_l > 0.02:
        flags.append("LUMINOUS_SECONDARY_GT_2PCT")
    elif fr_l is not None and fr_l > 0.0:
        flags.append("MARGINAL_POSITIVE_FLUX")
    if fr is not None and fr < 0.0 and (fr_u is None or fr_u >= 0.0):
        flags.append("NEG_FLUX_POINT_EST")

    if dp_pct is not None and dp_pct > 20.0:
        flags.append("DR3_DR4_ORBIT_UNSTABLE_GT20PCT")
    elif dp_pct is not None and dp_pct > 5.0:
        flags.append("DR3_DR4_DIFF_5_TO_20PCT")
    if dgof is not None and dgof > 5.0:
        flags.append("DR3_HIGH_GOF_GT5")

    if ruwe is not None and ruwe > 2.0:
        flags.append("EXTREME_RUWE_GT_2P0")
    elif ruwe is not None and ruwe > 1.4:
        flags.append("HIGH_RUWE_GT_1P4")
    if ipd is not None and ipd >= 5.0:
        flags.append("MULTI_PEAK_BLEND_RISK")

    if q is not None and q >= 0.85 and fr_u is not None and fr_u <= 0.09:
        flags.append("HIGH_Q_DARK_TENSION")
    if m1 is not None and m1 >= 5.0:
        flags.append("MASSIVE_PRIMARY_M1_GE_5")

    # Check SIMBAD matches if present
    simbad_matches = (record.get("simbad") or {}).get("matches") or []
    simbad_binary_hit = False
    for sm in simbad_matches:
        ot = str(sm.get("otype") or "")
        if any(tok in ot for tok in KNOWN_SIMBAD_BINARY_OR_VAR_TOKENS):
            simbad_binary_hit = True
            flags.append(f"SIMBAD_{ot.replace(' ', '_')}")
            break

    # Deterministic tier assignment
    if any(f in flags for f in ("KNOWN_DR4_BH_CATALOG", "KNOWN_DR4_EB", "KNOWN_DR4_MULTIPLE")):
        tier = "EXCLUDED_KNOWN_OBJ"
        verdict = "Excluded: matches published ESA Gaia DR4 BH, eclipsing binary, or multiple-orbit table."
    elif "NEG_FLUX_CI_UNPHYSICAL" in flags:
        tier = "FLAGGED_NEG_FLUX_CI"
        verdict = "Downgraded: entire fluxratio uncertainty interval is negative (fG_upper < 0); likely fit/blend/M1 bias."
    elif "LUMINOUS_SECONDARY_GT_2PCT" in flags and "DR3_DR4_ORBIT_UNSTABLE_GT20PCT" in flags:
        tier = "FLAGGED_LUMINOUS_AND_UNSTABLE"
        verdict = "Downgraded: significant luminous secondary (fG_lower > 0.02) AND DR3->DR4 period shift > 20%."
    elif "LUMINOUS_SECONDARY_GT_2PCT" in flags:
        tier = "FLAGGED_LUMINOUS"
        verdict = "Downgraded: significant luminous secondary light detected (fG_lower > 0.02); likely ordinary binary/triple."
    elif "DR3_DR4_ORBIT_UNSTABLE_GT20PCT" in flags:
        tier = "FLAGGED_ORBIT_UNSTABLE"
        verdict = "Downgraded: DR3->DR4 period differs by >20%; requires phase-resolved RV re-fit before dark-companion claims."
    elif simbad_binary_hit:
        tier = "FLAGGED_KNOWN_SIMBAD"
        verdict = "Downgraded: SIMBAD cone match carries known binary/variable classification."
    elif (
        dp_pct is not None and dp_pct <= 5.0
        and fr_l is not None and fr_l <= 0.0
        and fr_u is not None and fr_u <= 0.09
        and (
            (cat == "GOLD_BH" and q is not None and q >= 0.80)
            or (cat == "TIGHT_SHORT")
        )
    ):
        tier = "TIER_1_DARK_PRIORITY"
        verdict = "Surviving Tier-1 unconfirmed dark-companion candidate: DR3->DR4 period stable (<=5%), high q or tight P, fG consistent with zero."
    else:
        tier = "TIER_2_WATCHLIST"
        verdict = "Surviving Tier-2 watchlist unconfirmed candidate: no disqualifying DR4 flag; requires RV/SED/light-curve vetting."

    return {
        "vetting_tier": tier,
        "verdict": verdict,
        "flags": flags,
        "mass_ratio_q": round(q, 3) if q is not None else None,
        "dr3_dr4_period_diff_pct": round(dp_pct, 2) if dp_pct is not None else None,
    }
