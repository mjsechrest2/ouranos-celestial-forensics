#!/usr/bin/env python3
"""
OURANOS v8.2 — Universal Cross-Connection Engine (ouranos_connect_dots.py)

Quantifies physical cross-domain patterns across the full OURANOS v8.2 active
unconfirmed candidate registry:
  1. Compact-object mass tier distribution (BH-range, Mass-Gap, NS/Heavy, WD/Sub-Ch)
  2. Eccentricity vs. Orbital Period (tidal circularization vs. natal-kick signatures)
  3. High-eccentricity heavy dark-companion kick candidates (m2_lower >= 2.0 Msun, e >= 0.6)
  4. Galactic vertical height |z| = d * |sin(b)| thick-disk / halo ejection candidates
  5. Internal close co-moving / parallax-consistent candidate pairs (sep <= 60 arcsec)
  6. Data-quality & honesty accounting (unconstrained negative fluxratio_g fits, missing coords)

All entries are strictly labeled as UNCONFIRMED archival candidates pending follow-up spectroscopy.
"""
import json
import math
import statistics
from collections import Counter
from datetime import datetime, timezone

REG_PATH = "data/ouranos_v8_2_unified_registry.json"
OUT_PRIMARY = "data/ouranos_cross_connections.json"
OUT_DOCS = "docs/data/ouranos_cross_connections.json"


def main():
    with open(REG_PATH) as f:
        reg = json.load(f)
    entries = reg["entries"]
    n_total = len(entries)

    # 1. Mass tiers (using conservative lower bound m2_lower_msun)
    tiers = Counter()
    for e in entries:
        m = e.get("m2_lower_msun")
        if m is None:
            tiers["unclassified_no_m2_lower"] += 1
        elif m >= 3.0:
            tiers["bh_range_ge_3p0"] += 1
        elif m >= 2.0:
            tiers["mass_gap_2p0_to_3p0"] += 1
        elif m >= 1.4:
            tiers["heavy_compact_ns_1p4_to_2p0"] += 1
        else:
            tiers["sub_chandrasekhar_lt_1p4"] += 1

    # 2. Eccentricity vs Orbital Period bins
    bins = [
        ("P < 30 d", 0.0, 30.0),
        ("30–180 d", 30.0, 180.0),
        ("180–500 d", 180.0, 500.0),
        ("500–1000 d", 500.0, 1000.0),
        ("P >= 1000 d", 1000.0, 1e9),
    ]
    ep_stats = []
    for label, p0, p1 in bins:
        es = [
            float(e["eccentricity"])
            for e in entries
            if e.get("period_d") is not None
            and e.get("eccentricity") is not None
            and p0 <= float(e["period_d"]) < p1
        ]
        if es:
            hi_e = sum(1 for x in es if x >= 0.5)
            ep_stats.append({
                "period_bin": label,
                "count": len(es),
                "median_e": round(statistics.median(es), 3),
                "high_e_ge_0p5_count": hi_e,
                "high_e_ge_0p5_pct": round(100.0 * hi_e / len(es), 1),
            })

    # 3. Extreme eccentric heavy dark-companion kick candidates (m2_lower >= 2.0, e >= 0.6)
    kick_cands = []
    for e in entries:
        m = e.get("m2_lower_msun")
        ecc = e.get("eccentricity")
        if m is not None and ecc is not None and float(m) >= 2.0 and float(ecc) >= 0.6:
            kick_cands.append({
                "source_id": str(e["source_id"]),
                "batch": e.get("batch"),
                "m2_lower_msun": round(float(m), 3),
                "period_d": round(float(e["period_d"]), 1) if e.get("period_d") is not None else None,
                "eccentricity": round(float(ecc), 3),
                "dist_pc": e.get("dist_pc"),
                "dr3_dr4_gate": e.get("dr3_dr4_gate"),
            })
    kick_cands.sort(key=lambda x: (-x["m2_lower_msun"], -x["eccentricity"]))

    # 4. Galactic vertical height |z| = d * |sin(b)| thick-disk / halo candidates
    z_500 = 0
    z_1000 = 0
    halo_top = []
    mapped_z = 0
    for e in entries:
        d = e.get("dist_pc")
        b = e.get("gal_b_deg")
        if d is None or b is None:
            continue
        mapped_z += 1
        z_pc = abs(float(d) * math.sin(math.radians(float(b))))
        if z_pc >= 500.0:
            z_500 += 1
        if z_pc >= 1000.0:
            z_1000 += 1
            halo_top.append({
                "source_id": str(e["source_id"]),
                "batch": e.get("batch"),
                "z_pc": round(z_pc, 1),
                "dist_pc": round(float(d), 1),
                "gal_b_deg": round(float(b), 2),
                "m2_lower_msun": round(float(e["m2_lower_msun"]), 3) if e.get("m2_lower_msun") is not None else None,
                "eccentricity": round(float(e["eccentricity"]), 3) if e.get("eccentricity") is not None else None,
            })
    halo_top.sort(key=lambda x: -x["z_pc"])

    # 5. Internal close sky pairs (sep <= 60 arcsec) & parallax consistency (<= 3 sigma)
    coords = []
    for e in entries:
        ra, dec = e.get("ra_deg"), e.get("dec_deg")
        if ra is None or dec is None:
            continue
        coords.append((
            float(ra), float(dec), str(e["source_id"]),
            e.get("parallax_mas"), e.get("parallax_error_mas"),
            e.get("m2_lower_msun"),
        ))
    coords.sort(key=lambda x: x[1])  # sort by Dec for O(N log N) sweep
    pairs = []
    for i in range(len(coords)):
        ra1, dec1, s1, p1, e1, m1 = coords[i]
        cosd = math.cos(math.radians(dec1))
        for j in range(i + 1, len(coords)):
            ra2, dec2, s2, p2, e2, m2 = coords[j]
            if dec2 - dec1 > 60.0 / 3600.0:
                break
            dra = abs(ra1 - ra2)
            if dra > 180:
                dra = 360 - dra
            sep_arcsec = math.hypot(dra * cosd, dec2 - dec1) * 3600.0
            if sep_arcsec <= 60.0:
                plx_sig = None
                if None not in (p1, e1, p2, e2):
                    sig = math.hypot(float(e1), float(e2))
                    if sig > 0:
                        plx_sig = round(abs(float(p1) - float(p2)) / sig, 2)
                pairs.append({
                    "source_a": s1,
                    "source_b": s2,
                    "sep_arcsec": round(sep_arcsec, 2),
                    "parallax_sigma_diff": plx_sig,
                    "comoving_candidate": (plx_sig is not None and plx_sig <= 3.0),
                })

    # 6. Honesty / coverage summary
    neg_fr = sum(1 for e in entries if e.get("fluxratio_g") is not None and float(e["fluxratio_g"]) < 0)
    fr_tot = sum(1 for e in entries if e.get("fluxratio_g") is not None)
    null_coords = sum(1 for e in entries if e.get("ra_deg") is None or e.get("dec_deg") is None)

    out = {
        "schema_version": "ouranos_cross_connections_v1.0",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status_note": "All candidates are UNCONFIRMED archival leads pending follow-up spectroscopy.",
        "total_active_candidates": n_total,
        "mass_tiers_m2_lower": dict(tiers),
        "eccentricity_period_distribution": ep_stats,
        "high_ecc_heavy_kick_candidates": {
            "criteria": "m2_lower_msun >= 2.0 AND eccentricity >= 0.6",
            "count": len(kick_cands),
            "top_10": kick_cands[:10],
        },
        "galactic_height_halo_analysis": {
            "mapped_with_dist_and_b": mapped_z,
            "thick_disk_or_halo_ge_500pc": z_500,
            "halo_ge_1000pc": z_1000,
            "top_10_highest_z": halo_top[:10],
        },
        "internal_close_pairs_60arcsec": {
            "total_pairs_le_60arcsec": len(pairs),
            "parallax_consistent_pairs_le_3sigma": sum(1 for p in pairs if p["comoving_candidate"]),
            "pairs": sorted(pairs, key=lambda x: x["sep_arcsec"])[:20],
        },
        "honesty_and_coverage": {
            "fluxratio_g_negative": neg_fr,
            "fluxratio_g_total": fr_tot,
            "missing_ra_dec_rows": null_coords,
        },
    }

    payload = json.dumps(out, indent=2)
    with open(OUT_PRIMARY, "w") as f:
        f.write(payload)
    with open(OUT_DOCS, "w") as f:
        f.write(payload)

    print("=== OURANOS UNIVERSAL CROSS-CONNECTIONS ===")
    print(f"Total active candidates: {n_total}")
    print("Mass tiers (m2_lower):", dict(tiers))
    print("Eccentricity vs Period:")
    for row in ep_stats:
        print(f"  {row['period_bin']:>12}: n={row['count']:4d}, med_e={row['median_e']:.3f}, e>=0.5: {row['high_e_ge_0p5_count']} ({row['high_e_ge_0p5_pct']}%)")
    print(f"Heavy high-e kick candidates (m2_lower>=2.0, e>=0.6): {len(kick_cands)}")
    print(f"  Top 3: {kick_cands[:3]}")
    print(f"Galactic height |z| (mapped={mapped_z}): >=500 pc: {z_500}, >=1000 pc: {z_1000}")
    print(f"  Top 3 highest |z|: {halo_top[:3]}")
    print(f"Close sky pairs (<=60 arcsec): {len(pairs)} (parallax <=3 sigma: {sum(1 for p in pairs if p['comoving_candidate'])})")


if __name__ == "__main__":
    main()
