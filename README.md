# OURANOS v4.4 — All-Sky Gaia DR3 Dark-Companion, Double-Compact WD & Mass-Gap Forensics

**Research by Michael Sechrest** · **Live Interactive Portal:** [https://mjsechrest2.github.io/ouranos-celestial-forensics/](https://mjsechrest2.github.io/ouranos-celestial-forensics/)

**OURANOS v4.4** is an all-sky forensic census of dormant neutron-star, black-hole, ultra-massive white dwarf, and double-compact-object binaries across Gaia DR3 `nss_two_body_orbit` (~169,227 orbital solutions), combining true orbital parallaxes, zero-free-parameter Gaia RVS kinematic validation, 3D Photocenter Darkness Ratios ($\Lambda_{\text{dark}}$), reddening-free NIR $Q_{JHK}$ screening, Eggleton periastron Roche-lobe physics, and live **NASA/STScI MAST GALEX UV** vetting.

## v4.0 Census Totals (Batches 1–17)
- **81 Active Unpublished Discoveries** (every ID individually literature-audited with `0` arXiv/web hits):
  - **5 Exotic Triple-Immune Double-Compact White Dwarf Candidates (2 Orbit-Solved + 3 Nearby DR4-Priority High-RUWE WDs):**
    - `6421088124566374912` (`GALEX J185807.8-701322`, `170.5 pc`, `WD* + >=1.20 M☉` dark UMWD/NS, `P=969.3 d`, `e=0.032`, `f_M=0.506 M☉`)
    - `5243792336959921920` (hot blue `WD*` at `298.1 pc`, `BP-RP=-0.34`, `M_G=9.25`, `P=699.0 d`, `e=0.030`, `f_M=0.284 M☉`, `M2 >= 0.84 M☉`)
    - **Batch 17 Nearby DR4-Priority Isolated High-RUWE WDs (`non_single_star=0`, `0 AllWISE`, `0` neighbors `<5"`, unsolved DR3 orbits):** `6646462410253708800` (`98.9 pc`, `RUWE=2.83`), `6753112289370768128` (`64.7 pc`, `RUWE=2.61`), `1124895232389190784` (`102.1 pc`, `RUWE=2.56`)
  - **33 Class A Non-Giant Main-Sequence & Turn-Off Hosts** (including 9 3D-dark $\Lambda_{\text{dark}}$ MS/Turn-Off binaries from Batch 15, 12 `binary_masses IS NULL` turn-off/subgiant discoveries from Batch 13, 7 hyper-eccentric kicked systems from Batch 12, and 4 clean long-period `OrbitalAlternative` MS/M-dwarf candidates from Batch 16).
  - **29 Class B Red-Giant / Subgiant Mass-Gap Candidates** (including 9 3D-dark $\Lambda_{\text{dark}}$ giants led by binocular-bright `HD 112803` = `3692114626793521152` at `M2=3.13 M☉`, plus 1 `OrbitalAlternative` subgiant/giant from Batch 16).
- **37/67 Gaia RVS-Confirmed** (`rv_chisq_pvalue < 10^-7`, majority at `0.0`).
- **41 Blind Published Recoveries** (including Batch 17's Dec 2026 accelerating WD binary `5793586530680665088`) (including Gaia BH2 ranked #1 all-sky by $\Lambda_{\text{dark}}$, Gaia NS1, J0742-4749, the 82.8 pc WD+NS twin `2909342818326298112`, and the sole all-sky `sdB+NS` binary `3649963989549165440` / BPS BS 16981-0016 in Batch 16).
- **1 Transparently Preserved Self-Kill:** `6760827970480284288` (`0.16x` RVS mismatch).

## Scientific Caveats Preserved
- **Gaia `OrbitalAlternative` Pathway (5 Batch 16 targets):** Solutions solved via Gaia's alternative orbital validation pathway (`1354967761326977152`, `1334956997595864960`, `5329908767714982400`, `2044743322999192576`, `1121443762310292096`) carry higher astrometric false-positive risk than standard `Orbital`/`AstroSpectroSB1` solutions and require Gaia DR4 epoch astrometry and ground-based RV confirmation.
- **Mild UV Flag (`1121443762310292096`):** Live GALEX `NUV = 18.40` (`NUV - G = 2.86`), `FUV = 23.07` may reflect a warm low-metallicity F-star or a hot white dwarf companion.
- **Dark-Triple & Hidden-Companion Traps:** Non-WD hosts remain subject to hierarchical inner binaries ($M_{2a}+M_{2b}$) and (for Class B giants) hidden B/A-star companions until confirmed by blue/UV spectroscopy.

## Repository Contents
- `docs/index.html` — Interactive OURANOS v3.9 GitHub Pages portal.
- `data/ouranos_v4_4_master_81_active_catalog.csv` — Master v4.0 catalog (67 active unpublished discoveries + 1 preserved self-kill).
- `data/ouranos_v3_9_master_64_active_catalog.csv` — Master v3.9 catalog (archived).
- `data/ouranos_v3_8_master_58_active_catalog.csv` through `data/ouranos_v3_1_allsky_84_nss_catalog.csv` — Full versioned archive.
- `docs/reports/OURANOS_v4_0_AllSky_Master_Report.pdf` — Referee-grade OURANOS v4.4 Technical Dossier (67 Active Discoveries, 40 Blind Recoveries).
- `docs/reports/OURANOS_v4_0_Simplified_Findings_Summary.pdf` — Plain-English OURANOS v4.4 Findings Summary.

### Batch 18 (v4.1 — NASA IRSA Channel J1-Ext & Channel J2-Fast Single-MS High-RVS)
- **+2 Exotic DR4-Priority Isolated M-Dwarf-Free White Dwarfs (125–200 pc):** `5095517180995429760` (`139.9 pc`, `RUWE=3.05`, wobble `0.196 AU`) and hot blue WD `2652513768411804544` (`181.0 pc`, `BP-RP=-0.06`, `RUWE=2.54`, wobble `0.268 AU`).
- **+3 Class A Single-Star-MS Ultra-High-RVS Short-Period Compact-Companion Candidates (`RVamp = 308–352 km/s`, `ΔM_G = -0.12 to +0.01`, 0 neighbors `<5"`):** `1634493097763159680` (FUV-dark K5V twin of `4014708864481651840`), `3567243705406999296` (7-mag FUV excess `FUV=16.56`), and `105966536934532224` (`vbroad=96.4 km/s` caveat).
- **+1 Blind Published Recovery (#41):** `4014708864481651840` (MNRAS 2024 / arXiv:2307.11146 spotted K+Massive WD, `P ~ 0.45 d`).

### Batch 19 (v4.2 — NASA IRSA Channel J2-Deep Ultra-Clean RUWE < 1.05 FUV-Dark Single-MS High-RVS SB1s)
- **+4 Class A Single-Star-MS FUV-Dark High-RVS Compact-Companion Candidates (`RVamp = 139–184 km/s`, `RUWE = 0.95–1.04`, `ΔM_G = -0.14 to +0.26`, `σ_G = 0.021–0.031 mag`, `21–41` transits, `0` neighbors `<5"`):** `1121964174907557248` (`235.9 pc`, solar twin, `184.0 km/s`), `5083574869809828352` (`115.2 pc`, `G=10.65`, `41` transits, `150.6 km/s`), `6688998288885395968` (`172.0 pc`, `147.7 km/s`), and `6371268909112212864` (`146.7 pc`, `139.1 km/s`).
- **Transparent Rejection:** Ruthlessly purged `3719202126535830912` (`TYC 0306-00079-1`) after alias audit identified it as a `0.39"` Tycho Double Star visual binary.

### Batch 20 (v4.3 — NASA IRSA Channel J5-Kick Extreme 3D Velocity Halo / Natal-Kick High-RVS Dwarfs)
- **+2 Class A Halo / Natal-Kick High-RVS Compact-Companion Candidates (`v_3D = 261–362 km/s`, `RUWE = 0.87–1.06`, `0` neighbors `<5"`, FUV-dark, `0` binary papers):** `831609885893131520` (`131.1 pc`, **`v_3D = 361.9 km/s`**, `σ_G = 0.0059 mag` flat, `RV_amp = 65.8 km/s` across `24` transits) and `4787876988639117056` (`HIP 20967`, `G = 10.93`, `134.6 pc`, **`v_3D = 260.9 km/s`**, `RV_amp = 73.8 km/s` across `20` transits).

### Batch 21 (v4.4 — NASA IRSA Channel J7 Gaia BH3-Style High-Velocity Halo Red Giants)
- **+3 Class B Gaia BH3-Style Non-Pulsating (`σ_G <= 0.005 mag`), FUV-Dark Halo Red Giants (`v_3D = 204–319 km/s`, `0` papers):** `803150397496629504` (`TYC 2993-01067-1`, `610.8 pc`, `v_3D = 318.6 km/s`, **both** `RUWE=3.96`/`0.379 AU` wobble AND RVS-confirmed `24` transits `rv_p=0.0`), `2289558318591369728` (`1083.8 pc`, `v_3D = 251.5 km/s`, `RV_amp = 67.9 km/s` across `19` transits), and `6116768904005921024` (`747.1 pc`, `v_3D = 203.6 km/s`, `RUWE=7.22`, `0.479 AU` wobble, `0` GALEX, DR4 priority).

### OURANOS Engine v2.1 & Referee-Grade Hardening
- **Single-Source-of-Truth Portal:** All KPI cards, filter pills, protocol counts, and chart headers in `docs/index.html` hydrate dynamically from `PRIORITY_DATA` (`data/ouranos_v4_4_ranked_index.csv`).
- **Evidence-First Heuristic Score (0–100, non-Bayesian):** Orbit-solved mass-function & 3D-darkness/kinematic verification strictly dominates; all unsolved DR3 orbits are hard-capped `<= 74.0`.
- **Gated Multi-Channel Autonomous Pipeline (`engine/ouranos_engine.py` + `.github/workflows/ouranos_autonomous_sweep.yml`):** Includes live golden-query & invariant tests (`--run-tests`), 4 channels (`j1_dr4_wd` with AllWISE purge, `j2_single_ms`, `j5_halo_kick`, `j7_bh3_giant`), 5-arcsec Gaia DR3 neighbor cone check, cross-tile/cross-channel deduplication, per-row provenance, and a strict staging gate (`data/staging/`).
