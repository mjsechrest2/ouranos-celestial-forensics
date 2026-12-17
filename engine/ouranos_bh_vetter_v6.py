#!/usr/bin/env python3
"""OURANOS v6.0 Hardened Dark-Companion Vetter (P0 Audit Remediation).

Preserves engine/ouranos_bh_vetter_v5.py and the frozen v8.0 catalog untouched
while remediating all 8 P0 methodological issues identified in the technical audit:
  1. Never treat rv_err * sqrt(2*N) as a verified K1 semi-amplitude. Track explicit
     RV provenance via RvAmplitudeSource: EPOCH_FIT, PROXY_ONLY, or UNAVAILABLE.
  2. Never coerce missing extinction A_G (None) to 0.0. Report explicit status:
     CONSTRAINED, UNCERTAIN, or EXTINCTION_UNAVAILABLE.
  3. Use explicit `is None` checks so inclination = 0.0 deg (face-on) is preserved
     rather than silently replaced with 60.0 deg.
  4. Enforce the DR3->DR4 astrometric consistency gate (dplx_sigma / dpm_sigma)
     inside the verdict decision tree rather than only logging it.
  5. Provide uncertainty-widened luminosity intervals via predict_ms_g_interval()
     instead of razor-thin point magnitude cutoffs.
  6. Gate distance inversion (d_pc = 1000 / parallax) behind parallax SNR >= 5.0.
  7. Remove the overclaiming GOLD_RV_VERIFIED_BH verdict; high-mass survivors are
     labeled SURVIVE_HIGH_MASS_NEEDS_FOLLOWUP pending external epoch spectroscopy.
  8. Use a truthful User-Agent header: OURANOS-Celestial-Forensics/6.0.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from enum import Enum
import json
import math
import pathlib
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional

VETTER_VERSION = "v6.0"
CATALOG_BASELINE = "v8.0"
UA = "OURANOS-Celestial-Forensics/6.0 (+https://github.com/mjsechrest2/ouranos-celestial-forensics)"
GAIA_TAP = "https://gea.esac.esa.int/tap-server/tap/sync"


class RvAmplitudeSource(str, Enum):
    EPOCH_FIT = "EPOCH_FIT"
    PROXY_ONLY = "PROXY_ONLY"
    UNAVAILABLE = "UNAVAILABLE"


class ExtinctionStatus(str, Enum):
    CONSTRAINED = "CONSTRAINED"
    UNCERTAIN = "UNCERTAIN"
    EXTINCTION_UNAVAILABLE = "EXTINCTION_UNAVAILABLE"


class AstrometricConsistencyStatus(str, Enum):
    CONSISTENT = "CONSISTENT"
    INCONSISTENT = "INCONSISTENT"
    UNAVAILABLE = "UNAVAILABLE"


# Main-sequence Gaia G-band absolute magnitude lookup (M_sun, M_G)
_MS_MAG_TABLE: list[tuple[float, float]] = [
    (0.5, 8.6),
    (0.8, 6.2),
    (1.0, 5.0),
    (1.1, 4.4),
    (1.4, 3.1),
    (1.8, 1.9),
    (2.3, 0.9),
    (2.8, 0.2),
    (3.5, -0.5),
]


def tap_query(adql: str, timeout: int = 60) -> list[dict[str, Any]]:
    """Run a synchronous ADQL query against the ESA Gaia TAP service."""
    data = urllib.parse.urlencode(
        {
            "REQUEST": "doQuery",
            "LANG": "ADQL",
            "FORMAT": "json",
            "QUERY": adql,
        }
    ).encode("utf-8")
    req = urllib.request.Request(GAIA_TAP, data=data, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        cols = [c["name"] for c in payload["metadata"]]
        return [dict(zip(cols, row)) for row in payload["data"]]
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "ignore")[:250]
        raise RuntimeError(f"TAP HTTP {exc.code}: {body}") from exc


def ms_abs_mag_g(mass_msun: float) -> float:
    """Piecewise-linear main-sequence Gaia G-band absolute magnitude."""
    if mass_msun <= 0:
        raise ValueError("mass_msun must be positive.")
    if mass_msun <= _MS_MAG_TABLE[0][0]:
        return _MS_MAG_TABLE[0][1]
    if mass_msun >= _MS_MAG_TABLE[-1][0]:
        return _MS_MAG_TABLE[-1][1]
    for (m0, g0), (m1, g1) in zip(_MS_MAG_TABLE, _MS_MAG_TABLE[1:]):
        if m0 <= mass_msun <= m1:
            frac = (mass_msun - m0) / (m1 - m0)
            return g0 + frac * (g1 - g0)
    return _MS_MAG_TABLE[-1][1]


def predict_ms_g_interval(
    mass_msun: float,
    mass_err_msun: float = 0.0,
    intrinsic_scatter_mag: float = 0.35,
    equal_mass_pair: bool = False,
) -> tuple[float, float]:
    """Return an uncertainty-widened (brightest, faintest) M_G interval for an MS companion.

    Because brighter magnitudes are numerically smaller, the returned tuple is
    always ordered as ``(m_g_bright_min, m_g_faint_max)``.
    """
    if mass_msun <= 0:
        raise ValueError("mass_msun must be positive.")
    if mass_err_msun < 0 or intrinsic_scatter_mag < 0:
        raise ValueError("Uncertainties must be non-negative.")

    effective_mass = mass_msun / 2.0 if equal_mass_pair else mass_msun
    effective_err = mass_err_msun / 2.0 if equal_mass_pair else mass_err_msun
    pair_offset = -0.75257 if equal_mass_pair else 0.0

    m_lo = max(0.1, effective_mass - effective_err)
    m_hi = effective_mass + effective_err

    # Higher mass -> brighter (smaller) magnitude; lower mass -> fainter (larger) magnitude
    g_bright = ms_abs_mag_g(m_hi) + pair_offset - intrinsic_scatter_mag
    g_faint = ms_abs_mag_g(m_lo) + pair_offset + intrinsic_scatter_mag
    return (g_bright, g_faint)


def compute_parallax_snr(
    parallax_mas: Optional[float],
    parallax_error_mas: Optional[float],
) -> Optional[float]:
    """Return parallax SNR (plx / plx_err), or None if inputs are missing or invalid."""
    if parallax_mas is None or parallax_error_mas is None:
        return None
    if parallax_error_mas <= 0:
        return None
    return parallax_mas / parallax_error_mas


def compute_distance_pc_gated(
    parallax_mas: Optional[float],
    parallax_error_mas: Optional[float],
    min_snr: float = 5.0,
) -> tuple[Optional[float], Optional[float], str]:
    """Compute naive 1000/parallax distance ONLY when parallax SNR >= min_snr.

    Returns ``(distance_pc, snr, status)`` where status is ``OK``,
    ``LOW_PARALLAX_SNR``, or ``PARALLAX_UNAVAILABLE``.
    """
    snr = compute_parallax_snr(parallax_mas, parallax_error_mas)
    if snr is None or parallax_mas is None:
        return None, None, "PARALLAX_UNAVAILABLE"
    if parallax_mas <= 0 or snr < min_snr:
        return None, snr, "LOW_PARALLAX_SNR"
    return 1000.0 / parallax_mas, snr, "OK"


def compute_astrometric_k1_pred(
    m1_msun: float,
    m2_msun: float,
    period_d: float,
    ecc: float,
    inc_deg: Optional[float],
) -> float:
    """Predict primary RV semi-amplitude K1 (km/s) from a two-body astrometric orbit.

    Uses explicit ``inc_deg is None`` checking so ``inc_deg=0.0`` (face-on) yields
    K1 = 0.0 km/s instead of being coerced to 60.0 deg.
    """
    if period_d <= 0 or m1_msun <= 0 or m2_msun <= 0:
        return 0.0
    inc_val = 60.0 if inc_deg is None else float(inc_deg)
    p_yr = period_d / 365.25
    inc_rad = math.radians(inc_val)
    a_tot = ((m1_msun + m2_msun) * p_yr ** 2) ** (1.0 / 3.0)
    a1_au = a_tot * m2_msun / (m1_msun + m2_msun)
    return (
        (2.0 * math.pi * a1_au * math.sin(inc_rad))
        / (p_yr * math.sqrt(max(1e-6, 1.0 - ecc ** 2)))
        * 4.74047
    )


def estimate_rv_amplitude(
    combination_method: Optional[str],
    epoch_fit_k1_kms: Optional[float] = None,
    rv_err_kms: Optional[float] = None,
    rv_nb_transits: Optional[int] = None,
) -> tuple[Optional[float], RvAmplitudeSource, str]:
    """Return ``(k1_value_kms, source_enum, note)`` with strict provenance.

    In Gaia DR4, ``gaia_source.radial_velocity_error`` for NSS orbit solutions
    is NOT generally a reliable substitute for an epoch-fitted K1 amplitude.
    The legacy ``rv_err * sqrt(2*N)`` formula is therefore exposed solely as an
    unverified diagnostic proxy (``RvAmplitudeSource.PROXY_ONLY``) and is never
    labeled or gated as a verified K1 measurement.
    """
    if epoch_fit_k1_kms is not None and epoch_fit_k1_kms >= 0:
        return float(epoch_fit_k1_kms), RvAmplitudeSource.EPOCH_FIT, "Verified epoch-fit K1 semi-amplitude."

    method = (combination_method or "").upper()
    if method == "ORBITAL_M1" and rv_err_kms is not None and rv_nb_transits is not None:
        if rv_err_kms > 0 and rv_nb_transits > 0:
            proxy = float(rv_err_kms) * math.sqrt(2.0 * int(rv_nb_transits))
            return (
                proxy,
                RvAmplitudeSource.PROXY_ONLY,
                "Unverified rv_err*sqrt(2*N) scatter proxy only; do not treat as verified K1.",
            )

    return None, RvAmplitudeSource.UNAVAILABLE, "No verified epoch-fit K1 amplitude available."


def evaluate_extinction_status(
    ag_gspphot: Optional[float],
    ag_err: Optional[float] = None,
    max_uncertainty_mag: float = 0.5,
) -> tuple[Optional[float], ExtinctionStatus]:
    """Preserve missing A_G as None and classify extinction constraint quality."""
    if ag_gspphot is None:
        return None, ExtinctionStatus.EXTINCTION_UNAVAILABLE
    if ag_err is not None and ag_err > max_uncertainty_mag:
        return float(ag_gspphot), ExtinctionStatus.UNCERTAIN
    return float(ag_gspphot), ExtinctionStatus.CONSTRAINED


def compute_m_g0(
    phot_g_mean_mag: Optional[float],
    d_pc: Optional[float],
    ag_gspphot: Optional[float],
) -> tuple[Optional[float], ExtinctionStatus]:
    """Compute extinction-corrected M_{G,0} while preserving missing A_G as None.

    When ``ag_gspphot is None``, returns ``(None, ExtinctionStatus.EXTINCTION_UNAVAILABLE)``
    instead of silently assuming zero extinction.
    """
    if d_pc is not None and d_pc <= 0:
        raise ValueError("Distance d_pc must be positive.")
    ag_val, ext_status = evaluate_extinction_status(ag_gspphot)
    if phot_g_mean_mag is None or d_pc is None or ag_val is None:
        return None, ext_status
    m_g0 = phot_g_mean_mag - 5.0 * math.log10(d_pc) + 5.0 - ag_val
    return m_g0, ext_status


def compute_dr3_dr4_consistency(
    plx_dr4: Optional[float],
    plx_err_dr4: Optional[float],
    pmra_dr4: Optional[float],
    pmdec_dr4: Optional[float],
    dr3_row: Optional[dict[str, Any]],
    max_dplx_sigma: float = 5.0,
    max_dpm_mas_yr: float = 10.0,
    max_dpm_sigma: float = 5.0,
) -> tuple[Optional[float], Optional[float], Optional[float], AstrometricConsistencyStatus]:
    """Compute DR3->DR4 parallax and proper-motion shift and enforce a consistency gate.

    Returns ``(dplx_sigma, dpm_mas_yr, dpm_sigma, status)``.
    """
    if not dr3_row:
        return None, None, None, AstrometricConsistencyStatus.UNAVAILABLE

    plx_dr3 = dr3_row.get("parallax")
    plx_err_dr3 = dr3_row.get("parallax_error")
    pmra_dr3 = dr3_row.get("pmra")
    pmdec_dr3 = dr3_row.get("pmdec")
    pmra_err_dr3 = dr3_row.get("pmra_error")
    pmdec_err_dr3 = dr3_row.get("pmdec_error")

    dplx_sigma: Optional[float] = None
    if None not in (plx_dr4, plx_err_dr4, plx_dr3, plx_err_dr3):
        denom = math.hypot(plx_err_dr4, plx_err_dr3)
        if denom > 0:
            dplx_sigma = (plx_dr4 - plx_dr3) / denom

    dpm_mas_yr: Optional[float] = None
    dpm_sigma: Optional[float] = None
    if None not in (pmra_dr4, pmdec_dr4, pmra_dr3, pmdec_dr3):
        d_ra = pmra_dr4 - pmra_dr3
        d_dec = pmdec_dr4 - pmdec_dr3
        dpm_mas_yr = math.hypot(d_ra, d_dec)
        if None not in (pmra_err_dr3, pmdec_err_dr3):
            sig_tot = math.hypot(pmra_err_dr3, pmdec_err_dr3)
            if sig_tot > 0:
                dpm_sigma = dpm_mas_yr / sig_tot

    if dplx_sigma is None and dpm_mas_yr is None:
        return None, None, None, AstrometricConsistencyStatus.UNAVAILABLE

    if dplx_sigma is not None and abs(dplx_sigma) > max_dplx_sigma:
        return dplx_sigma, dpm_mas_yr, dpm_sigma, AstrometricConsistencyStatus.INCONSISTENT
    if dpm_sigma is not None and dpm_sigma > max_dpm_sigma:
        return dplx_sigma, dpm_mas_yr, dpm_sigma, AstrometricConsistencyStatus.INCONSISTENT
    if dpm_sigma is None and dpm_mas_yr is not None and dpm_mas_yr > max_dpm_mas_yr:
        return dplx_sigma, dpm_mas_yr, dpm_sigma, AstrometricConsistencyStatus.INCONSISTENT

    return dplx_sigma, dpm_mas_yr, dpm_sigma, AstrometricConsistencyStatus.CONSISTENT


@dataclass(frozen=True)
class VerdictResult:
    verdict: str
    extinction_status: ExtinctionStatus
    rv_source: RvAmplitudeSource
    astrometric_consistency: AstrometricConsistencyStatus
    m_g0: Optional[float]
    single_ms_interval: tuple[float, float]
    pair_ms_interval: tuple[float, float]
    reason: str


def evaluate_candidate_verdict_v6(
    *,
    in_eb: bool,
    bright_nb_count: int,
    parallax_snr: Optional[float],
    astrometric_consistency: AstrometricConsistencyStatus,
    m2_lower_msun: float,
    m_g0: Optional[float],
    extinction_status: ExtinctionStatus,
    k1_pred_kms: Optional[float] = None,
    k1_measured_kms: Optional[float] = None,
    rv_source: RvAmplitudeSource = RvAmplitudeSource.UNAVAILABLE,
    m2_lower_err_msun: float = 0.0,
    intrinsic_scatter_mag: float = 0.35,
    min_parallax_snr: float = 5.0,
) -> VerdictResult:
    """Apply the OURANOS v6.0 audit-hardened red-team decision tree.

    Key guarantees:
      - Never emits ``GOLD_RV_VERIFIED_BH``.
      - Never kills or verifies a candidate using ``PROXY_ONLY`` RV scatter.
      - Never assumes A_G = 0.0 when extinction is missing.
      - Enforces both parallax SNR >= 5 and DR3->DR4 astrometric consistency.
      - Uses uncertainty-widened MS luminosity intervals instead of point cutoffs.
    """
    single_iv = predict_ms_g_interval(
        m2_lower_msun,
        mass_err_msun=m2_lower_err_msun,
        intrinsic_scatter_mag=intrinsic_scatter_mag,
        equal_mass_pair=False,
    )
    pair_iv = predict_ms_g_interval(
        m2_lower_msun,
        mass_err_msun=m2_lower_err_msun,
        intrinsic_scatter_mag=intrinsic_scatter_mag,
        equal_mass_pair=True,
    )

    def _res(verdict: str, reason: str) -> VerdictResult:
        return VerdictResult(
            verdict=verdict,
            extinction_status=extinction_status,
            rv_source=rv_source,
            astrometric_consistency=astrometric_consistency,
            m_g0=m_g0,
            single_ms_interval=single_iv,
            pair_ms_interval=pair_iv,
            reason=reason,
        )

    if in_eb:
        return _res("KILL_EB", "Matched gaiadr4.vari_eclipsing_binary.")
    if bright_nb_count > 0:
        return _res(f"KILL_BLEND({bright_nb_count})", "Bright neighbor within 5 arcsec.")
    if parallax_snr is None or parallax_snr < min_parallax_snr:
        return _res(
            "DEFER_LOW_PARALLAX_SNR",
            f"Parallax SNR ({parallax_snr}) is below required threshold {min_parallax_snr:.1f}.",
        )
    if astrometric_consistency == AstrometricConsistencyStatus.INCONSISTENT:
        return _res(
            "KILL_ASTROMETRIC_INCONSISTENCY",
            "DR3->DR4 parallax or proper-motion shift exceeds consistency threshold.",
        )

    # Only gate on RV ratio when we have a verified EPOCH_FIT K1 measurement.
    if (
        rv_source == RvAmplitudeSource.EPOCH_FIT
        and k1_measured_kms is not None
        and k1_pred_kms is not None
        and k1_pred_kms > 0
    ):
        k1_ratio = k1_measured_kms / k1_pred_kms
        if not (0.55 <= k1_ratio <= 1.75):
            return _res(
                f"KILL_RV_MISMATCH({k1_ratio:.2f})",
                "Verified epoch-fit K1 conflicts with astrometric orbit prediction.",
            )

    if extinction_status == ExtinctionStatus.EXTINCTION_UNAVAILABLE or m_g0 is None:
        return _res(
            "DEFER_EXTINCTION_UNAVAILABLE",
            "Missing A_G prevents extinction-corrected luminosity exclusion.",
        )
    if extinction_status == ExtinctionStatus.UNCERTAIN:
        return _res(
            "CAUTION_EXTINCTION_UNCERTAIN",
            "High A_G uncertainty requires independent SED/reddening validation.",
        )

    single_bright, single_faint = single_iv
    pair_bright, pair_faint = pair_iv

    # Definitely brighter than the faint edge of a single MS companion -> luminous MS kill
    if m_g0 < single_faint:
        return _res(
            "KILL_LUM_SINGLE",
            f"M_G0={m_g0:.2f} overlaps or is brighter than single-MS interval [{single_bright:.2f}, {single_faint:.2f}].",
        )
    # Overlaps the equal-mass inner binary interval
    if m_g0 < pair_faint:
        return _res(
            "CAUTION_INNER_PAIR",
            f"M_G0={m_g0:.2f} overlaps equal-mass inner-pair interval [{pair_bright:.2f}, {pair_faint:.2f}].",
        )
    if m2_lower_msun >= 2.0:
        return _res(
            "SURVIVE_HIGH_MASS_NEEDS_FOLLOWUP",
            "Passes v6.0 astrometric and luminosity gates; external epoch spectroscopy required to confirm compact nature.",
        )
    return _res("SURVIVE", "Passes v6.0 astrometric and luminosity gates.")


def build_orbital_m1_adql(
    min_abs_b: float = 10.0,
    max_m1: float = 2.0,
    min_m2_lower: float = 1.9,
    min_parallax_snr: float = 5.0,
    max_rows: int = 50,
) -> str:
    """Build hardened Gaia DR4 ADQL excluding bh_two_body_orbit and enforcing plx SNR."""
    return f"""
    SELECT TOP {max_rows}
           o.source_id, m.combination_method, m.m1, m.m2, m.m2_lower, m.m2_upper,
           m.fluxratio, m.fluxratio_upper, m.flag,
           o.period, o.eccentricity, o.inclination, o.significance, o.gof, o.tuwe,
           o.efficiency, o.semi_major_axis, o.astrometric_n_good_obs_al, o.astrometric_n_obs_al,
           g.ra, g.dec, g.l, g.b, g.parallax, g.parallax_error, g.pmra, g.pmdec,
           g.phot_g_mean_mag, g.bp_rp, g.radial_velocity, g.radial_velocity_error, g.rv_nb_transits,
           g.ipd_frac_multi_peak, g.ruwe
    FROM gaiadr4.nss_masses AS m
    JOIN gaiadr4.nss_two_body_orbit AS o ON m.source_id = o.source_id
    JOIN gaiadr4.gaia_source AS g ON m.source_id = g.source_id
    LEFT JOIN gaiadr4.bh_two_body_orbit AS bh ON m.source_id = bh.source_id
    WHERE m.combination_method = 'ORBITAL_M1'
      AND bh.source_id IS NULL
      AND ABS(g.b) >= {min_abs_b}
      AND m.m1 <= {max_m1}
      AND m.m2_lower >= {min_m2_lower}
      AND (m.fluxratio IS NULL OR m.fluxratio <= 0.05)
      AND o.significance >= 20
      AND o.gof BETWEEN -3.0 AND 3.0
      AND o.tuwe <= 1.25
      AND g.ipd_frac_multi_peak = 0
      AND g.parallax > 0.2
      AND (g.parallax / g.parallax_error) >= {min_parallax_snr}
      AND g.rv_nb_transits >= 10
    ORDER BY m.m2_lower DESC
    """


def main() -> None:
    parser = argparse.ArgumentParser(description="OURANOS v6.0 hardened ADQL generator/inspector.")
    parser.add_argument("--min-abs-b", type=float, default=10.0)
    parser.add_argument("--max-m1", type=float, default=2.0)
    parser.add_argument("--min-m2-lower", type=float, default=1.9)
    parser.add_argument("--min-parallax-snr", type=float, default=5.0)
    parser.add_argument("--max-rows", type=int, default=50)
    parser.add_argument("--print-adql", action="store_true")
    args = parser.parse_args()

    if args.print_adql:
        print(
            build_orbital_m1_adql(
                min_abs_b=args.min_abs_b,
                max_m1=args.max_m1,
                min_m2_lower=args.min_m2_lower,
                min_parallax_snr=args.min_parallax_snr,
                max_rows=args.max_rows,
            )
        )
    else:
        print(f"OURANOS vetter {VETTER_VERSION} (baseline {CATALOG_BASELINE}) — UA: {UA}")


if __name__ == "__main__":
    main()
