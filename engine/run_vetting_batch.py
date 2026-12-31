#!/usr/bin/env python3
"""
CLI runner for the OURANOS Scalable Multi-Archive Vetting Pipeline.

Examples:
  # Retry missing DR4/DR3 gaia_source + SIMBAD + VizieR on Tier-1 + halo leader:
  python3 engine/run_vetting_batch.py --source tier1 --chunk-size 6

  # Complete all 38 shortlist targets with resumable checkpointing:
  python3 engine/run_vetting_batch.py --source exotics38 --chunk-size 12 --retry-missing

  # Scale out to the full 7,596-candidate registry (Gaia TAP only, chunked):
  python3 engine/run_vetting_batch.py --source registry --offset 0 --limit 100 --chunk-size 25 --skip-cones
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from typing import Any, Dict, List

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ouranos_archive_pipeline as pipe  # noqa: E402

TIER1_PLUS_HALO = [
    "5818874988883127552",
    "471785905309371520",
    "5862730831259845504",
    "2067310631656421248",
    "2222137468167120896",
    "6450739165730115840",
]

EXOTICS_DATA_PATH = "data/exotics_38_vetting_audit_20261231.json"
EXOTICS_DOCS_PATH = "docs/data/ouranos_exotics_38_vetted.json"
REGISTRY_PATH = "data/ouranos_v8_2_unified_registry.json"
SUMMARY_DOCS_PATH = "docs/data/ouranos_vetting_summary.json"


def _load_targets(source: str, offset: int, limit: int) -> List[Dict[str, Any]]:
    if source in ("exotics38", "tier1"):
        with open(EXOTICS_DATA_PATH, encoding="utf-8") as f:
            ex = json.load(f)
        rows = ex["candidates"]
        if source == "tier1":
            rows = [r for r in rows if r["source_id"] in set(TIER1_PLUS_HALO)]
        return rows[offset : (offset + limit if limit > 0 else None)]

    with open(REGISTRY_PATH, encoding="utf-8") as f:
        reg = json.load(f)
    entries = reg["entries"]
    # Prioritize BH-range & dark candidates first
    entries = sorted(
        entries,
        key=lambda r: (
            -(r.get("m2_lower_msun") or -1.0),
            (r.get("fluxratio_g") if r.get("fluxratio_g") is not None else 9.9),
        ),
    )
    sliced = entries[offset : (offset + limit if limit > 0 else None)]
    out: List[Dict[str, Any]] = []
    for r in sliced:
        out.append({
            "source_id": str(r["source_id"]),
            "shortlist_category": "REGISTRY",
            "ra_deg": r.get("ra_deg"),
            "dec_deg": r.get("dec_deg"),
            "dist_pc": r.get("dist_pc"),
            "abs_z_pc": pipe.compute_abs_z_pc(r.get("dist_pc"), r.get("gal_b_deg")),
            "batch": r.get("batch"),
            "period_d_dr4": r.get("period_d"),
            "eccentricity_dr4": r.get("eccentricity"),
            "m1_msun": r.get("m1_msun"),
            "m2_msun": r.get("m2_msun"),
            "m2_lower_msun": r.get("m2_lower_msun"),
            "m2_upper_msun": r.get("m2_upper_msun"),
            "fluxratio_g": r.get("fluxratio_g"),
        })
    return out


def _sync_exotics_and_summary(ckpt: Dict[str, Any], registry_total: int) -> None:
    targets_map = ckpt.get("targets", {})
    with open(EXOTICS_DATA_PATH, encoding="utf-8") as f:
        ex = json.load(f)

    tier_counts: Dict[str, int] = {}
    enriched = 0
    simbad_ok = 0
    twomass_ok = 0
    allwise_ok = 0

    for c in ex["candidates"]:
        sid = str(c["source_id"])
        rec = targets_map.get(sid)
        if rec:
            gs = rec.get("gaia_source") or {}
            if gs:
                enriched += 1
                for k in (
                    "ruwe", "ipd_frac_multi_peak", "phot_g_mean_mag", "bp_rp",
                    "teff_gspphot", "logg_gspphot", "mh_gspphot", "ag_gspphot",
                    "parallax", "parallax_over_error", "rv_nb_transits",
                    "radial_velocity", "radial_velocity_error",
                    "astrometric_excess_noise_sig", "non_single_star",
                    "phot_variable_flag",
                ):
                    if gs.get(k) is not None:
                        c[k] = round(float(gs[k]), 4) if isinstance(gs[k], (int, float)) else gs[k]
                c["gaia_source_release"] = (rec.get("provenance", {}).get("gaia_source") or {}).get("release")
            if rec.get("simbad"):
                c["simbad"] = rec["simbad"]
                if rec["simbad"].get("status") == "OK":
                    simbad_ok += 1
            if rec.get("twomass"):
                c["twomass"] = rec["twomass"]
                if rec["twomass"].get("status") == "OK":
                    twomass_ok += 1
            if rec.get("allwise"):
                c["allwise"] = rec["allwise"]
                if rec["allwise"].get("status") == "OK":
                    allwise_ok += 1

        verdict = pipe.classify_candidate(c)
        c["vetting_tier"] = verdict["vetting_tier"]
        c["verdict"] = verdict["verdict"]
        c["flags"] = verdict["flags"]
        if verdict["mass_ratio_q"] is not None:
            c["mass_ratio_q"] = verdict["mass_ratio_q"]
        if verdict["dr3_dr4_period_diff_pct"] is not None:
            c["dr3_dr4_period_diff_pct"] = verdict["dr3_dr4_period_diff_pct"]

        t = c["vetting_tier"]
        tier_counts[t] = tier_counts.get(t, 0) + 1

    tier_order = [
        "EXCLUDED_KNOWN_OBJ",
        "TIER_1_DARK_PRIORITY",
        "TIER_2_WATCHLIST",
        "FLAGGED_KNOWN_SIMBAD",
        "FLAGGED_ORBIT_UNSTABLE",
        "FLAGGED_LUMINOUS",
        "FLAGGED_LUMINOUS_AND_UNSTABLE",
        "FLAGGED_NEG_FLUX_CI",
    ]
    ex["candidates"].sort(
        key=lambda x: (
            tier_order.index(x["vetting_tier"]) if x["vetting_tier"] in tier_order else 99,
            -(x.get("m2_lower_msun") or 0),
        )
    )
    ex["audit_date_utc"] = pipe.utc_now_iso()[:10]
    ex["tier_counts"] = {t: tier_counts[t] for t in tier_order if tier_counts.get(t, 0) > 0}
    ex["flagged_total"] = sum(v for k, v in tier_counts.items() if k.startswith("FLAGGED_") or k == "EXCLUDED_KNOWN_OBJ")
    ex["surviving_total"] = sum(v for k, v in tier_counts.items() if k.startswith("TIER_"))
    ex["checkpoint_coverage"] = {
        "shortlist_total": len(ex["candidates"]),
        "gaia_source_enriched": enriched,
        "simbad_checked_ok": simbad_ok,
        "twomass_checked_ok": twomass_ok,
        "allwise_checked_ok": allwise_ok,
        "checkpoint_total_targets": len(targets_map),
        "registry_total_targets": registry_total,
    }

    pipe.atomic_write_json(EXOTICS_DATA_PATH, ex)
    pipe.atomic_write_json(EXOTICS_DOCS_PATH, ex)

    # Lightweight coverage summary for portal header / progress bar
    summary = {
        "schema": "ouranos_vetting_summary_v1",
        "updated_utc": pipe.utc_now_iso(),
        "pipeline_module": "engine/ouranos_archive_pipeline.py",
        "checkpoint_path": "data/vetting_checkpoint_v1.json",
        "registry_total_targets": registry_total,
        "checkpoint_total_targets": len(targets_map),
        "checkpoint_pct_of_registry": round(len(targets_map) / max(1, registry_total) * 100.0, 2),
        "shortlist_total": len(ex["candidates"]),
        "shortlist_gaia_source_enriched": enriched,
        "shortlist_simbad_ok": simbad_ok,
        "shortlist_twomass_ok": twomass_ok,
        "shortlist_allwise_ok": allwise_ok,
        "tier_counts": ex["tier_counts"],
    }
    pipe.atomic_write_json(SUMMARY_DOCS_PATH, summary)


def main() -> int:
    ap = argparse.ArgumentParser(description="OURANOS Scalable Multi-Archive Vetting Runner")
    ap.add_argument("--source", choices=("tier1", "exotics38", "registry"), default="tier1")
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--chunk-size", type=int, default=10)
    ap.add_argument("--checkpoint", default="data/vetting_checkpoint_v1.json")
    ap.add_argument("--skip-cones", action="store_true", help="Skip SIMBAD/VizieR cone queries (faster bulk Gaia sweeps)")
    ap.add_argument("--retry-missing", action="store_true", help="Only re-query missing/UNAVAILABLE archive checks")
    ap.add_argument("--sleep", type=float, default=1.0, help="Seconds between chunks")
    ap.add_argument("--sync-exotics", action="store_true", default=True)
    args = ap.parse_args()

    with open(REGISTRY_PATH, encoding="utf-8") as f:
        registry_total = len(json.load(f)["entries"])

    targets = _load_targets(args.source, args.offset, args.limit)
    ckpt = pipe.load_checkpoint(args.checkpoint)
    tmap = ckpt["targets"]

    print(f"[PIPELINE] source={args.source} targets={len(targets)} chunk_size={args.chunk_size} skip_cones={args.skip_cones}")

    chunks = pipe.chunked(targets, args.chunk_size)
    for ci, ch in enumerate(chunks, 1):
        ch_ids = [str(r["source_id"]) for r in ch]

        # Decide which IDs need gaia_source
        need_gs = []
        for sid in ch_ids:
            rec = tmap.get(sid, {})
            if args.retry_missing:
                if not rec.get("gaia_source"):
                    need_gs.append(sid)
            elif "gaia_source" not in rec:
                need_gs.append(sid)

        if need_gs:
            gs_map, gs_prov = pipe.fetch_gaia_source_with_fallback(need_gs)
            print(f"  [Chunk {ci}/{len(chunks)}] gaia_source {gs_prov['status']} ({gs_prov.get('release')}) rows={gs_prov.get('rows', 0)}")
            for sid in need_gs:
                rec = tmap.setdefault(sid, {"source_id": sid, "provenance": {}})
                rec.setdefault("provenance", {})["gaia_source"] = gs_prov
                if sid in gs_map:
                    rec["gaia_source"] = gs_map[sid]
        else:
            print(f"  [Chunk {ci}/{len(chunks)}] gaia_source already checkpointed for {len(ch_ids)} targets")

        # Optional per-target cone checks (SIMBAD + 2MASS + AllWISE)
        if not args.skip_cones:
            for r in ch:
                sid = str(r["source_id"])
                ra, dec = r.get("ra_deg"), r.get("dec_deg")
                if ra is None or dec is None:
                    continue
                rec = tmap.setdefault(sid, {"source_id": sid, "provenance": {}})

                if (not rec.get("simbad")) or (args.retry_missing and rec["simbad"].get("status") != "OK"):
                    rec["simbad"] = pipe.query_simbad_cone(float(ra), float(dec), radius_arcsec=10.0)
                    print(f"    SIMBAD {sid}: {rec['simbad']['status']} matches={rec['simbad'].get('match_count', 0)}")

                if (not rec.get("twomass")) or (args.retry_missing and rec["twomass"].get("status") != "OK"):
                    rec["twomass"] = pipe.query_vizier_catalog_cone(
                        "II/246/out", float(ra), float(dec), radius_arcsec=5.0, out_cols="_r,2MASS,Jmag,Hmag,Kmag"
                    )
                    print(f"    2MASS  {sid}: {rec['twomass']['status']} matches={rec['twomass'].get('match_count', 0)}")

                if (not rec.get("allwise")) or (args.retry_missing and rec["allwise"].get("status") != "OK"):
                    rec["allwise"] = pipe.query_vizier_catalog_cone(
                        "II/328/allwise", float(ra), float(dec), radius_arcsec=5.0, out_cols="_r,AllWISE,W1mag,W2mag,W3mag"
                    )
                    print(f"    WISE   {sid}: {rec['allwise']['status']} matches={rec['allwise'].get('match_count', 0)}")

        # Persist checkpoint after every chunk (resumable!)
        pipe.save_checkpoint(args.checkpoint, ckpt)
        if ci < len(chunks) and args.sleep > 0:
            time.sleep(args.sleep)

    if args.sync_exotics:
        _sync_exotics_and_summary(ckpt, registry_total)
        print(f"[SYNC] Updated {EXOTICS_DATA_PATH}, {EXOTICS_DOCS_PATH}, and {SUMMARY_DOCS_PATH}")

    print(f"[DONE] Checkpoint now holds {len(tmap)} unique target records ({args.checkpoint})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
