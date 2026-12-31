import json
import os
import sys
import tempfile
import unittest
import urllib.error

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "engine"))
import ouranos_archive_pipeline as pipe


class TestOuranosArchivePipeline(unittest.TestCase):
    def test_chunked(self):
        self.assertEqual(pipe.chunked([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])
        with self.assertRaises(ValueError):
            pipe.chunked([1, 2], 0)

    def test_checkpoint_roundtrip_atomic(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "ckpt.json")
            ck = pipe.load_checkpoint(p)
            self.assertEqual(ck["targets"], {})
            ck["targets"]["1234567890123456789"] = {"source_id": "1234567890123456789", "gaia_source": {"ruwe": 1.1}}
            pipe.save_checkpoint(p, ck)
            ck2 = pipe.load_checkpoint(p)
            self.assertEqual(ck2["targets"]["1234567890123456789"]["gaia_source"]["ruwe"], 1.1)

    def test_dr4_to_dr3_fallback_tagging(self):
        calls = []

        def fake_query(sql, **kwargs):
            calls.append(sql)
            if "gaiadr4.gaia_source" in sql:
                raise urllib.error.HTTPError("https://example.invalid", 503, "Service Unavailable", {}, None)
            return [{"source_id": 5818874988883127552, "ruwe": 1.16, "phot_g_mean_mag": 9.49}]

        rows, prov = pipe.fetch_gaia_source_with_fallback(["5818874988883127552"], query_fn=fake_query)
        self.assertEqual(len(calls), 2)
        self.assertEqual(prov["status"], "OK_FALLBACK")
        self.assertEqual(prov["release"], "DR3_FALLBACK")
        self.assertEqual(rows["5818874988883127552"]["ruwe"], 1.16)

    def test_classify_tier1_dark_priority(self):
        res = pipe.classify_candidate({
            "shortlist_category": "GOLD_BH",
            "m1_msun": 3.96,
            "m2_msun": 4.79,
            "fluxratio_g": 0.0095,
            "fluxratio_lower": -0.0538,
            "fluxratio_upper": 0.0873,
            "period_d_dr4": 88.24,
            "dr3_period_d": 88.22,
            "ruwe": 1.16,
            "ipd_frac_multi_peak": 0,
        })
        self.assertEqual(res["vetting_tier"], "TIER_1_DARK_PRIORITY")
        self.assertIn("HIGH_Q_DARK_TENSION", res["flags"])

    def test_classify_unphysical_neg_flux_ci(self):
        res = pipe.classify_candidate({
            "shortlist_category": "HEAVY_KICK",
            "m1_msun": 4.02,
            "m2_msun": 3.37,
            "fluxratio_g": -0.0532,
            "fluxratio_lower": -0.0909,
            "fluxratio_upper": -0.0146,
            "period_d_dr4": 988.9,
        })
        self.assertEqual(res["vetting_tier"], "FLAGGED_NEG_FLUX_CI")
        self.assertIn("NEG_FLUX_CI_UNPHYSICAL", res["flags"])

    def test_classify_luminous_and_unstable(self):
        res = pipe.classify_candidate({
            "shortlist_category": "HEAVY_KICK",
            "m1_msun": 4.0,
            "m2_msun": 2.35,
            "fluxratio_g": 0.0918,
            "fluxratio_lower": 0.0607,
            "fluxratio_upper": 0.1265,
            "period_d_dr4": 1217.7,
            "dr3_period_d": 977.0,
            "dr3_gof": 13.3,
        })
        self.assertEqual(res["vetting_tier"], "FLAGGED_LUMINOUS_AND_UNSTABLE")
        self.assertIn("DR3_HIGH_GOF_GT5", res["flags"])

    def test_classify_simbad_known_binary_flag(self):
        res = pipe.classify_candidate({
            "shortlist_category": "GOLD_BH",
            "m1_msun": 4.0,
            "m2_msun": 4.0,
            "fluxratio_g": 0.01,
            "fluxratio_lower": -0.02,
            "fluxratio_upper": 0.04,
            "period_d_dr4": 200.0,
            "dr3_period_d": 200.1,
            "simbad": {"matches": [{"main_id": "V* ABC", "otype": "SB*"}]},
        })
        self.assertEqual(res["vetting_tier"], "FLAGGED_KNOWN_SIMBAD")

    def test_compute_abs_z_pc(self):
        self.assertAlmostEqual(pipe.compute_abs_z_pc(1000.0, 30.0), 500.0, places=1)
        self.assertIsNone(pipe.compute_abs_z_pc(None, 30.0))

    def test_exotics_mirror_byte_identical(self):
        p1 = os.path.join(os.path.dirname(__file__), "..", "data", "exotics_38_vetting_audit_20261231.json")
        p2 = os.path.join(os.path.dirname(__file__), "..", "docs", "data", "ouranos_exotics_38_vetted.json")
        with open(p1, "rb") as f1, open(p2, "rb") as f2:
            self.assertEqual(f1.read(), f2.read())


if __name__ == "__main__":
    unittest.main()
