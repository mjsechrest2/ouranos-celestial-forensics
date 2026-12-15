# OURANOS v5.0 — All-Sky Gaia DR3 Compact-Remnant, Double-Compact WD & Mass-Gap Forensics

**Live Interactive Portal:** [https://mjsechrest2.github.io/ouranos-celestial-forensics/](https://mjsechrest2.github.io/ouranos-celestial-forensics/)

Research by **Michael Sechrest**.

## Current Census (v5.0 — Batches 1–25)
- **103 Active Unpublished Discoveries** (every ID individually verified at 0 arXiv/web hits across Gaia DR3, HD, HIP, TYC, 2MASS, and TIC aliases)
  - **7 Exotic Double-Compact WDs:** 2 orbit-solved "triple-immune" WDs (`6421088124566374912` at 170.5 pc; `5243792336959921920` at 298.1 pc) + 5 isolated M-dwarf-free DR4 high-RUWE WDs (65–181 pc)
  - **55 Class A MS / Turn-Off / Subgiant Hosts** (including 33 orbit-solved + Batches 18–20, 22, and 24 high-RVS, halo/kick, and dual-channel Keplerian Mass-Excess leads)
  - **41 Class B Red Giants** (including 29 orbit-solved 3D-dark/mass-gap giants + Batch 21 BH3-style halo giants + Batch 23 dual-channel non-pulsating giants including binocular-bright `HD 27092`)
- **70 / 103 Gaia RVS-Confirmed** (`rv_chisq_pvalue < 1e-7`, verified verbatim against live Gaia DR3)
- **43 Blind Published Recoveries** (including Gaia BH2 ranked #1 all-sky by $\Lambda_{\rm dark}$, Gaia NS1, K+Massive WD `4014708864481651840`, and Dec 2026 Gaia DR4 1.3–1.6 $M_\odot$ dark companion `2828547783337411200`)
- **1 Transparently Preserved Self-Kill** (`6760827970480284288`, score `0.0`)

## Referee-Grade Architecture
- **Single-Source Dynamic Portal:** `docs/index.html` hydrates all KPI cards, charts, and filters from `data/ouranos_v5_0_ranked_index.csv` (104 audited rows = 103 active + 1 self-kill).
- **Evidence-First Heuristic Score (0–100, non-Bayesian):** Orbit-solved 3D-dark and triple-immune WD leads dominate (up to `91.0`); all unsolved DR3 leads are hard-capped at `<= 74.0` (actual max `66.0`).
- **Gated Autonomous Engine v2.1 (`engine/ouranos_engine.py`):** Self-healing ESA/IRSA TAP router with ADQL dialect translation, golden-query self-tests (`--run-tests`), 5" neighbor cone screening, cross-tile/channel deduplication, and strict staging gate (`data/staging/` — never auto-promotes unvetted leads).
