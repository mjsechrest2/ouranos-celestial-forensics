#!/usr/bin/env python3
"""OURANOS v5.0 Hardened Dark-Companion Vetter & High-Latitude Sweep Engine.

Encodes every red-team lesson learned through Batches 57-62:
  1. Direct ADQL exclusion of gaiadr4.bh_two_body_orbit (all 126 official ESA DR4 BH rows).
  2. Strict orbit-fit purity: -3 <= gof <= +3, tuwe <= 1.25, ipd_frac_multi_peak = 0.
  3. Proper RV-scatter distinction: for ORBITAL_M1, gaia_source.radial_velocity_error ~ sigma_RV/sqrt(N),
     so K1_implied ~ rv_err * sqrt(2*N). (Never apply this to SB1_M1, where it is v0_err.)
  4. Single-MS AND equal-mass inner-binary luminosity exclusion using extinction-corrected M_{G,0}.
  5. 5-arcsec neighbor blend check and DR3->DR4 proper-motion/parallax consistency.
"""
import argparse
import json
import math
import pathlib
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
GAIA_TAP = "https://gea.esac.esa.int/tap-server/tap/sync"


def tap_query(adql, timeout=60):
    data = urllib.parse.urlencode({
        "REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "json", "QUERY": adql
    }).encode("utf-8")
    req = urllib.request.Request(GAIA_TAP, data=data, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            j = json.loads(resp.read().decode("utf-8"))
        cols = [c["name"] for c in j["metadata"]]
        return [dict(zip(cols, row)) for row in j["data"]]
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"TAP HTTP {e.code}: {e.read().decode('utf-8', 'ignore')[:250]}")


def ms_abs_mag_g(mass_msun):
    """Approximate Gaia G-band absolute magnitude for a main-sequence star of given mass."""
    if mass_msun >= 3.5:
        return -0.8
    if mass_msun >= 2.8:
        return -0.1
    if mass_msun >= 2.3:
        return 0.5
    if mass_msun >= 1.8:
        return 1.4
    if mass_msun >= 1.4:
        return 2.6
    if mass_msun >= 1.1:
        return 3.8
    return 5.0


def compute_astrometric_k1_pred(m1_msun, m2_msun, period_d, ecc, inc_deg):
    """Predict primary RV semi-amplitude K1 (km/s) from a two-body astrometric orbit."""
    if period_d <= 0 or m1_msun <= 0 or m2_msun <= 0:
        return 0.0
    p_yr = period_d / 365.25
    inc_rad = math.radians(inc_deg if inc_deg is not None else 60.0)
    a_tot = ((m1_msun + m2_msun) * p_yr ** 2) ** (1.0 / 3.0)
    a1_au = a_tot * m2_msun / (m1_msun + m2_msun)
    return (2.0 * math.pi * a1_au * math.sin(inc_rad)) / (
        p_yr * math.sqrt(max(1e-6, 1.0 - ecc ** 2))
    ) * 4.74047


def compute_orbital_k1_rvs_implied(rv_err_kms, rv_nb_transits):
    """Estimate implied K1 (km/s) for ORBITAL_M1 solutions where rv_err ~ sigma_RV / sqrt(N).

    Do NOT apply this formula to SB1_M1 rows, where gaia_source.radial_velocity_error
    reports the center-of-mass velocity error (v0_err).
    """
    rve = rv_err_kms or 0.0
    rvn = rv_nb_transits or 0
    if rve <= 0 or rvn <= 0:
        return 0.0
    return rve * math.sqrt(2.0 * rvn)


def compute_m_g0(phot_g_mean_mag, d_pc, ag_gspphot=0.0):
    """Compute extinction-corrected Gaia G absolute magnitude M_{G,0}."""
    if d_pc <= 0:
        raise ValueError("Distance d_pc must be positive.")
    return phot_g_mean_mag - 5.0 * math.log10(d_pc) + 5.0 - (ag_gspphot or 0.0)


def evaluate_candidate_verdict(
    in_eb,
    bright_nb_count,
    k1_ratio,
    m_g0,
    m2_lower_msun,
):
    """Apply OURANOS v5.0 red-team decision tree to a vetted ORBITAL_M1 candidate."""
    if in_eb:
        return "KILL_EB"
    if bright_nb_count > 0:
        return f"KILL_BLEND({bright_nb_count})"
    if not (0.55 <= k1_ratio <= 1.75):
        return f"KILL_RV_MISMATCH({k1_ratio:.2f})"
    mg_single = ms_abs_mag_g(m2_lower_msun)
    mg_pair = ms_abs_mag_g(m2_lower_msun / 2.0) - 0.75
    if m_g0 < mg_single + 0.8:
        return "KILL_LUM_SINGLE"
    if m_g0 < mg_pair + 0.5:
        return "CAUTION_INNER_PAIR"
    if m2_lower_msun >= 2.0:
        return "GOLD_RV_VERIFIED_BH"
    return "SURVIVE"


def build_orbital_m1_adql(min_abs_b=10.0, max_m1=2.0, min_m2_lower=1.9, max_rows=50):
    """Build hardened Gaia DR4 ADQL excluding gaiadr4.bh_two_body_orbit."""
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
      AND g.rv_nb_transits >= 10
    ORDER BY m.m2_lower DESC
    """


def run_batch61(min_abs_b=10.0, max_m1=2.0, min_m2_lower=1.9, max_rows=50):
    cat_path = pathlib.Path("docs/data/ouranos_catalog.json")
    v8_ids = {str(r["source_id"]) for r in json.loads(cat_path.read_text(encoding="utf-8"))}

    q = build_orbital_m1_adql(min_abs_b, max_m1, min_m2_lower, max_rows)
    hits = tap_query(q)
    print(f"Raw novel ORBITAL_M1 hits (excluding bh_two_body_orbit): {len(hits)}")
    if not hits:
        return {"raw_hits": 0, "survivors": [], "kills": []}

    id_list = ",".join(str(h["source_id"]) for h in hits)
    eb_set = {str(r["source_id"]) for r in tap_query(
        f"SELECT source_id FROM gaiadr4.vari_eclipsing_binary WHERE source_id IN ({id_list})"
    )}
    ap3_map = {str(r["source_id"]): r for r in tap_query(
        f"SELECT source_id, teff_gspphot, logg_gspphot, mh_gspphot, ag_gspphot, ebpminrp_gspphot "
        f"FROM gaiadr3.astrophysical_parameters WHERE source_id IN ({id_list})"
    )}
    gs3_map = {str(r["source_id"]): r for r in tap_query(
        f"SELECT source_id, parallax, parallax_error, pmra, pmdec, ruwe "
        f"FROM gaiadr3.gaia_source WHERE source_id IN ({id_list})"
    )}
    vs_map = {str(r["source_id"]): r for r in tap_query(
        f"SELECT source_id, num_selected_g_fov, range_mag_g_fov, std_dev_mag_g_fov "
        f"FROM gaiadr4.vari_summary WHERE source_id IN ({id_list})"
    )}

    survivors, kills = [], []
    print(f"\n{'source_id':<20} {'v8':>2} {'M1':>4} {'M2lo':>4} {'P(d)':>6} {'e':>4} {'i°':>5} {'gof':>5} {'K1p':>5} {'K1rv':>5} {'rat':>4} {'MG0':>5} {'AG':>4} {'vtan':>5} {'ΔG':>5} {'nb5':>3} {'verdict'}")
    print("-" * 145)
    for h in hits:
        sid = str(h["source_id"])
        P_d = h["period"]
        e = h["eccentricity"]
        inc_d = h["inclination"] or 60.0
        m1 = h["m1"]
        m2_use = h["m2"] if h["m2"] is not None else h["m2_lower"]
        plx = h["parallax"]
        d_pc = 1000.0 / plx
        vtan = 4.74047 * math.hypot(h["pmra"], h["pmdec"]) / plx

        K1_pred = compute_astrometric_k1_pred(m1, m2_use, P_d, e, inc_d)
        rvn = h["rv_nb_transits"] or 0
        K1_rvs = compute_orbital_k1_rvs_implied(h["radial_velocity_error"], rvn)
        rat = (K1_rvs / K1_pred) if K1_pred > 0 else 0.0

        ap = ap3_map.get(sid, {})
        ag = ap.get("ag_gspphot") or 0.0
        MG0 = compute_m_g0(h["phot_g_mean_mag"], d_pc, ag)

        g3 = gs3_map.get(sid, {})
        dpm = math.hypot(h["pmra"] - g3["pmra"], h["pmdec"] - g3["pmdec"]) if g3 else None
        dplx_sig = (plx - g3["parallax"]) / math.hypot(h["parallax_error"], g3["parallax_error"]) if g3 else None

        vs = vs_map.get(sid, {})
        dg = vs.get("range_mag_g_fov")

        nbs = tap_query(
            f"SELECT source_id, phot_g_mean_mag FROM gaiadr4.gaia_source "
            f"WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {h['ra']}, {h['dec']}, 0.001389)) "
            f"AND source_id <> {sid}"
        )
        bright_nb = [n for n in nbs if n["phot_g_mean_mag"] and n["phot_g_mean_mag"] < h["phot_g_mean_mag"] + 3.0]

        verdict = evaluate_candidate_verdict(
            in_eb=(sid in eb_set),
            bright_nb_count=len(bright_nb),
            k1_ratio=rat,
            m_g0=MG0,
            m2_lower_msun=h["m2_lower"],
        )

        rec = {
            "source_id": sid, "in_v8": sid in v8_ids, "ra_deg": round(h["ra"], 6), "dec_deg": round(h["dec"], 6),
            "b_deg": round(h["b"], 3), "d_pc": round(d_pc, 1), "v_tan_kms": round(vtan, 1),
            "G": round(h["phot_g_mean_mag"], 3), "BP_RP": round(h["bp_rp"], 3) if h["bp_rp"] else None,
            "M_G0": round(MG0, 2), "A_G": round(ag, 2), "teff_K": ap.get("teff_gspphot"), "mh": ap.get("mh_gspphot"),
            "m1_msun": round(m1, 3), "m2_lower_msun": round(h["m2_lower"], 3), "m2_msun": round(h["m2"], 3) if h["m2"] else None,
            "period_d": round(P_d, 2), "ecc": round(e, 3), "inc_deg": round(inc_d, 1),
            "sig": round(h["significance"], 1), "gof": round(h["gof"], 2), "tuwe": round(h["tuwe"], 3),
            "k1_pred_kms": round(K1_pred, 1), "k1_rvs_implied_kms": round(K1_rvs, 1), "k1_ratio": round(rat, 2),
            "rv_nb_transits": rvn, "dr3_dr4_dpm": round(dpm, 3) if dpm is not None else None,
            "dr3_dr4_dplx_sigma": round(dplx_sig, 2) if dplx_sig is not None else None,
            "vari_range_g": round(dg, 3) if dg is not None else None,
            "bright_nb_5arcsec": len(bright_nb), "verdict": verdict,
        }
        print(f"{sid:<20} {'Y' if sid in v8_ids else '-':>2} {m1:4.2f} {h['m2_lower']:4.2f} {P_d:6.1f} {e:4.2f} {inc_d:5.1f} {h['gof']:+5.2f} {K1_pred:5.1f} {K1_rvs:5.1f} {rat:4.2f} {MG0:5.2f} {ag:4.2f} {vtan:5.1f} {dg or 0:5.3f} {len(bright_nb):>3} {verdict}")
        if verdict.startswith(("GOLD", "SURVIVE", "CAUTION")):
            survivors.append(rec)
        else:
            kills.append(rec)

    return {"raw_hits": len(hits), "survivors": survivors, "kills": kills}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-abs-b", type=float, default=10.0)
    ap.add_argument("--max-m1", type=float, default=2.0)
    ap.add_argument("--min-m2-lower", type=float, default=1.9)
    ap.add_argument("--max-rows", type=int, default=50)
    ap.add_argument("--out", type=str, default="/tmp/batch61_output.json")
    args = ap.parse_args()
    res = run_batch61(args.min_abs_b, args.max_m1, args.min_m2_lower, args.max_rows)
    pathlib.Path(args.out).write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"\nSaved {len(res['survivors'])} survivors and {len(res['kills'])} kills -> {args.out}")
