# OURANOS v3.3 — Evolutionary-State, Kinematic & GALEX-UV All-Sky Gaia DR3 Forensics

**Research by Michael Sechrest** · **Live Interactive Portal:** [https://mjsechrest2.github.io/ouranos-celestial-forensics/](https://mjsechrest2.github.io/ouranos-celestial-forensics/)

**OURANOS v3.3** screens all **~169,227** Gaia DR3 `nss_two_body_orbit` astrometric/joint solutions across the entire sky using true orbital parallax (`nss_two_body_orbit.parallax`), zero-free-parameter radial-velocity validation (`rv_chisq_pvalue = 0.0`), absolute infrared CMD host classification (**Class A Non-Giant MS/Turn-Off** vs. **Class B Red-Giant Mass-Gap**), and live **NASA/STScI MAST GALEX UV** vetting.

## v3.3 Referee-Proof Highlights
- **All-Sky Census (~169,227 → 84 → 12 Active Leads):** Frozen cuts isolate exact **84** all-sky stars, blindly recovering **13** published NS/CO benchmarks (El-Badry et al. 2024; `arXiv:2601.08903`).
- **100% Confirmed Spectroscopic Orbital Variability (`rv_chisq_pvalue = 0.0`):** All 5 kinematic matches (`0.63×–1.18×`, top 2 verified Gold leads at **`1.00×`** and **`1.01×`**) exhibit `rv_chisq_pvalue = 0.0` and `rv_renormalised_gof = 9.13–15.90` across 7–22 Gaia RVS transits.
- **Evolutionary-State Split (Class A vs. Class B):**
  - **Class A — Non-Giant Main-Sequence & Turn-Off Hosts (3 Targets):** `4509011462269157888` (`M_Ks = +0.23`, `BM M2 = 2.15 M☉`, `GOF = -1.92`), `5843766042361427840` (`M_Ks = +1.26`, `BM M2 = 1.80 M☉`), and `5839182174066052224` (`M_Ks = +2.78`, `Teff = 5509 K`, `logg = 4.20`, quiet GALEX `NUV - G = 5.68`, retains `e = 0.90 ± 0.08` caveat). Immune to the red-giant + hidden A/B-star impostor trap.
  - **Class B — Kinematically Confirmed Red-Giant Mass-Gap Candidates (5 RVS-Confirmed + 4 Astrometric Giants):** Three FLAME-measured RVS giants reach **`M2_evol = 2.58–2.96 M☉`** (`1980745870743978752` = `2.96 M☉`, `4161042729638132096` = `2.86 M☉`, `4097602897229964544` = `2.58 M☉`), alongside `4260079998213893760` (`1.01×`, `Ks = 8.90`, `GOF = -0.78`). Require 380–450 nm blue/UV spectroscopy to rule out a hidden A/B main-sequence companion.
- **Live STScI MAST GALEX UV Clearance (Positive Control `AR Lac` Verified at `NUV = 13.81`):** `0` UV excess across all 12 active targets (`0/12` Gaia `vari_summary` EB/LPV flags, clean AllWISE `W1 − W2 = −0.14` to `+0.01`).
- **Transparent Self-Kills:** `6760827970480284288` (`0.16×` RVS mismatch), `6001459821083925120` (`arXiv:2608.06453`), `1979624957311892864` (SIMBAD `EB*`), and the v3.0 `60/82` single-star parallax audit.

## Repository Contents
- `docs/index.html` — Interactive OURANOS v3.3 GitHub Pages portal.
- `docs/reports/OURANOS_v3_3_Evolutionary_Kinematic_Report.pdf` — Technical researcher report.
- `docs/reports/OURANOS_v3_3_Simplified_Findings_Summary.pdf` — Plain-English findings summary.
- `data/ouranos_v3_3_evolutionary_kinematic_catalog.csv` — 13 audited targets (with `M_Ks`, FLAME `M1`/`R1`, `M2_evol`, `RV_rgof`, STScI MAST GALEX).
- `data/ouranos_v3_1_allsky_84_nss_catalog.csv` — Full 84-target all-sky NSS census.
