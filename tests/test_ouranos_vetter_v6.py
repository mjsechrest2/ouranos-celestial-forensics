import json
import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "engine"))

import ouranos_bh_vetter_v6 as v6


class TestOuranosVetterV6P0Fixes(unittest.TestCase):
    # P0-1: No rv_err * sqrt(2*N) treated as verified K1
    def test_p0_1_rv_amplitude_provenance(self):
        val, src, _ = v6.estimate_rv_amplitude(
            combination_method="ORBITAL_M1",
            epoch_fit_k1_kms=None,
            rv_err_kms=2.0,
            rv_nb_transits=18,
        )
        self.assertAlmostEqual(val, 12.0, places=5)
        self.assertEqual(src, v6.RvAmplitudeSource.PROXY_ONLY)

        val_sb1, src_sb1, _ = v6.estimate_rv_amplitude(
            combination_method="SB1_M1",
            epoch_fit_k1_kms=None,
            rv_err_kms=2.0,
            rv_nb_transits=18,
        )
        self.assertIsNone(val_sb1)
        self.assertEqual(src_sb1, v6.RvAmplitudeSource.UNAVAILABLE)

        val_ep, src_ep, _ = v6.estimate_rv_amplitude(
            combination_method="ORBITAL_M1",
            epoch_fit_k1_kms=42.5,
            rv_err_kms=2.0,
            rv_nb_transits=18,
        )
        self.assertAlmostEqual(val_ep, 42.5, places=5)
        self.assertEqual(src_ep, v6.RvAmplitudeSource.EPOCH_FIT)

        # PROXY_ONLY mismatch MUST NOT trigger KILL_RV_MISMATCH
        res = v6.evaluate_candidate_verdict_v6(
            in_eb=False,
            bright_nb_count=0,
            parallax_snr=20.0,
            astrometric_consistency=v6.AstrometricConsistencyStatus.CONSISTENT,
            m2_lower_msun=2.5,
            m_g0=5.2,
            extinction_status=v6.ExtinctionStatus.CONSTRAINED,
            k1_pred_kms=50.0,
            k1_measured_kms=5.0,
            rv_source=v6.RvAmplitudeSource.PROXY_ONLY,
        )
        self.assertEqual(res.verdict, "SURVIVE_HIGH_MASS_NEEDS_FOLLOWUP")

        # EPOCH_FIT mismatch MUST trigger KILL_RV_MISMATCH
        res_kill = v6.evaluate_candidate_verdict_v6(
            in_eb=False,
            bright_nb_count=0,
            parallax_snr=20.0,
            astrometric_consistency=v6.AstrometricConsistencyStatus.CONSISTENT,
            m2_lower_msun=2.5,
            m_g0=5.2,
            extinction_status=v6.ExtinctionStatus.CONSTRAINED,
            k1_pred_kms=50.0,
            k1_measured_kms=5.0,
            rv_source=v6.RvAmplitudeSource.EPOCH_FIT,
        )
        self.assertTrue(res_kill.verdict.startswith("KILL_RV_MISMATCH"))

    # P0-2: Preserve missing A_G as None -> explicit status
    def test_p0_2_missing_extinction_preserved(self):
        m_g0, status = v6.compute_m_g0(12.0, 100.0, None)
        self.assertIsNone(m_g0)
        self.assertEqual(status, v6.ExtinctionStatus.EXTINCTION_UNAVAILABLE)

        res = v6.evaluate_candidate_verdict_v6(
            in_eb=False,
            bright_nb_count=0,
            parallax_snr=25.0,
            astrometric_consistency=v6.AstrometricConsistencyStatus.CONSISTENT,
            m2_lower_msun=2.5,
            m_g0=m_g0,
            extinction_status=status,
        )
        self.assertEqual(res.verdict, "DEFER_EXTINCTION_UNAVAILABLE")

        _, unc_status = v6.evaluate_extinction_status(1.2, ag_err=0.8)
        self.assertEqual(unc_status, v6.ExtinctionStatus.UNCERTAIN)
        res_unc = v6.evaluate_candidate_verdict_v6(
            in_eb=False,
            bright_nb_count=0,
            parallax_snr=25.0,
            astrometric_consistency=v6.AstrometricConsistencyStatus.CONSISTENT,
            m2_lower_msun=2.5,
            m_g0=5.5,
            extinction_status=unc_status,
        )
        self.assertEqual(res_unc.verdict, "CAUTION_EXTINCTION_UNCERTAIN")

        m_g0_ok, ok_status = v6.compute_m_g0(10.0, 100.0, 1.2)
        self.assertAlmostEqual(m_g0_ok, 3.8, places=5)
        self.assertEqual(ok_status, v6.ExtinctionStatus.CONSTRAINED)

    # P0-3: Explicit is None check preserving inc=0.0 deg
    def test_p0_3_face_on_inclination_preserved(self):
        k1_face_on = v6.compute_astrometric_k1_pred(1.0, 5.0, 200.0, 0.2, 0.0)
        self.assertEqual(k1_face_on, 0.0)
        k1_default = v6.compute_astrometric_k1_pred(1.0, 5.0, 200.0, 0.2, None)
        self.assertGreater(k1_default, 0.0)

    # P0-4: Enforced DR3->DR4 astrometric consistency gate
    def test_p0_4_dr3_dr4_consistency_gate(self):
        dr3_bad = {
            "parallax": 2.0,
            "parallax_error": 0.05,
            "pmra": 10.0,
            "pmdec": -5.0,
            "pmra_error": 0.1,
            "pmdec_error": 0.1,
        }
        dplx_sig, dpm, dpm_sig, status = v6.compute_dr3_dr4_consistency(
            plx_dr4=3.0,
            plx_err_dr4=0.05,
            pmra_dr4=10.1,
            pmdec_dr4=-5.0,
            dr3_row=dr3_bad,
        )
        self.assertGreater(abs(dplx_sig), 5.0)
        self.assertEqual(status, v6.AstrometricConsistencyStatus.INCONSISTENT)

        res = v6.evaluate_candidate_verdict_v6(
            in_eb=False,
            bright_nb_count=0,
            parallax_snr=20.0,
            astrometric_consistency=status,
            m2_lower_msun=2.5,
            m_g0=5.5,
            extinction_status=v6.ExtinctionStatus.CONSTRAINED,
        )
        self.assertEqual(res.verdict, "KILL_ASTROMETRIC_INCONSISTENCY")

        _, _, _, st_na = v6.compute_dr3_dr4_consistency(3.0, 0.05, 10.0, -5.0, None)
        self.assertEqual(st_na, v6.AstrometricConsistencyStatus.UNAVAILABLE)

    # P0-5: Uncertainty-widened luminosity interval
    def test_p0_5_predict_ms_g_interval(self):
        lo, hi = v6.predict_ms_g_interval(2.0, mass_err_msun=0.3, intrinsic_scatter_mag=0.35)
        self.assertLess(lo, hi)
        lo_pair, hi_pair = v6.predict_ms_g_interval(
            2.0, mass_err_msun=0.3, intrinsic_scatter_mag=0.35, equal_mass_pair=True
        )
        self.assertLess(lo_pair, hi_pair)
        self.assertGreater(hi_pair, hi)  # Equal-mass pair is fainter than single star of same total mass

    # P0-6: Parallax SNR >= 5 gating
    def test_p0_6_parallax_snr_gate(self):
        d_low, snr_low, st_low = v6.compute_distance_pc_gated(1.0, 0.25, min_snr=5.0)
        self.assertIsNone(d_low)
        self.assertAlmostEqual(snr_low, 4.0, places=5)
        self.assertEqual(st_low, "LOW_PARALLAX_SNR")

        d_ok, snr_ok, st_ok = v6.compute_distance_pc_gated(2.0, 0.1, min_snr=5.0)
        self.assertAlmostEqual(d_ok, 500.0, places=5)
        self.assertAlmostEqual(snr_ok, 20.0, places=5)
        self.assertEqual(st_ok, "OK")

        res = v6.evaluate_candidate_verdict_v6(
            in_eb=False,
            bright_nb_count=0,
            parallax_snr=3.2,
            astrometric_consistency=v6.AstrometricConsistencyStatus.CONSISTENT,
            m2_lower_msun=2.5,
            m_g0=5.5,
            extinction_status=v6.ExtinctionStatus.CONSTRAINED,
        )
        self.assertEqual(res.verdict, "DEFER_LOW_PARALLAX_SNR")

        adql = v6.build_orbital_m1_adql(min_parallax_snr=5.0)
        self.assertIn("(g.parallax / g.parallax_error) >= 5.0", adql)

    # P0-7: Removal of GOLD_RV_VERIFIED_BH verdict
    def test_p0_7_no_gold_rv_verified_bh_verdict(self):
        res = v6.evaluate_candidate_verdict_v6(
            in_eb=False,
            bright_nb_count=0,
            parallax_snr=30.0,
            astrometric_consistency=v6.AstrometricConsistencyStatus.CONSISTENT,
            m2_lower_msun=3.0,
            m_g0=5.5,
            extinction_status=v6.ExtinctionStatus.CONSTRAINED,
            k1_pred_kms=40.0,
            k1_measured_kms=39.0,
            rv_source=v6.RvAmplitudeSource.EPOCH_FIT,
        )
        self.assertNotEqual(res.verdict, "GOLD_RV_VERIFIED_BH")
        self.assertEqual(res.verdict, "SURVIVE_HIGH_MASS_NEEDS_FOLLOWUP")

    # P0-8: Truthful User-Agent
    def test_p0_8_truthful_user_agent(self):
        self.assertTrue(v6.UA.startswith("OURANOS-Celestial-Forensics/6.0"))
        self.assertNotIn("Google-Agent", v6.UA)


class TestPhase2MetadataArtifacts(unittest.TestCase):
    def test_version_json_canonical_fields(self):
        vp = REPO_ROOT / "VERSION.json"
        self.assertTrue(vp.exists(), "Missing VERSION.json")
        data = json.loads(vp.read_text(encoding="utf-8"))
        self.assertEqual(data["catalog_version"], "v8.0")
        self.assertEqual(data["hardened_vetter_version"], "v6.0")
        self.assertEqual(data["schema_version"], "ouranos_candidate_v1")
        self.assertIs(data["score_calibrated_probability"], False)

    def test_candidate_schema_draft_2020_12(self):
        sp = REPO_ROOT / "schemas" / "ouranos_candidate_v1.schema.json"
        self.assertTrue(sp.exists(), "Missing schemas/ouranos_candidate_v1.schema.json")
        schema = json.loads(sp.read_text(encoding="utf-8"))
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        for key in ("observed", "derived", "hypothesized"):
            self.assertIn(key, schema["properties"])
        sid_prop = schema["properties"]["observed"]["properties"]["source_id"]
        self.assertEqual(sid_prop["type"], "string")


if __name__ == "__main__":
    unittest.main()
