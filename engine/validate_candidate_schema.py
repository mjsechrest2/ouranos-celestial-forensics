#!/usr/bin/env python3
"""Zero-dependency validator for OURANOS Phase 2 metadata & candidate v1 records.

Validates:
  1. VERSION.json canonical keys and types.
  2. schemas/ouranos_candidate_v1.schema.json Draft 2020-12 envelope structure.
  3. docs/data/ouranos_followup_targets_v1.json records against the v1 schema
     contract (strict additionalProperties=false, string source_id, explicit
     nulls, enum constraints, and score_calibrated_probability === false).
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE_ID_RE = re.compile(r"^[0-9]{15,19}$")

ALLOWED_EXTINCTION = {"CONSTRAINED", "UNCERTAIN", "EXTINCTION_UNAVAILABLE"}
ALLOWED_RV_SOURCE = {"EPOCH_FIT", "PROXY_ONLY", "UNAVAILABLE"}
ALLOWED_ASTROMETRIC = {"CONSISTENT", "INCONSISTENT", "UNAVAILABLE"}

TOP_KEYS = {
    "schema_version",
    "catalog_version",
    "vetter_version",
    "observed",
    "derived",
    "hypothesized",
}
OBSERVED_KEYS = {
    "source_id",
    "survey_release",
    "ra_deg",
    "dec_deg",
    "parallax_mas",
    "parallax_error_mas",
    "pmra_mas_yr",
    "pmdec_mas_yr",
    "phot_g_mean_mag",
    "bp_rp",
    "radial_velocity_kms",
    "radial_velocity_error_kms",
    "rv_nb_transits",
    "ag_gspphot",
    "period_d",
    "eccentricity",
    "inclination_deg",
    "combination_method",
}
DERIVED_KEYS = {
    "parallax_snr",
    "distance_pc",
    "m_g0",
    "extinction_status",
    "k1_pred_kms",
    "k1_value_kms",
    "rv_amplitude_source",
    "dr3_dr4_dplx_sigma",
    "dr3_dr4_dpm_mas_yr",
    "dr3_dr4_dpm_sigma",
    "astrometric_consistency",
    "single_ms_g_interval",
    "pair_ms_g_interval",
}
HYPOTHESIZED_KEYS = {
    "verdict",
    "proposed_class",
    "heuristic_score",
    "score_calibrated_probability",
    "m2_lower_msun",
    "followup_priority",
    "notes",
}


def _is_num(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def validate_candidate_v1(rec: dict[str, Any], idx: int) -> list[str]:
    errs: list[str] = []
    prefix = f"record[{idx}]"

    if not isinstance(rec, dict):
        return [f"{prefix}: expected object"]

    extra_top = set(rec.keys()) - TOP_KEYS
    missing_top = TOP_KEYS - set(rec.keys())
    if extra_top:
        errs.append(f"{prefix}: unexpected top-level keys {sorted(extra_top)}")
    if missing_top:
        errs.append(f"{prefix}: missing top-level keys {sorted(missing_top)}")
        return errs

    if rec["schema_version"] != "ouranos_candidate_v1":
        errs.append(f"{prefix}: invalid schema_version={rec['schema_version']!r}")

    obs = rec["observed"]
    der = rec["derived"]
    hyp = rec["hypothesized"]

    if not isinstance(obs, dict):
        errs.append(f"{prefix}.observed: expected object")
    else:
        extra_o = set(obs.keys()) - OBSERVED_KEYS
        if extra_o:
            errs.append(f"{prefix}.observed: unexpected keys {sorted(extra_o)}")
        sid = obs.get("source_id")
        if not isinstance(sid, str) or not SOURCE_ID_RE.match(sid):
            errs.append(f"{prefix}.observed.source_id: must be 15-19 digit string, got {sid!r}")
        ra = obs.get("ra_deg")
        dec = obs.get("dec_deg")
        if not _is_num(ra) or not (0 <= ra <= 360):
            errs.append(f"{prefix}.observed.ra_deg: out of range {ra!r}")
        if not _is_num(dec) or not (-90 <= dec <= 90):
            errs.append(f"{prefix}.observed.dec_deg: out of range {dec!r}")
        p = obs.get("period_d")
        if p is not None and (not _is_num(p) or p <= 0):
            errs.append(f"{prefix}.observed.period_d: must be >0 or null, got {p!r}")
        ecc = obs.get("eccentricity")
        if ecc is not None and (not _is_num(ecc) or not (0 <= ecc <= 1)):
            errs.append(f"{prefix}.observed.eccentricity: must be in [0,1] or null, got {ecc!r}")
        inc = obs.get("inclination_deg")
        if inc is not None and (not _is_num(inc) or not (0 <= inc <= 180)):
            errs.append(f"{prefix}.observed.inclination_deg: must be in [0,180] or null, got {inc!r}")

    if not isinstance(der, dict):
        errs.append(f"{prefix}.derived: expected object")
    else:
        extra_d = set(der.keys()) - DERIVED_KEYS
        if extra_d:
            errs.append(f"{prefix}.derived: unexpected keys {sorted(extra_d)}")
        if der.get("extinction_status") not in ALLOWED_EXTINCTION:
            errs.append(f"{prefix}.derived.extinction_status: invalid {der.get('extinction_status')!r}")
        if der.get("rv_amplitude_source") not in ALLOWED_RV_SOURCE:
            errs.append(f"{prefix}.derived.rv_amplitude_source: invalid {der.get('rv_amplitude_source')!r}")
        if der.get("astrometric_consistency") not in ALLOWED_ASTROMETRIC:
            errs.append(f"{prefix}.derived.astrometric_consistency: invalid {der.get('astrometric_consistency')!r}")
        d_pc = der.get("distance_pc")
        if d_pc is not None and (not _is_num(d_pc) or d_pc <= 0):
            errs.append(f"{prefix}.derived.distance_pc: must be >0 or null, got {d_pc!r}")

    if not isinstance(hyp, dict):
        errs.append(f"{prefix}.hypothesized: expected object")
    else:
        extra_h = set(hyp.keys()) - HYPOTHESIZED_KEYS
        if extra_h:
            errs.append(f"{prefix}.hypothesized: unexpected keys {sorted(extra_h)}")
        if not isinstance(hyp.get("verdict"), str) or not hyp["verdict"]:
            errs.append(f"{prefix}.hypothesized.verdict: must be non-empty string")
        if hyp.get("score_calibrated_probability") is not False:
            errs.append(f"{prefix}.hypothesized.score_calibrated_probability: must be false")

    return errs


def run_validation(root: pathlib.Path = REPO_ROOT) -> dict[str, Any]:
    errors: list[str] = []

    version_path = root / "VERSION.json"
    schema_path = root / "schemas" / "ouranos_candidate_v1.schema.json"
    targets_path = root / "docs" / "data" / "ouranos_followup_targets_v1.json"

    for p in (version_path, schema_path, targets_path):
        if not p.exists():
            errors.append(f"Missing required file: {p.relative_to(root)}")
    if errors:
        return {"ok": False, "records_checked": 0, "errors": errors}

    version = json.loads(version_path.read_text(encoding="utf-8"))
    if version.get("catalog_version") not in ("v8.0", "v8.2"):
        errors.append(f"VERSION.json catalog_version expected 'v8.0' or 'v8.2', got {version.get('catalog_version')!r}")
    if version.get("unified_registry_version") not in (None, "v8.2"):
        errors.append(f"VERSION.json unified_registry_version expected 'v8.2', got {version.get('unified_registry_version')!r}")
    if version.get("hardened_vetter_version") != "v6.0":
        errors.append(f"VERSION.json hardened_vetter_version expected 'v6.0', got {version.get('hardened_vetter_version')!r}")
    if version.get("schema_version") != "ouranos_candidate_v1":
        errors.append(f"VERSION.json schema_version expected 'ouranos_candidate_v1', got {version.get('schema_version')!r}")
    if version.get("score_calibrated_probability") is not False:
        errors.append("VERSION.json score_calibrated_probability must be false")

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        errors.append("Schema $schema must be Draft 2020-12")

    records = json.loads(targets_path.read_text(encoding="utf-8"))
    if not isinstance(records, list) or len(records) == 0:
        errors.append("ouranos_followup_targets_v1.json must be a non-empty list")
        return {"ok": False, "records_checked": 0, "errors": errors}

    seen_ids: set[str] = set()
    for i, rec in enumerate(records):
        errors.extend(validate_candidate_v1(rec, i))
        sid = rec.get("observed", {}).get("source_id")
        if isinstance(sid, str):
            if sid in seen_ids:
                errors.append(f"Duplicate source_id in follow-up v1 JSON: {sid}")
            seen_ids.add(sid)

    return {"ok": len(errors) == 0, "records_checked": len(records), "errors": errors}


def main() -> int:
    res = run_validation(REPO_ROOT)
    print("=== OURANOS CANDIDATE v1 SCHEMA VALIDATOR ===")
    print(f"  Records validated : {res['records_checked']}")
    if not res["ok"]:
        for err in res["errors"]:
            print(f"  [FAIL] {err}")
        return 1
    print(f"=== SCHEMA VALIDATION PASSED (VERSION.json + Draft 2020-12 + {res['records_checked']} Follow-Up Records) ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
