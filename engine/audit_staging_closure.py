#!/usr/bin/env python3
"""Audit OURANOS Batches 52-62 staging JSON artifacts & priority-freeze provenance.

Verifies:
  1. All 11 Batch 52-62 staging JSON files exist, parse cleanly, and preserve
     the immutable v8.0 baseline (baseline_active == 301, promoted == 0).
  2. Priority-freeze JSON for G 82-48 (3232591299792476672) exists and parses cleanly.
  3. Reports exact SHA-256 digest of the priority-freeze file for provenance.
  4. Confirms Batch 60 records all 8 named Gaia BH blind recoveries plus the
     2 reclassified bh_two_body_orbit recoveries (10/10 total).
"""
import hashlib
import json
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent

EXPECTED_STAGING_BATCHES = [
    "exotic_hunt_batch52_20261216.json",
    "planet_hunt_batch53_20261216.json",
    "planet_hunt_batch54_20261216.json",
    "planet_hunt_batch55_20261216.json",
    "planet_exotic_batch56_20261216.json",
    "halo_ns_sb1_batch57_20261216.json",
    "halo_ns_deep_audit_batch58_20261216.json",
    "lowmass_sb1_bh_batch59_20261216.json",
    "highlat_bh_batch60_20261216.json",
    "ns_desert_batch61_20261216.json",
    "dr4_closure_batch62_20261216.json",
]

PRIORITY_FREEZE_REL = "data/priority/2026-12-16_3232591299792476672.json"
EXPECTED_PRIORITY_ID = "3232591299792476672"


def run_audit(repo_root=REPO_ROOT):
    errors = []
    staging_dir = repo_root / "data" / "staging"
    checked = 0

    for fname in EXPECTED_STAGING_BATCHES:
        p = staging_dir / fname
        if not p.exists():
            errors.append(f"Missing staging artifact: data/staging/{fname}")
            continue
        try:
            obj = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"Invalid JSON in {fname}: {e}")
            continue
        if obj.get("mode") != "staging_only":
            errors.append(f"{fname}: expected mode='staging_only', got {obj.get('mode')!r}")
        if obj.get("baseline_version") != "v8.0":
            errors.append(f"{fname}: expected baseline_version='v8.0', got {obj.get('baseline_version')!r}")
        if obj.get("baseline_active") != 301:
            errors.append(f"{fname}: expected baseline_active=301, got {obj.get('baseline_active')!r}")
        if "promoted" in obj and obj.get("promoted") != 0:
            errors.append(f"{fname}: expected promoted=0, got {obj.get('promoted')!r}")
        checked += 1

    # Verify Batch 60 10/10 ESA bh_two_body_orbit blind recoveries
    b60_path = staging_dir / "highlat_bh_batch60_20261216.json"
    b60_total = 0
    if b60_path.exists():
        b60 = json.loads(b60_path.read_text(encoding="utf-8"))
        named = b60.get("official_dr4_bh_blind_recoveries", [])
        reclass = [
            c for c in b60.get("crown_jewel_novel_candidates", [])
            if c.get("priority") == "RECLASSIFIED_BLIND_RECOVERY"
        ]
        b60_total = len(named) + len(reclass)
        if b60_total != 10:
            errors.append(f"Batch 60: expected 10 total bh_two_body_orbit blind recoveries, got {b60_total}")

    # Verify priority-freeze file + compute SHA-256
    pf_path = repo_root / PRIORITY_FREEZE_REL
    pf_sha256 = None
    if not pf_path.exists():
        errors.append(f"Missing priority-freeze file: {PRIORITY_FREEZE_REL}")
    else:
        raw = pf_path.read_bytes()
        pf_sha256 = hashlib.sha256(raw).hexdigest()
        pf_obj = json.loads(raw.decode("utf-8"))
        if str(pf_obj.get("source_id")) != EXPECTED_PRIORITY_ID:
            errors.append(
                f"Priority-freeze source_id mismatch: expected {EXPECTED_PRIORITY_ID}, got {pf_obj.get('source_id')!r}"
            )

    return {
        "ok": len(errors) == 0,
        "staging_checked": checked,
        "b60_blind_recoveries": b60_total,
        "priority_freeze_sha256": pf_sha256,
        "errors": errors,
    }


def main():
    res = run_audit()
    print("=== OURANOS STAGING CLOSURE AUDITOR (Batches 52–62) ===")
    print(f"  Staging artifacts checked : {res['staging_checked']} / {len(EXPECTED_STAGING_BATCHES)}")
    print(f"  Batch 60 ESA BH recoveries: {res['b60_blind_recoveries']} / 10")
    print(f"  Priority-freeze SHA-256   : {res['priority_freeze_sha256']}")
    if not res["ok"]:
        for err in res["errors"]:
            print(f"  [FAIL] {err}")
        sys.exit(1)
    print("=== STAGING CLOSURE AUDIT PASSED (IMMUTABLE v8.0 BASELINE INTACT) ===")


if __name__ == "__main__":
    main()
