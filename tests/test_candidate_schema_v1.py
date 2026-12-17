import json
import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "engine"))

import validate_candidate_schema as vcs


class TestCandidateSchemaV1(unittest.TestCase):
    def test_followup_targets_v1_passes_validator(self):
        res = vcs.run_validation(REPO_ROOT)
        self.assertTrue(res["ok"], f"Schema validation errors: {res['errors']}")
        self.assertEqual(res["records_checked"], 10)

    def test_rejects_numeric_source_id_and_calibrated_score(self):
        bad = {
            "schema_version": "ouranos_candidate_v1",
            "catalog_version": "v8.0",
            "vetter_version": "v6.0",
            "observed": {
                "source_id": 3232591299792476672,
                "ra_deg": 71.7989,
                "dec_deg": 2.1610,
            },
            "derived": {
                "extinction_status": "EXTINCTION_UNAVAILABLE",
                "rv_amplitude_source": "UNAVAILABLE",
                "astrometric_consistency": "UNAVAILABLE",
            },
            "hypothesized": {
                "verdict": "CANDIDATE_STAGED_PRIORITY_FREEZE",
                "score_calibrated_probability": True,
            },
        }
        errs = vcs.validate_candidate_v1(bad, 0)
        self.assertTrue(any("source_id" in e for e in errs))
        self.assertTrue(any("score_calibrated_probability" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
