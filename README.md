# OURANOS v6.0 Gaia DR4 Epoch & Engine v4.0 — All-Sky Compact-Remnant Forensics

**Live Interactive Portal:** [https://mjsechrest2.github.io/ouranos-celestial-forensics/](https://mjsechrest2.github.io/ouranos-celestial-forensics/)  
**v6.0 Master Catalog CSV:** [`data/ouranos_v6_0_master_122_active_catalog.csv`](data/ouranos_v6_0_master_122_active_catalog.csv) · [`docs/ouranos_v6_0_ranked_index.csv`](docs/ouranos_v6_0_ranked_index.csv)  
**v5.2 Master Sheet (Archive):** [Google Sheets Master Registry](https://docs.google.com/spreadsheets/d/1s8UIZTEu4Jg82KFmqdhAdHx-UKA6aaNFycYrBpU6SMQ/edit?usp=drivesdk&ouid=112878400479637602625)  
**v5.0 Milestone PDFs:** [Master Technical Report](docs/reports/OURANOS_v5_0_AllSky_Master_Report.pdf) · [Simplified Findings Summary](docs/reports/OURANOS_v5_0_Simplified_Findings_Summary.pdf)

Research by **Michael Sechrest**.

## Verified Gaia DR4 Census Totals (Catalog v6.0 · Batches 1–31)
- **122 Active Unpublished Discoveries** (`103` orbit-solved — **84.4%** of active catalog — + `19` unsolved; every ID individually vetted at 0 arXiv hits and **0 collisions** with official `gaiadr4.bh_two_body_orbit`)
  - **7 Exotic Double-Compact WDs:** 2 orbit-solved "triple-immune" WDs (`6421088124566374912` at 170.5 pc; `5243792336959921920` at 298.1 pc) + 5 isolated M-dwarf-free high-RUWE WDs (65–181 pc)
  - **68 Class A MS / Turn-Off / Subgiant Hosts** (including Batch 31 Gaia DR4 First-Light 3D `AstroSpectroSB1` dark-inversion discoveries `4248854126236360448`, `2834109972144324864`, `5446310318525312768`, and `7785921009746688`, plus ultra-bright `HD 13410` and halo subdwarf `4950010114277787776`)
  - **47 Class B Red Giants & 3D Mass-Gap/BH Systems** (including newly orbit-solved binocular-bright `HD 27092` at `G = 7.60`, $P = 228.71\text{ d}$, $M_{2,\min} \ge 2.34\,M_\odot$; confirmed DR4 dark giants `HD 144506` ($M_2 = 4.65\,M_\odot$) & `5323256133941587584` ($M_2 = 2.70\,M_\odot$, `fluxratio = 0.018`); and 7 Batch 31 Gaia DR4 3D `AstroSpectroSB1` mass-gap/BH leads up to $M_2 = 2.86\,M_\odot$)
- **88 / 122 Gaia RVS-Confirmed** (verified against live ESA Gaia DR4)
- **Gaia DR4 Cross-Audit & Batch 31 First-Light Breakdown:**
  - **68 / 69** DR3 orbit-solved targets survived intact in Gaia DR4 (**98.6% orbit survival**)
  - **19** previously unsolved DR3 leads promoted to newly orbit-solved in Gaia DR4 (including `HD 27092`)
  - **16** brand-new Batch 31 Gaia DR4 First-Light blind discoveries (**9 Class A Main-Sequence** + **7 Class B 3D `AstroSpectroSB1` Mass-Gap/BH**)
  - **1** DR4 re-indexed ID resolved via cone search (`6419235791070877312` → DR4 `6419235791073644544`, 0.011" separation, `RUWE = 29.38`)
- **44 Blind Published Recoveries** (plus 2 additional Batch 31 independent re-recoveries of known benchmarks `6328149636482597888` and `2828547783337411200`, excluded from novel counts)
- **3 Transparently Preserved Self-Kills** (score `0.0`) → **125 Audited Rows**:
  1. `6760827970480284288` (v5.1 preserved, `0.16×` RVS ratio)
  2. `1043419462265822208` (DR4 self-kill: flagged in `gaiadr4.vari_eclipsing_binary`)
  3. `998442010691320704` (DR4 self-kill: luminous secondary `fluxratio = 0.442 [0.403–0.485]` in `gaiadr4.nss_masses`)

## OURANOS v6.0 Portal & Decoupled JSON API
- **Observatory Light + Obsidian Hero Portal (`docs/index.html`):** Zero-CDN self-contained UI upgraded for the 66-month Gaia DR4 epoch, featuring `DR4 Batch 31 (16)` and `DR4 Newly Solved (19)` filter chips, extended Period vs. Companion Mass ($M_2$) Discovery Plane up to `3800 d`, live `3' × 3'` multi-survey CDS HiPS2FITS cutouts (`DSS2 Optical`, `2MASS Near-IR`, `GALEX UV`, `Pan-STARRS`) with toggleable `5"` isolation reticles, interactive Mollweide All-Sky Galactic Map, 6-card Featured Apex Gallery, and Slide-Over Forensics Drawer with live SVG Keplerian Orbit Visualizer & Dual-Channel `RUWE + RVS` diagnostics.
- **Decoupled JSON Endpoints (`engine/build_portal_data.py`):**
  - `docs/data/ouranos_catalog.json` — all 125 audited targets with exact string `source_id`, Gaia DR4 status/flux-ratio/mass telemetry, parsed display aliases, coordinates, orbital/kinematic metrics, and normalized class buckets.
  - `docs/data/ouranos_stats.json` — machine-readable census summary (`portal_version: "v6.0"`, `engine_version: "v4.0"`, `catalog_version: "v6.0"`, `gaia_epoch: "Gaia DR4 (66-Month)"`, `batches: 31`).

## Engine v4.0 (`engine/ouranos_engine.py`)
- **Live ESA Gaia DR4 TAP Integration & Automatic ESA ↔ IRSA Failover:** `query_gaia_tap_with_failover()` queries live `gaiadr4.nss_two_body_orbit`, `gaiadr4.nss_masses`, `gaiadr4.bh_two_body_orbit`, `gaiadr4.vari_eclipsing_binary`, and `gaiadr4.spurious_signal` with deterministic ADQL dialect translation.
- **J2016 → J2000 Proper-Motion Propagation:** `propagate_j2016_to_j2000()` propagates high-PM Gaia coordinates back to J2000 before querying 2MASS, TIC, AllWISE, and GALEX.
- **Structured 8-Channel Discovery Registry:** `DISCOVERY_CHANNELS` covering `j1_dr4_wd`, `j2_single_ms`, `j5_halo_kick`, `j7_bh3_giant`, `j8_kdyn_dual_ms`, `j9_kdyn_giant`, `j12_kdyn_subgiant`, and `j13_lambda_dark_3d` (`python3 engine/ouranos_engine.py --list-channels`).
- **Strict `--audit-catalog` CI Gate:** Enforces 18–19 digit string Gaia IDs, zero duplicates, exact 122 active + 3 self-kills = 125 audited rows, `103` orbit-solved / `19` unsolved, `<= 74.0` unsolved score cap, all 3 preserved self-kills at score `0.0`, and CSV ↔ JSON parity.
