# OURANOS v8.0 — Gaia DR4 Epoch & Engine v5.0 All-Sky Dark-Companion Forensics

**Live Interactive Portal:** [https://mjsechrest2.github.io/ouranos-celestial-forensics/](https://mjsechrest2.github.io/ouranos-celestial-forensics/)  
**v8.0 Master Catalog CSV:** [`data/ouranos_v8_0_master_301_active_catalog.csv`](data/ouranos_v8_0_master_301_active_catalog.csv) · [`docs/ouranos_v8_0_ranked_index.csv`](docs/ouranos_v8_0_ranked_index.csv)  
**Astronomer Follow-Up Briefs:** [Gaia DR4 Closure Brief (Batches 1–62)](docs/researcher_brief_dr4_closure_20261216.md) · [Ch J14 Exoplanet Brief (`G 82-48`)](docs/researcher_brief_ch_j14_20261216.md)  
**v5.2 Archive Sheet:** [Google Sheets Master Registry](https://docs.google.com/spreadsheets/d/1s8UIZTEu4Jg82KFmqdhAdHx-UKA6aaNFycYrBpU6SMQ/edit?usp=drivesdk&ouid=112878400479637602625)  
**v5.0 Milestone PDFs:** [Master Technical Report](docs/reports/OURANOS_v5_0_AllSky_Master_Report.pdf) · [Simplified Findings Summary](docs/reports/OURANOS_v5_0_Simplified_Findings_Summary.pdf)

Research by **Michael Sechrest**. Licensed under [MIT](LICENSE) — see [`CITATION.cff`](CITATION.cff) for citation metadata.

> **Scientific Status Disclaimer:** Every system in this repository is an **unconfirmed archival candidate/lead**, not a confirmed compact object or exoplanet. Ground-based high-resolution spectroscopy, UV/blue SED checks, and phase-folded light curves are required to rule out hidden luminous companions, active mass-transferring Algols, or inner hierarchical triples.

## Frozen Verified Census Baseline (`v8.0` · Batches 1–51)
- **301 Active Unpublished Discoveries** (`283` orbit-solved — **94.0%** — + `18` unsolved; every Gaia DR4 Batch 31–51 ID cross-checked with **0 collisions** against `gaiadr4.bh_two_body_orbit`, `gaiadr4.vari_eclipsing_binary`, `gaiadr4.nss_multiple_orbits`, and `gaiadr4.nss_multiple_orbits_supp`)
  - **7 Exotic Double-Compact WDs**
  - **108 Class A MS / Turn-Off / Subgiant Hosts**
  - **186 Class B Red Giants & 3D Mass-Gap/BH Systems**
- **219 / 301 Gaia RVS-Confirmed** (verified against live ESA Gaia DR4)
- **197** Gaia DR4 blind discoveries (Batches 31–51, staging-vetted prior to promotion)
- **98 Blind Published Recoveries** (strictly excluded from novel counts; see [`data/ouranos_blind_recoveries_roster.json`](data/ouranos_blind_recoveries_roster.json))
- **6 Transparently Preserved Self-Kills** (score `0.0`) → **307 Audited Rows**

## Gaia DR4 Closure & Hardened Vetter (`v5.0` · Batches 52–62, Staging-Only)
All post-`v8.0` discovery sweeps are stored strictly under `data/staging/` and `data/priority/` and do **not** alter the frozen `301` active count:
- **10 / 10 Blind Recoveries in `gaiadr4.bh_two_body_orbit` (126 rows):** Independently recovered `Gaia BH1`, `BH4`, `BH7`, `BH12`, `BH18`, `BH19`, `BH20`, `BH21`, plus `5482419311171495808` and `5495274698044307584` (Batch 60).
- **Hardened Vetter Engine (`engine/ouranos_bh_vetter_v5.py`):** Enforces direct SQL `LEFT JOIN gaiadr4.bh_two_body_orbit ... IS NULL`, `-3 <= gof <= +3`, `tuwe <= 1.25`, `ipd_frac_multi_peak = 0`, proper `ORBITAL_M1` `K1_RVS/K1_pred` gating (never misapplied to `SB1_M1`), single-MS + equal-mass inner-pair `M_{G,0}` luminosity exclusion, and 5" bright-neighbor blend checks.
- **Tier 1A (`SB1_M1` Mass-Gap/BH, Batch 59):** 5 novel unpublished survivors (`3355861839052660864`, `1830611754174228096`, `4512655690528187392`, `5592279420652449536`, `3315976264481372544`) + `v8.0` #1 `5826524737989544448` (`0` hits in `bh_two_body_orbit`).
- **Tier 1B (Halo `ORBITAL_M1` NS/WD, Batches 57–58):** 3 deep-audited metal-poor halo/thick-disk candidates (`4598904715448017792`, `4028823089088954112`, `6118216376702387328`).
- **Priority Freeze (`Ch J14` Exoplanet, Batches 53–56):** `G 82-48` (`3232591299792476672`, M0.5V–M1V at `26.2 pc`, `M2 ≈ 4.90 M_Jup`, `P=1754.7 d`, `e=0.749`, [`data/priority/2026-12-16_3232591299792476672.json`](data/priority/2026-12-16_3232591299792476672.json)).
- **Exhausted Frontier Sweeps (Batches 61–62):** High-latitude `ORBITAL_M1` BH regime exhausted (`0` clean novel BH survivors); final 3 DR4 channels audited (`86` rows in Batch 62: `4` Galactic-plane `CAUTION_INNER_PAIR` leads, `82` kills).

## Verification & Reproducibility
Run the full local integrity & physics test suite (zero network required):
```bash
python3 -m unittest discover -s tests -v
python3 engine/ouranos_bookkeeper.py --check
python3 engine/ouranos_auditor.py
```
Run the hardened `v5.0` live ESA Gaia DR4 sweep engine:
```bash
python3 engine/ouranos_bh_vetter_v5.py --min-abs-b 10.0 --max-m1 2.0 --min-m2-lower 1.9 --out /tmp/dr4_sweep.json
```
