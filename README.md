# OURANOS v5.3 Portal & Engine v3.0 — All-Sky Gaia DR3 Compact-Remnant Forensics

**Live Interactive Portal:** [https://mjsechrest2.github.io/ouranos-celestial-forensics/](https://mjsechrest2.github.io/ouranos-celestial-forensics/)  
**v5.2 Master 108-Active Sheet:** [Google Sheets Master Registry](https://docs.google.com/spreadsheets/d/1s8UIZTEu4Jg82KFmqdhAdHx-UKA6aaNFycYrBpU6SMQ/edit?usp=drivesdk&ouid=112878400479637602625)  
**v5.0 Milestone PDFs:** [Master Technical Report](docs/reports/OURANOS_v5_0_AllSky_Master_Report.pdf) · [Simplified Findings Summary](docs/reports/OURANOS_v5_0_Simplified_Findings_Summary.pdf)

Research by **Michael Sechrest**.

## Verified Census Totals (Catalog v5.2 · Batches 1–30)
- **108 Active Unpublished Discoveries** (`69` orbit-solved + `39` unsolved DR3; every ID individually vetted at 0 arXiv/web hits across Gaia DR3, HD, HIP, TYC, 2MASS, and TIC aliases)
  - **7 Exotic Double-Compact WDs:** 2 orbit-solved "triple-immune" WDs (`6421088124566374912` at 170.5 pc; `5243792336959921920` at 298.1 pc) + 5 isolated M-dwarf-free DR4 high-RUWE WDs (65–181 pc)
  - **60 Class A MS / Turn-Off / Subgiant Hosts** (including ultra-bright `HD 13410` at 81.7 pc `G = 8.38`, extreme halo subdwarf `4950010114277787776` at `v3D = 376.2 km/s`, and Batch 30 `TYC 8758-02459-1` at `K_dyn = 0.779`)
  - **41 Class B Red Giants** (including 3D-dark mass-gap giants `1644597098522570496` & `6704912963785653120`, BH3-style halo giants, and binocular-bright `HD 27092` at `G = 7.60`)
- **75 / 108 Gaia RVS-Confirmed** (`rv_chisq_pvalue < 1e-7`, verified against live Gaia DR3)
- **44 Blind Published Recoveries** (including Gaia BH2 ranked #1 all-sky by $\Lambda_{\rm dark}$, Gaia NS1, `2909342818326298112`, `3649963989549165440`, `4014708864481651840`, `2828547783337411200`, `KIC 11502218`, and `4441393313920391936`)
- **1 Transparently Preserved Self-Kill** (`6760827970480284288`, score `0.0`, `0.16×` RVS ratio) → **109 Audited Rows**

## OURANOS v5.3 Portal & Decoupled JSON API
- **Observatory Light + Obsidian Hero Portal (`docs/index.html`):** Zero-CDN self-contained UI featuring live `3' × 3'` multi-survey CDS HiPS2FITS cutouts (`DSS2 Optical`, `2MASS Near-IR`, `GALEX UV`, `Pan-STARRS`) with toggleable `5"` isolation reticles, interactive Mollweide All-Sky Galactic Map, Period vs. Companion Mass ($M_2$) Discovery Plane, and Slide-Over Forensics Drawer with live SVG Keplerian Orbit Visualizer & Dual-Channel `RUWE + RVS` diagnostics.
- **Decoupled JSON Endpoints (`engine/build_portal_data.py`):**
  - `docs/data/ouranos_catalog.json` — all 109 audited targets with exact string `source_id`, parsed display aliases, coordinates, orbital/kinematic metrics, and normalized class buckets.
  - `docs/data/ouranos_stats.json` — machine-readable census summary (`portal_version: "v5.3"`, `engine_version: "v3.0"`, `catalog_version: "v5.2"`).

## Engine v3.0 (`engine/ouranos_engine.py`)
- **Automatic ESA ↔ IRSA TAP Failover:** `query_gaia_tap_with_failover()` routes seamlessly between ESA Gaia Archive and NASA/IPAC IRSA TAP with deterministic ADQL dialect translation (`LOG10` ↔ Oracle `LOG(10, x)`).
- **J2016 → J2000 Proper-Motion Propagation:** `propagate_j2016_to_j2000()` propagates high-PM Gaia DR3 coordinates back 16 years before querying 2MASS, TIC, AllWISE, and GALEX.
- **Structured 8-Channel Discovery Registry:** `DISCOVERY_CHANNELS` covering `j1_dr4_wd`, `j2_single_ms`, `j5_halo_kick`, `j7_bh3_giant`, `j8_kdyn_dual_ms`, `j9_kdyn_giant`, `j12_kdyn_subgiant`, and `j13_lambda_dark_3d` (`python3 engine/ouranos_engine.py --list-channels`).
- **Strict `--audit-catalog` CI Gate:** Enforces 18–19 digit string Gaia DR3 IDs, zero duplicates, exact 108 active + 1 self-kill = 109 rows, `<= 74.0` unsolved score cap, preserved self-kill `6760827970480284288` at score `0.0`, and CSV ↔ JSON parity.
