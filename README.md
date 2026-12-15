# OURANOS v6.1 Gaia DR4 Epoch & Engine v4.0 — All-Sky Compact-Remnant Forensics

**Live Interactive Portal:** [https://mjsechrest2.github.io/ouranos-celestial-forensics/](https://mjsechrest2.github.io/ouranos-celestial-forensics/)  
**v6.1 Master Catalog CSV:** [`data/ouranos_v6_1_master_117_active_catalog.csv`](data/ouranos_v6_1_master_117_active_catalog.csv) · [`docs/ouranos_v6_1_ranked_index.csv`](docs/ouranos_v6_1_ranked_index.csv)  
**v5.2 Archive Sheet:** [Google Sheets Master Registry](https://docs.google.com/spreadsheets/d/1s8UIZTEu4Jg82KFmqdhAdHx-UKA6aaNFycYrBpU6SMQ/edit?usp=drivesdk&ouid=112878400479637602625)  
**v5.0 Milestone PDFs:** [Master Technical Report](docs/reports/OURANOS_v5_0_AllSky_Master_Report.pdf) · [Simplified Findings Summary](docs/reports/OURANOS_v5_0_Simplified_Findings_Summary.pdf)

Research by **Michael Sechrest**.

## 100% Verified Gaia DR4 Census Totals (Catalog v6.1 · Batches 1–32)
- **117 Active Unpublished Discoveries** (`99` orbit-solved — **84.6%** of active catalog — + `18` unsolved; every Gaia DR4 Batch 31–32 ID individually verified at **0 full-web / arXiv / Zenodo / Figshare / Skydex hits** and **0 collisions** with `gaiadr4.bh_two_body_orbit`, `gaiadr4.vari_eclipsing_binary`, and `gaiadr4.nss_multiple_orbits`)
  - **7 Exotic Double-Compact WDs:** 2 orbit-solved "triple-immune" WDs (`6421088124566374912` at 170.5 pc; `5243792336959921920` at 298.1 pc) + 5 isolated M-dwarf-free high-RUWE WDs (65–181 pc)
  - **63 Class A MS / Turn-Off / Subgiant Hosts** (including 5 zero-hit Batch 31 Gaia DR4 First-Light dark-inversion discoveries led by `4248854126236360448` and `2834109972144324864`, plus ultra-bright `HD 13410` and halo subdwarf `4950010114277787776`)
  - **47 Class B Red Giants & 3D Mass-Gap/BH Systems** (including newly orbit-solved binocular-bright `HD 27092` at `G = 7.60`, $P = 228.71\text{ d}$, $M_{2,\min} \ge 2.34\,M_\odot$; confirmed DR4 dark giants `HD 144506` ($M_2 = 4.65\,M_\odot$) & `5323256133941587584` ($M_2 = 2.70\,M_\odot$, `fluxratio = 0.018`); 4 zero-hit Batch 31 3D `AstroSpectroSB1` mass-gap/BH leads led by `436829754902240256` ($M_2 = 2.57\,M_\odot$, `fr = -0.002`); and 4 zero-hit Batch 32 supplementary `gaiadr4.nss_masses_supp` dark inversions led by `6064346972755160960` and `5259480783040238720`)
- **85 / 117 Gaia RVS-Confirmed** (verified against live ESA Gaia DR4)
- **Gaia DR4 Cross-Audit & Batches 31–32 First-Light Breakdown:**
  - **68 / 69** DR3 orbit-solved targets survived intact in Gaia DR4 (**98.6% orbit survival**)
  - **18** previously unsolved DR3 leads promoted to newly orbit-solved in Gaia DR4 (including `HD 27092`)
  - **13** 100%-verified zero-web-hit Gaia DR4 blind discoveries (**9 Batch 31 main-table** + **4 Batch 32 supplementary-table**)
  - **1** DR4 re-indexed ID resolved via cone search (`6419235791070877312` → DR4 `6419235791073644544`, 0.011" separation, `RUWE = 29.38`)
- **55 Blind Published Recoveries** (44 historical DR3 + 7 Batch 31 & 4 Batch 32 independent re-recoveries of arXiv/Zenodo/Figshare/Skydex systems, strictly excluded from novel counts)
- **5 Transparently Preserved Self-Kills** (score `0.0`) → **122 Audited Rows**:
  1. `6760827970480284288` (v5.1 preserved, `0.16×` RVS ratio)
  2. `1043419462265822208` (DR4 self-kill: flagged in `gaiadr4.vari_eclipsing_binary`)
  3. `998442010691320704` (DR4 self-kill: luminous secondary `fluxratio = 0.442 [0.403–0.485]` in `gaiadr4.nss_masses`)
  4. `2768313821948462208` (DR4 self-kill: `SB1SB1` hierarchical triple in `gaiadr4.nss_multiple_orbits`)
  5. `1885764013319712128` (DR4 self-kill: `SB1SB1` hierarchical triple in `gaiadr4.nss_multiple_orbits`)

## OURANOS v6.1 Portal & Engine v4.0
- **Observatory Light + Obsidian Hero Portal (`docs/index.html`):** Zero-CDN self-contained UI upgraded for the 66-month Gaia DR4 epoch, featuring `DR4 First-Light B31–32 (13)` and `DR4 Newly Solved (18)` filter chips, extended Period vs. Companion Mass ($M_2$) Discovery Plane up to `3800 d`, live `3' × 3'` multi-survey CDS HiPS2FITS cutouts (`DSS2 Optical`, `2MASS Near-IR`, `GALEX UV`, `Pan-STARRS`), interactive Mollweide All-Sky Galactic Map, 6-card Featured Apex Gallery, and Slide-Over Forensics Drawer.
- **Decoupled JSON Endpoints (`engine/build_portal_data.py`):** `docs/data/ouranos_catalog.json` (122 audited rows) & `docs/data/ouranos_stats.json` (`portal_version: "v6.1"`, `engine_version: "v4.0"`, `catalog_version: "v6.1"`, `batches: 32`).
- **Strict `--audit-catalog` CI Gate (`engine/ouranos_engine.py`):** Enforces 15–19 digit string Gaia IDs, zero duplicates, exact 117 active + 5 self-kills = 122 audited rows, 99 orbit-solved / 18 unsolved, `<= 74.0` unsolved score cap, all 5 preserved self-kills at score `0.0`, and CSV ↔ JSON parity.
