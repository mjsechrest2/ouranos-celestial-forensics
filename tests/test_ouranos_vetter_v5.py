import json
import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "engine"))

import ouranos_bh_vetter_v5 as vetter


class TestOuranosVetterV5(unittest.TestCase):
    def test_ms_abs_mag_g_monotonic(self):
        masses = [0.8, 1.1, 1.4, 1.8, 2.3, 2.8, 3.5]
        mags = [vetter.ms_abs_mag_g(m) for m in masses]
        self.assertEqual(mags, sorted(mags, reverse=True))

    def test_compute_astrometric_k1_pred_bh1_scale(self):
        # Gaia BH1-like orbit: M1~0.93, M2~9.6, P~185.6 d, e~0.45, i~126.6 deg
        k1 = vetter.compute_astrometric_k1_pred(0.93, 9.6, 185.6, 0.45, 126.6)
        self.assertGreater(k1, 55.0)
        self.assertLess(k1, 90.0)
        self.assertEqual(vetter.compute_astrometric_k1_pred(0.0, 2.0, 100.0, 0.1, 60.0), 0.0)

    def test_compute_orbital_k1_rvs_implied(self):
        self.assertAlmostEqual(vetter.compute_orbital_k1_rvs_implied(2.0, 18), 12.0, places=5)
        self.assertEqual(vetter.compute_orbital_k1_rvs_implied(0.0, 20), 0.0)
        self.assertEqual(vetter.compute_orbital_k1_rvs_implied(2.0, 0), 0.0)

    def test_compute_m_g0(self):
        # At 10 pc with 0 extinction, M_G0 == phot_g_mean_mag
        self.assertAlmostEqual(vetter.compute_m_g0(5.0, 10.0, 0.0), 5.0, places=5)
        self.assertAlmostEqual(vetter.compute_m_g0(10.0, 100.0, 1.2), 3.8, places=5)
        with self.assertRaises(ValueError):
            vetter.compute_m_g0(10.0, 0.0, 0.0)

    def test_evaluate_candidate_verdict_decision_tree(self):
        self.assertEqual(vetter.evaluate_candidate_verdict(True, 0, 1.0, 4.5, 2.5), "KILL_EB")
        self.assertEqual(vetter.evaluate_candidate_verdict(False, 2, 1.0, 4.5, 2.5), "KILL_BLEND(2)")
        self.assertEqual(vetter.evaluate_candidate_verdict(False, 0, 0.40, 4.5, 2.5), "KILL_RV_MISMATCH(0.40)")
        self.assertEqual(vetter.evaluate_candidate_verdict(False, 0, 1.90, 4.5, 2.5), "KILL_RV_MISMATCH(1.90)")
        # M2_lower = 2.5 => mg_single=0.5 (cutoff 1.3), mg_pair=3.8-0.75=3.05 (cutoff 3.55)
        self.assertEqual(vetter.evaluate_candidate_verdict(False, 0, 1.0, 1.0, 2.5), "KILL_LUM_SINGLE")
        self.assertEqual(vetter.evaluate_candidate_verdict(False, 0, 1.0, 2.8, 2.5), "CAUTION_INNER_PAIR")
        self.assertEqual(vetter.evaluate_candidate_verdict(False, 0, 1.0, 4.5, 2.5), "GOLD_RV_VERIFIED_BH")
        self.assertEqual(vetter.evaluate_candidate_verdict(False, 0, 1.0, 4.8, 1.6), "SURVIVE")

    def test_build_orbital_m1_adql_hardening_invariants(self):
        q = vetter.build_orbital_m1_adql(min_abs_b=10.0, max_m1=2.0, min_m2_lower=1.9, max_rows=50)
        self.assertIn("LEFT JOIN gaiadr4.bh_two_body_orbit AS bh ON m.source_id = bh.source_id", q)
        self.assertIn("bh.source_id IS NULL", q)
        self.assertIn("o.gof BETWEEN -3.0 AND 3.0", q)
        self.assertIn("o.tuwe <= 1.25", q)
        self.assertIn("g.ipd_frac_multi_peak = 0", q)


class TestRepositoryIntegrity(unittest.TestCase):
    def test_portal_json_counts_and_unique_ids(self):
        cat_path = REPO_ROOT / "docs" / "data" / "ouranos_catalog.json"
        stats_path = REPO_ROOT / "docs" / "data" / "ouranos_stats.json"
        cat = json.loads(cat_path.read_text(encoding="utf-8"))
        stats = json.loads(stats_path.read_text(encoding="utf-8"))
        ids = [str(r["source_id"]) for r in cat]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate source_id in ouranos_catalog.json")
        baseline_active = stats.get("v8_0_baseline_active", stats["active_discoveries"])
        self.assertEqual(len(cat), baseline_active + stats["self_kills"])
        active = [r for r in cat if r["class_bucket"] != "Self-Kill"]
        self.assertEqual(len(active), baseline_active)

    def test_required_docs_and_briefs_exist(self):
        expected = [
            "docs/index.html",
            "docs/researcher_brief_ch_j14_20261216.md",
            "docs/researcher_brief_dr4_closure_20261216.md",
            "data/ouranos_blind_recoveries_roster.json",
            "data/priority/2026-12-16_3232591299792476672.json",
        ]
        for rel in expected:
            self.assertTrue((REPO_ROOT / rel).exists(), f"Missing required artifact: {rel}")

    def test_priority_freeze_json_is_valid(self):
        p = REPO_ROOT / "data" / "priority" / "2026-12-16_3232591299792476672.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(str(obj.get("source_id")), "3232591299792476672")


    def test_followup_queue_csv_has_10_unique_targets(self):
        import csv
        qpath = REPO_ROOT / "docs" / "data" / "ouranos_followup_targets_dr4_closure.csv"
        self.assertTrue(qpath.exists(), "Missing follow-up queue CSV")
        with qpath.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 10)
        ids = [r["source_id"] for r in rows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(sid.isdigit() and 15 <= len(sid) <= 19 for sid in ids))

    def test_staging_closure_audit_passes(self):
        import audit_staging_closure as asc
        res = asc.run_audit(REPO_ROOT)
        self.assertTrue(res["ok"], f"Staging closure errors: {res['errors']}")
        self.assertEqual(res["staging_checked"], 11)
        self.assertEqual(res["b60_blind_recoveries"], 10)
        self.assertEqual(
            res["priority_freeze_sha256"],
            "f4bd50fbee47f620a2ae7fcd5d6ab3a1cf2893d6c44aa71ccbb755846ae0a540",
        )

if __name__ == "__main__":
    unittest.main()
