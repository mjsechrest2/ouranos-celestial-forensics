#!/usr/bin/env python3
"""
OURANOS v6.0 Gaia DR4 Epoch Portal Data Builder
===============================================
Reads `docs/ouranos_v8_0_ranked_index.csv` with strict string `source_id`
preservation (`dtype={'source_id': str}`) and emits:
  - `docs/data/ouranos_catalog.json` (all 125 audited entries: 122 active + 3 self-kills)
  - `docs/data/ouranos_stats.json`   (machine-readable DR4 census telemetry)

Usage:
  python3 engine/build_portal_data.py
  python3 engine/build_portal_data.py --csv docs/ouranos_v8_0_ranked_index.csv --out-dir docs/data
"""

import argparse
import csv
import json
import math
import os
import re
import subprocess
from datetime import datetime, timezone

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

PORTAL_VERSION = "v8.0"
ENGINE_VERSION = "v4.0"
CATALOG_VERSION = "v8.0"
GAIA_EPOCH = "Gaia DR4 (66-Month)"
DISCOVERY_BATCHES = 51
BLIND_RECOVERIES = 98
SELF_KILL_IDS = {
    "6760827970480284288",
    "1043419462265822208",
    "3955957835041869952",
    "998442010691320704",
}


def _to_float(val):
    if val is None:
        return None
    if isinstance(val, (int, float)):
        if math.isnan(val) or math.isinf(val):
            return None
        return float(val)
    s = str(val).strip()
    if s == "" or s.lower() in ("nan", "none", "null"):
        return None
    try:
        f = float(s)
        return None if (math.isnan(f) or math.isinf(f)) else f
    except ValueError:
        return None


def _to_int(val):
    f = _to_float(val)
    return int(round(f)) if f is not None else None


def _to_str(val):
    if val is None:
        return ""
    if isinstance(val, float) and math.isnan(val):
        return ""
    s = str(val).strip()
    return "" if s.lower() == "nan" else s


def extract_alias(vizier_status: str) -> str:
    """Extract clean primary astronomical alias from vizier_status."""
    if not vizier_status:
        return ""
    patterns = [
        r"\b(HD\s+\d+[A-Za-z]?)\b",
        r"\b(HIP\s+\d+)\b",
        r"\b(GALEX\s+J[0-9.\-+]+)\b",
        r"\b(TYC\s+\d+-\d+-\d+)\b",
        r"\b(TIC\s+\d+)\b",
        r"\b(2MASS\s+J?[0-9.\-+]+)\b",
    ]
    for pat in patterns:
        m = re.search(pat, vizier_status)
        if m:
            return re.sub(r"\s+", " ", m.group(1)).strip()
    return ""


def normalize_class_bucket(host_evol_class: str, score, source_id: str) -> str:
    ec = (host_evol_class or "").upper()
    if (score is not None and score == 0.0) or "SELF_KILL" in ec or source_id in SELF_KILL_IDS:
        return "Self-Kill"
    if ec.startswith("EXOTIC"):
        return "Exotic WD"
    if ec.startswith("CLASS A") or ec.startswith("CLASS_A"):
        return "Class A"
    if ec.startswith("CLASS B") or ec.startswith("CLASS_B"):
        return "Class B"
    raise ValueError(f"Unrecognized host_evol_class for {source_id}: {host_evol_class}")


def extract_batch_label(v32_tier: str) -> str:
    if not v32_tier:
        return ""
    m = re.search(r"Batch\s*(\d+)", v32_tier, re.IGNORECASE)
    if m:
        return f"Batch {m.group(1)}"
    if "TIER_1A" in v32_tier.upper():
        return "Batches 1–9"
    if "DEMOTED" in v32_tier.upper():
        return "Self-Kill Audit"
    return v32_tier


def read_catalog_rows(csv_path: str):
    if HAS_PANDAS:
        df = pd.read_csv(csv_path, dtype={"source_id": str})
        return df.to_dict(orient="records")
    with open(csv_path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_portal_data(csv_path: str, out_dir: str):
    rows = read_catalog_rows(csv_path)
    catalog = []

    for r in rows:
        sid = _to_str(r.get("source_id"))
        if not sid or not sid.isdigit() or not (15 <= len(sid) <= 19):
            raise ValueError(f"Invalid Gaia source_id: {sid!r}")

        score = _to_float(r.get("ouranos_heuristic_score"))
        host_evol_class = _to_str(r.get("host_evol_class"))
        class_bucket = normalize_class_bucket(host_evol_class, score, sid)
        is_self_kill = class_bucket == "Self-Kill"

        period_d = _to_float(r.get("period_d"))
        orbit_solved = bool((not is_self_kill) and (period_d is not None) and (period_d > 0))

        rv_p = _to_float(r.get("rv_chisq_pvalue"))
        rvs_dv = _to_float(r.get("rvs_dv_obs_kms"))
        dr4_sol = _to_str(r.get("dr4_solution_type"))
        rvs_confirmed = bool(
            (not is_self_kill)
            and (
                ((rv_p is not None and rv_p < 1e-3) and (rvs_dv is not None and rvs_dv > 0))
                or ("SB1" in dr4_sol)
            )
        )

        vizier_status = _to_str(r.get("vizier_status"))
        v32_tier = _to_str(r.get("v32_tier"))

        entry = {
            "source_id": sid,
            "alias": extract_alias(vizier_status),
            "batch": extract_batch_label(v32_tier),
            "ra_deg": _to_float(r.get("ra_deg")),
            "dec_deg": _to_float(r.get("dec_deg")),
            "gal_b_deg": _to_float(r.get("gal_b_deg")),
            "phot_g_mean_mag": _to_float(r.get("phot_g_mean_mag")),
            "dist_nss_pc": _to_float(r.get("dist_nss_pc")),
            "period_d": period_d,
            "eccentricity": _to_float(r.get("eccentricity")),
            "inc_campbell_deg": _to_float(r.get("inc_campbell_deg")),
            "f_m_msun": _to_float(r.get("f_m_msun")),
            "m2_evol_msun": _to_float(r.get("m2_evol_msun")),
            "two_K1_pred_kms": _to_float(r.get("two_K1_pred_kms")),
            "rvs_dv_obs_kms": rvs_dv,
            "rvs_to_2K1_ratio": _to_float(r.get("rvs_to_2K1_ratio")),
            "rv_nb_transits": _to_int(r.get("rv_nb_transits")),
            "rv_chisq_pvalue": rv_p,
            "mast_galex_uv": _to_str(r.get("mast_galex_uv")),
            "host_evol_class": host_evol_class,
            "class_bucket": class_bucket,
            "orbit_solved": orbit_solved,
            "rvs_confirmed": rvs_confirmed,
            "ouranos_heuristic_score": score,
            "ouranos_grade": _to_str(r.get("ouranos_grade")),
            "v32_tier": v32_tier,
            "vizier_status": vizier_status,
            "kinematic_verdict": _to_str(r.get("kinematic_verdict")),
            "gaia_vari_eb_lpv": _to_str(r.get("gaia_vari_eb_lpv")),
            "teff_gspphot": _to_float(r.get("teff_gspphot")),
            "logg_gspphot": _to_float(r.get("logg_gspphot")),
            "mass_flame_msun": _to_float(r.get("mass_flame_msun")),
            "radius_flame_rsun": _to_float(r.get("radius_flame_rsun")),
            "dr4_audit_status": _to_str(r.get("dr4_audit_status")),
            "dr4_solution_type": dr4_sol,
            "dr4_fluxratio": _to_float(r.get("dr4_fluxratio")),
            "dr4_m2_msun": _to_float(r.get("dr4_m2_msun")),
            "dr4_m2_lower": _to_float(r.get("dr4_m2_lower")),
            "dr4_m2_upper": _to_float(r.get("dr4_m2_upper")),
            "dr4_significance": _to_float(r.get("dr4_significance")),
        }
        catalog.append(entry)

    active = [c for c in catalog if c["class_bucket"] != "Self-Kill"]
    self_kills = [c for c in catalog if c["class_bucket"] == "Self-Kill"]
    orbit_solved_cnt = sum(1 for c in active if c["orbit_solved"])
    unsolved_dr4_cnt = sum(1 for c in active if not c["orbit_solved"])
    exotic_wds_cnt = sum(1 for c in active if c["class_bucket"] == "Exotic WD")
    class_a_cnt = sum(1 for c in active if c["class_bucket"] == "Class A")
    class_b_cnt = sum(1 for c in active if c["class_bucket"] == "Class B")
    rvs_confirmed_cnt = sum(1 for c in active if c["rvs_confirmed"])
    dr4_batch31_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH31_NEW")
    dr4_batch32_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH32_SUPP")
    dr4_batch33_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH33_NEW")
    dr4_batch34_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH34_NEW")
    dr4_batch35_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH35_NEW")
    dr4_batch36_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH36_NEW")
    dr4_batch37_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH37_NEW")
    dr4_batch38_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH38_NEW")
    dr4_batch39_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH39_NEW")
    dr4_batch40_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH40_NEW")
    dr4_batch41_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH41_NEW")
    dr4_batch42_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH42_NEW")
    dr4_batch43_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH43_NEW")
    dr4_batch44_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH44_NEW")
    dr4_batch45_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH45_NEW")
    dr4_batch46_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH46_NEW")
    dr4_batch47_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH47_NEW")
    dr4_batch48_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH48_NEW")
    dr4_batch49_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH49_NEW")
    dr4_batch50_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH50_NEW")
    dr4_batch51_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_BATCH51_NEW")
    dr4_newly_solved_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_NEWLY_SOLVED")
    dr4_confirmed_cnt = sum(1 for c in active if c["dr4_audit_status"] == "DR4_CONFIRMED")

    stats = {
        "portal_version": PORTAL_VERSION,
        "engine_version": ENGINE_VERSION,
        "catalog_version": CATALOG_VERSION,
        "gaia_epoch": GAIA_EPOCH,
        "batches": DISCOVERY_BATCHES,
        "active_discoveries": len(active),
        "audited_rows": len(catalog),
        "self_kills": len(self_kills),
        "orbit_solved": orbit_solved_cnt,
        "unsolved_dr3": unsolved_dr4_cnt,
        "unsolved_dr4": unsolved_dr4_cnt,
        "exotic_wds": exotic_wds_cnt,
        "class_a": class_a_cnt,
        "class_b": class_b_cnt,
        "rvs_confirmed": rvs_confirmed_cnt,
        "dr4_confirmed": dr4_confirmed_cnt,
        "dr4_newly_solved": dr4_newly_solved_cnt,
        "dr4_batch31_new": dr4_batch31_cnt,
        "dr4_batch32_supp": dr4_batch32_cnt,
        "dr4_batch33_new": dr4_batch33_cnt,
        "dr4_batch34_new": dr4_batch34_cnt,
        "dr4_batch35_new": dr4_batch35_cnt,
        "dr4_batch36_new": dr4_batch36_cnt,
        "dr4_batch37_new": dr4_batch37_cnt,
        "dr4_batch38_new": dr4_batch38_cnt,
        "dr4_batch39_new": dr4_batch39_cnt,
        "dr4_batch40_new": dr4_batch40_cnt,
        "dr4_batch41_new": dr4_batch41_cnt,
        "dr4_batch42_new": dr4_batch42_cnt,
        "dr4_batch43_new": dr4_batch43_cnt,
        "dr4_batch44_new": dr4_batch44_cnt,
        "dr4_batch45_new": dr4_batch45_cnt,
        "dr4_batch46_new": dr4_batch46_cnt,
        "dr4_batch47_new": dr4_batch47_cnt,
        "dr4_batch48_new": dr4_batch48_cnt,
        "dr4_batch49_new": dr4_batch49_cnt,
        "dr4_batch50_new": dr4_batch50_cnt,
        "dr4_batch51_new": dr4_batch51_cnt,
        "blind_recoveries": BLIND_RECOVERIES,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    assert stats["audited_rows"] == 307, f"Expected 307 audited rows, got {stats['audited_rows']}"
    assert stats["active_discoveries"] == 301, f"Expected 301 active, got {stats['active_discoveries']}"
    assert stats["self_kills"] == 6, f"Expected 6 self-kills, got {stats['self_kills']}"
    assert stats["orbit_solved"] == 283, f"Expected 283 orbit_solved, got {stats['orbit_solved']}"
    assert stats["unsolved_dr4"] == 18, f"Expected 18 unsolved, got {stats['unsolved_dr4']}"
    assert stats["dr4_batch31_new"] == 9, f"Expected 9 Batch 31 DR4 new, got {stats['dr4_batch31_new']}"
    assert stats["dr4_batch32_supp"] == 4
    assert stats["dr4_batch33_new"] == 6
    assert stats["dr4_batch34_new"] == 7
    assert stats["dr4_batch35_new"] == 10
    assert stats["dr4_batch36_new"] == 13
    assert stats["dr4_batch37_new"] == 8
    assert stats["dr4_batch38_new"] == 9
    assert stats["dr4_batch39_new"] == 11
    assert stats["dr4_batch40_new"] == 10
    assert stats["dr4_batch41_new"] == 10
    assert stats["dr4_batch42_new"] == 10
    assert stats["dr4_batch43_new"] == 10
    assert stats["dr4_batch44_new"] == 10
    assert stats["dr4_batch45_new"] == 10
    assert stats["dr4_batch46_new"] == 10
    assert stats["dr4_batch47_new"] == 10
    assert stats["dr4_batch48_new"] == 10
    assert stats["dr4_batch49_new"] == 10
    assert stats["dr4_batch50_new"] == 10
    assert stats["dr4_batch51_new"] == 10

    os.makedirs(out_dir, exist_ok=True)
    catalog_path = os.path.join(out_dir, "ouranos_catalog.json")
    stats_path = os.path.join(out_dir, "ouranos_stats.json")

    with open(catalog_path, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=2, ensure_ascii=False)
        f.write("\n")

    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"[build_portal_data] Wrote {len(catalog)} entries -> {catalog_path}")
    print(f"[build_portal_data] Wrote stats -> {stats_path}")
    print(json.dumps(stats, indent=2))
    return catalog, stats



def sync_portal_html(catalog, stats, html_path: str = "docs/index.html"):
    """Synchronize inline PRIORITY_DATA, FALLBACK_STATS, static KPI fallbacks, and filter chips in docs/index.html."""
    if not os.path.exists(html_path):
        print(f"[build_portal_data] Skipping HTML sync ({html_path} not found)")
        return

    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    pd_json = json.dumps(catalog, separators=(",", ":"), ensure_ascii=False)
    fb_json = json.dumps(stats, separators=(",", ":"), ensure_ascii=False)
    html, n_pd = re.subn(r"const PRIORITY_DATA = \[.*?\];", lambda _m: f"const PRIORITY_DATA = {pd_json};", html, count=1, flags=re.S)
    html, n_fb = re.subn(r"const FALLBACK_STATS = \{.*?\};", lambda _m: f"const FALLBACK_STATS = {fb_json};", html, count=1, flags=re.S)
    if n_pd != 1 or n_fb != 1:
        raise RuntimeError(f"Failed to sync PRIORITY_DATA ({n_pd}) or FALLBACK_STATS ({n_fb}) in {html_path}")

    unsolved = stats.get("unsolved_dr4", stats.get("unsolved_dr3"))
    dr4_blind = sum(int(v) for k, v in stats.items() if k.startswith("dr4_batch") and isinstance(v, (int, float)))
    html = re.sub(r'(<div class="t-val" id="kpiActive">)[^<]*(</div>)', rf"\g<1>{stats['active_discoveries']}\g<2>", html, count=1)
    html = re.sub(r'(<div class="t-meta" id="kpiActiveSub">)[^<]*(</div>)', rf"\g<1>{stats['orbit_solved']} Orbit-Solved (DR4) · {unsolved} Unsolved\g<2>", html, count=1)
    html = re.sub(r'(<div class="t-val" id="kpiRvs">)[^<]*(</div>)', rf"\g<1>{stats['rvs_confirmed']} / {stats['active_discoveries']}\g<2>", html, count=1)
    html = re.sub(r'(<div class="t-meta" id="kpiClassSub">)[^<]*(</div>)', rf"\g<1>{stats['exotic_wds']} Exotic WDs · {stats['class_a']} Class A · {stats['class_b']} Class B\g<2>", html, count=1)
    html = re.sub(r'(<div class="t-val" id="kpiBlind">)[^<]*(</div>)', rf"\g<1>{stats['blind_recoveries']}\g<2>", html, count=1)
    html = re.sub(r'(<div class="t-val" id="kpiBatches">)[^<]*(</div>)', rf"\g<1>{stats['batches']}\g<2>", html, count=1)
    html = re.sub(r'(<div class="t-meta" id="kpiAuditSub">)[^<]*(</div>)', rf"\g<1>{stats['audited_rows']} Audited Rows · {stats['self_kills']} Preserved Self-Kills\g<2>", html, count=1)
    html = re.sub(r'(<span id="resultCount">)[^<]*(</span>)', rf"\g<1>Showing {stats['audited_rows']} of {stats['audited_rows']}\g<2>", html, count=1)

    chip_labels = {
        "ALL": f"All {stats['audited_rows']}",
        "ACTIVE": f"Active {stats['active_discoveries']}",
        "DR4_BLIND": f"DR4 Blind B31–{stats['batches']} ({dr4_blind})",
        "DR4_PROMOTED": f"DR4 Newly Solved ({stats['dr4_newly_solved']})",
        "SOLVED": f"Orbit-Solved {stats['orbit_solved']}",
        "UNSOLVED": f"Unsolved {unsolved}",
        "EXOTIC": f"Exotic WD {stats['exotic_wds']}",
        "CLASS_A": f"Class A {stats['class_a']}",
        "CLASS_B": f"Class B {stats['class_b']}",
        "RVS": f"RVS-Confirmed {stats['rvs_confirmed']}",
        "SELF_KILL": f"Self-Kills {stats['self_kills']}",
    }
    for fkey, flabel in chip_labels.items():
        html = re.sub(
            rf'(<button class="chip[^"]*" data-filter="{re.escape(fkey)}">)[^<]*(</button>)',
            lambda m, lbl=flabel: m.group(1) + lbl + m.group(2),
            html,
            count=1,
        )

    pv = stats["portal_version"]
    pv_under = pv.replace(".", "_")
    pct_solved = 100.0 * stats["orbit_solved"] / stats["active_discoveries"] if stats["active_discoveries"] else 0.0
    active = [c for c in catalog if c.get("class_bucket") != "Self-Kill"]
    max_active_score = max((c["ouranos_heuristic_score"] or 0.0) for c in active) if active else 96.0
    max_unsolved_score = max(((c["ouranos_heuristic_score"] or 0.0) for c in active if not c["orbit_solved"]), default=69.0)

    html = re.sub(
        r"<title>OURANOS v\d+\.\d+ — Gaia DR4 Epoch All-Sky Dark-Companion &amp; Compact-Remnant Forensics</title>",
        f"<title>OURANOS {pv} — Gaia DR4 Epoch All-Sky Dark-Companion &amp; Compact-Remnant Forensics</title>",
        html,
        count=1,
    )
    html = re.sub(
        r'(<a href="#catalog-section">Catalog \()\d+(\)</a>)',
        rf"\g<1>{stats['audited_rows']}\g<2>",
        html,
        count=1,
    )
    html = re.sub(
        r'(<span class="pill-live" id="topVersionBadge">)[^<]*(</span>)',
        rf"\g<1>{pv} · Gaia DR4 · {stats['engine_version']}\g<2>",
        html,
        count=1,
    )
    html = re.sub(
        r'(<div class="hero-badge" id="heroBadge">)[^<]*(</div>)',
        rf"\g<1>OURANOS {pv} · Gaia DR4 Epoch · {stats['engine_version']} · {stats['batches']} Batches\g<2>",
        html,
        count=1,
    )
    html = re.sub(
        r'<strong>\d+ unpublished dark-companion discoveries</strong> \(\d+ orbit-solved; \d+\.\d+%\)',
        f"<strong>{stats['active_discoveries']} unpublished dark-companion discoveries</strong> ({stats['orbit_solved']} orbit-solved; {pct_solved:.1f}%)",
        html,
        count=1,
    )
    html = re.sub(
        r'href="ouranos_v\d+_\d+_ranked_index\.csv" download>ouranos_v\d+_\d+_ranked_index\.csv</a>',
        f'href="ouranos_{pv_under}_ranked_index.csv" download>ouranos_{pv_under}_ranked_index.csv</a>',
        html,
        count=1,
    )
    html = re.sub(
        r'(<p class="viz-sub">)All \d+ audited Gaia DR4 systems in Galactic coordinates \(l, b\)(</p>)',
        rf"\g<1>All {stats['audited_rows']} audited Gaia DR4 systems in Galactic coordinates (l, b)\g<2>",
        html,
        count=1,
    )
    html = re.sub(
        r'(<i class="leg-dot" style="background:#7c3aed"></i>Exotic WD \()\d+(\)</span>)',
        rf"\g<1>{stats['exotic_wds']}\g<2>",
        html,
        count=1,
    )
    html = re.sub(
        r'(<i class="leg-dot" style="background:#0f766e"></i>Class A \()\d+(\)</span>)',
        rf"\g<1>{stats['class_a']}\g<2>",
        html,
        count=1,
    )
    html = re.sub(
        r'(<i class="leg-dot" style="background:#d97706"></i>Class B \()\d+(\)</span>)',
        rf"\g<1>{stats['class_b']}\g<2>",
        html,
        count=1,
    )
    html = re.sub(
        r'(<i class="leg-dot" style="background:#e11d48"></i>Self-Kill \()\d+(\)</span>)',
        rf"\g<1>{stats['self_kills']}\g<2>",
        html,
        count=1,
    )
    html = re.sub(
        r'(<p class="viz-sub">)\d+ orbit-solved active systems with Neutron Star &amp; Lower Mass Gap bands(</p>)',
        rf"\g<1>{stats['orbit_solved']} orbit-solved active systems with Neutron Star &amp; Lower Mass Gap bands\g<2>",
        html,
        count=1,
    )
    html = re.sub(
        r'(<button class="hub-tab" data-tab="blind" role="tab">2\. )\d+( Blind Recoveries</button>)',
        rf"\g<1>{stats['blind_recoveries']}\g<2>",
        html,
        count=1,
    )
    html = re.sub(
        r'\(up to <code class="mono">[0-9.]+</code>\)\. All \d+ unsolved DR[34] leads are hard-capped at <code class="mono">&le; 74\.0</code> \(actual max <code class="mono">[0-9.]+</code>\)',
        f'(up to <code class="mono">{max_active_score:.1f}</code>). All {unsolved} unsolved DR4 leads are hard-capped at <code class="mono">&le; 74.0</code> (actual max <code class="mono">{max_unsolved_score:.1f}</code>)',
        html,
        count=1,
    )
    html = re.sub(
        r'<h4>All-Sky Benchmark Recoveries \(\d+ Published Systems\)</h4>',
        f'<h4>All-Sky Benchmark &amp; Blind Recoveries ({stats["blind_recoveries"]} Published Systems)</h4>',
        html,
        count=1,
    )
    html = re.sub(
        r'<h4>Recent Late-Batch Blind Recoveries \(Batches 22–\d+\)</h4>',
        f'<h4>Unified Blind-Recovery Ledger (Batches 1–{stats["batches"]} = {stats["blind_recoveries"]})</h4>',
        html,
        count=1,
    )
    html = re.sub(
        r'<li><strong>44th Recovery \(Batch 27\):</strong> <code class="mono">4441393313920391936</code> recovered during <code class="mono">Ch J15</code> halo/thick-disk dual-channel RUWE\+RVS vetting\.</li>',
        f'<li><strong>44th Recovery (Batch 27):</strong> <code class="mono">4441393313920391936</code> recovered during <code class="mono">Ch J15</code> halo/thick-disk dual-channel RUWE+RVS vetting.</li>\n              <li><strong>Batches 28–{stats["batches"]} (+{stats["blind_recoveries"] - 44} Web-Vet Exclusions = {stats["blind_recoveries"]} Total):</strong> All {stats["blind_recoveries"] - 44} subsequent published/SIMBAD/arXiv matches excluded from novel counts and reconciled in <code class="mono">data/ouranos_blind_recoveries_roster.json</code>.</li>',
        html,
        count=1,
    )
    html = re.sub(
        r'retained permanently in the \d+-row audited registry',
        f'retained permanently in the {stats["audited_rows"]}-row audited registry',
        html,
        count=1,
    )
    html = re.sub(
        r'exact \d+ active \+ \d+ preserved self-kills = \d+ rows \(\d+ orbit-solved \+ \d+ unsolved\)',
        f'exact {stats["active_discoveries"]} active + {stats["self_kills"]} preserved self-kills = {stats["audited_rows"]} rows ({stats["orbit_solved"]} orbit-solved + {unsolved} unsolved)',
        html,
        count=1,
    )

    scripts = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", html, flags=re.S)
    tmp_js = "/tmp/ouranos_build_check.js"
    with open(tmp_js, "w", encoding="utf-8") as f:
        f.write("\n".join(s for s in scripts if s.strip()))
    res = subprocess.run(["node", "--check", tmp_js], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"JS syntax check failed for {html_path}: {res.stderr.strip()}")

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[build_portal_data] Synced {html_path} (PRIORITY_DATA + FALLBACK_STATS + KPIs + filterChips + node --check OK)")


def main():
    parser = argparse.ArgumentParser(description="Build decoupled JSON data layer for OURANOS v6.0 Gaia DR4 Portal")
    parser.add_argument("--csv", default="docs/ouranos_v8_0_ranked_index.csv", help="Input ranked CSV path")
    parser.add_argument("--out-dir", default="docs/data", help="Output JSON directory")
    parser.add_argument("--html", default="docs/index.html", help="Portal HTML file to synchronize")
    parser.add_argument("--no-html", action="store_true", help="Skip synchronizing docs/index.html")
    args = parser.parse_args()
    catalog, stats = build_portal_data(args.csv, args.out_dir)
    if not args.no_html:
        sync_portal_html(catalog, stats, args.html)


if __name__ == "__main__":
    main()
