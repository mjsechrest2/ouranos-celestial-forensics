# OURANOS Gaia DR4 Closure — Astronomer Follow-Up Brief (Batches 1–62)

- **Author / Project:** Michael Sechrest — OURANOS Celestial Forensics (`v8.0` frozen active baseline: `301` leads; Batches 52–62 staging-only)
- **Date (UTC):** 2026-12-17
- **Repository / Portal:** `https://github.com/mjsechrest2/ouranos-celestial-forensics` | `https://mjsechrest2.github.io/ouranos-celestial-forensics/`
- **Hardened Vetter Engine:** `engine/ouranos_bh_vetter_v5.py` (commit `cd36e25`)
- **Primary Status Disclaimer:** Every system listed below is an **unconfirmed archival candidate/lead**, not a confirmed compact object. Ground-based high-resolution spectroscopy, UV/blue SED checks, and phase-folded light curves are required to rule out hidden luminous companions, active mass-transferring Algols, or inner tight binaries.

---

## 1. Validation Provenance (Why This List Is Worth Telescope Time)

Before compiling the targets below, OURANOS's high-latitude (`|b| >= 10 deg`) and hardened `v5.0` screening pipeline was validated live against **ESA's official `gaiadr4.bh_two_body_orbit` table (`126` rows)**:

- **10 / 10 blind recoveries inside `gaiadr4.bh_two_body_orbit`:** `Gaia BH1` (`4373465352415301632`), `Gaia BH4` (`6081751760764752640`), `Gaia BH7` (`1107730481491145216`), `Gaia BH12` (`2898663433685425024`), `Gaia BH18` (`4631221011454900864`), `Gaia BH19` (`4649839827835173120`), `Gaia BH20` (`4794771545020267136`), `Gaia BH21` (`4967649197068254080`, WD+BH), plus `5482419311171495808` (`K1_RVS/K1_pred = 0.96`) and `5495274698044307584` (`K1_RVS/K1_pred = 0.95`).
- **Automated false-positive traps caught & hard-coded in `v5.0`:**
  - Direct SQL exclusion (`LEFT JOIN gaiadr4.bh_two_body_orbit ... IS NULL`) prevents re-reporting unindexed ESA BH rows.
  - Corrected Gaia DR4 column trap: `gaia_source.radial_velocity_error` reports `center_of_mass_velocity_error` for `SB1` orbits, whereas it scales as `sigma_RV / sqrt(N)` for `ORBITAL_M1` orbits.
  - Killed spurious `SB1` `6649242903366012032` via astrometry-vs-SB1 impossibility (`a1 = 28.7 mas` vs `RUWE = 2.34`) + `2.80"` physical M-dwarf twin (`6649243109518412032`).
  - Killed `2293405887733040640` (`gof = +20.50`), `2641405849113242496` (hierarchical triple, `DR3->DR4 Δplx = -16.1σ`), and flagged `496963214058078720` (`ipd_frac_multi_peak = 10`).

---

## 2. Tier 1A — Low-Mass-Host `SB1_M1` Mass-Gap / BH Candidates (0 Hits in `bh_two_body_orbit`)

All six targets have **`0` hits** in `gaiadr4.bh_two_body_orbit`, **`0` hits** in `gaiadr4.vari_eclipsing_binary`, **`ipd_frac_multi_peak = 0`**, **`0` bright neighbors within `5"`**, and **`>=85%` good Gaia DR4 RV transits** (`n_edge_observations = 0`).

| Gaia DR4 `source_id` | RA, Dec (ICRS deg) | `b` (deg) | `G` / `d` (pc) | Orbit (`P`, `e`, `sig`) | `K1` / Good RVs | `M1 -> M2_min` (`M_sun`) | `ΔG` (`vari`) | 2MASS / AllWISE Match |
| :--- | :--- | ---: | :--- | :--- | :--- | :--- | :--- | :--- |
| **`3355861839052660864`** | `100.13672, +14.14783` | `+4.04` | `11.55` / `2594` | `274.96 d`, `0.46`, `102.6` | `39.0 km/s` (`25/25`) | `1.60 ->` **`2.79`** | **`0.042` (quiet)** | `06403280+1408522` / `J064032.81+140852.1` |
| **`1830611754174228096`** | `304.20215, +23.85125` | `-6.42` | **`10.52`** / `1016` | `344.93 d`, `0.13`, `93.1` | `29.3 km/s` (`27/28`) | `1.77 ->` **`2.45`** | quiet (`RUWE=2.21`) | `20164850+2351045` / `J201648.51+235104.5` |
| **`4512655690528187392`** | `287.30505, +15.07386` | `+2.98` | `12.02` / `1208` | `184.17 d`, `0.20`, `94.6` | `37.6 km/s` (`36/36`) | `1.65 ->` **`2.43`** | quiet | `19091321+1504259` / `J190913.21+150425.9` |
| **`5592279420652449536`** | `113.51529, -32.29971` | `-6.00` | `12.97` / `4534` | `78.47 d`, `0.03`, `61.2` | `67.4 km/s` (`45/50`) | `1.58 ->` **`4.34`** | `0.484` | `07340367-3217590` / `J073403.66-321758.8` |
| **`3315976264481372544`** | `89.49640, +2.46859` | `-10.71` | `12.42` / `1634` | `21.08 d`, `0.04`, `56.4` | `98.7 km/s` (`35/36`) | **`0.75 -> 3.06`** | `0.085` | `05575913+0228069` / `J055759.13+022806.9` |
| **`5826524737989544448`** *(v8.0)* | `236.88643, -62.21220` | `-6.03` | `13.36` / `3316` | `46.99 d`, `0.03`, `51.2` | `65.3 km/s` (`48/48`) | `1.28 ->` **`2.71`** | `0.674` | `15473275-6212439` / `J154732.74-621243.9` |

**Priority notes:**
- **Detached, optically quiet primaries first:** `3355861839052660864` (`e = 0.46`, `100%` good RVs, `102.6σ`, `M2_min = 2.79 M_sun`, `ΔG = 0.042`), `1830611754174228096` (`G = 10.52`, matching `a1 = 0.89 mas` / `RUWE = 2.21`), and `4512655690528187392` (`100%` good RVs, `M_G0 = 1.61`).
- **High-variability / extreme-`q` systems (check Algol vs BH):** `5592279420652449536` (`M2_min = 4.34`, `v_tan = 111.9 km/s`, `ΔG = 0.484`), `5826524737989544448` (`f(M) = 1.355`, `ΔG = 0.674`, `M_G0 = -0.35`, `A_G = 1.11`), and `3315976264481372544` (`q > 4.0`, `v_tan = 11.4 km/s`, `ΔG = 0.085`).

---

## 3. Tier 1B — Halo / Thick-Disk `ORBITAL_M1` NS/Massive-WD Boundary Leads (Batches 57–58)

All three survive DR3→DR4 proper-motion consistency, `0` neighbors within `5"`, `ipd_frac_multi_peak = 0`, single-MS companion exclusion, and `0` Google literature hits.

| Gaia DR4 `source_id` | RA, Dec (ICRS deg) | `d` (pc) / `v_tan` / `[M/H]` | `M_G` | `M1 -> M2` (`M_sun`, `nss_masses`) | Orbit (`P`, `e`, `sig`) | Pred. `K1` | 2MASS / AllWISE Match |
| :--- | :--- | :--- | ---: | :--- | :--- | ---: | :--- |
| **`4598904715448017792`** | `263.44693, +29.77642` | `1522` / `189 km/s` / `-1.38` | **`5.55`** | `0.703 ->` **`1.442 [1.316–1.591]`** | `1658.2 d`, `0.23`, `51.3` | `7.53 km/s` | `17334728+2946353` / `J173347.27+294635.2` |
| **`6118216376702387328`** | `216.07235, -38.10376` | `1881` / `192 km/s` / `-0.68` | `4.21` | `0.929 ->` **`1.478 [1.323–1.657]`** | `1542.2 d`, `0.63`, `29.9` | `8.60 km/s` | `14241739-3806132` / `J142417.36-380613.5` |
| **`4028823089088954112`** | `181.68826, +33.94992` | `1436` / `181 km/s` / `-0.80` | `3.73` | `0.929 ->` **`1.465 [1.317–1.638]`** | `2337.1 d`, `0.82`, `21.7` | **`15.94 km/s`** | `12064522+3356597` / `J120645.19+335659.7` |

*(Caveat: all three `1.32 M_sun` lower mass bounds still overlap massive white dwarfs; `4598904715448017792` is the cleanest host, ruling out a single `1.44 M_sun` MS star by `>2.7 mag`.)*

---

## 4. Tier 2 — Watchlist (`CAUTION_INNER_PAIR`, Batches 61–62)

These survived single-MS exclusion but require extinction/reddening verification (`A_G` missing or high) or epoch RVs to rule out inner pairs of lower-mass stars:
- `5805568321200905728` (B61: `M1 = 1.05 -> M2_min = 1.57 M_sun`, `P = 1224.0 d`, **`e = 0.71`**, `M_G0 = 4.22`, `A_G = 0.02`, `K1_ratio = 1.75`)
- `5972791395417728256` (B62C: `M1 = 1.63 -> M2_min = 2.24 M_sun`, `P = 1110.1 d`, `e = 0.41`, `gof = -0.1`, `M_G0 = 2.50`, `A_G` missing)
- `4279363684115084032` (B62C: `M1 = 0.92 -> M2_min = 2.19 M_sun`, `P = 1552.9 d`, `e = 0.27`, `gof = +1.9`, `M_G0 = 2.71`, `A_G = 4.34`)
- `5965257301210396416` (B62C: `M1 = 1.96 -> M2_min = 2.19 M_sun`, `P = 1191.1 d`, `e = 0.17`, `gof = +1.9`, `M_G0 = 2.61`, `A_G` missing)
- `5863103836235250560` (B62C: `M1 = 1.76 -> M2_min = 1.93 M_sun`, `P = 1368.8 d`, `e = 0.16`, `gof = +2.1`, `M_G0 = 2.74`, `A_G` missing)

---

## 5. Recommended Ground-Based Follow-Up Protocol

1. **Public Light-Curve Check (Zero Telescope Cost):** Pull TESS, ASAS-SN, or ZTF light curves for `5592279420652449536` (`ΔG = 0.484`), `5826524737989544448` (`ΔG = 0.674`), and `3315976264481372544` (`ΔG = 0.085`). Equal-depth double-peaked sinusoidal modulation at `P/2` without eclipses favors tidal ellipsoidal distortion around a dark compact object; sharp eclipses or O'Connell asymmetry point to an Algol.
2. **One Blue/High-Resolution Spectrum per Tier 1A Target:** Search for SB2 spectral lines, Hα emission (accretion/mass transfer), or blue continuum excess from a hidden B/A companion (e.g., VLT/UVES, Magellan/MIKE, SALT, Keck/HIRES, or NOT/FIES depending on hemisphere).
3. **2–4 Epoch RVs for Tier 1B Halo Targets:** `4028823089088954112` (`G = 14.52`, `K1 = 15.9 km/s`) is the easiest high-latitude halo target for initial RV confirmation.
