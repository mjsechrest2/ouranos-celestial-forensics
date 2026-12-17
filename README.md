# OURANOS v8.0 — Gaia DR4 Epoch & Hardened Vetter `v6.0` All-Sky Dark-Companion Forensics

**Live Interactive Portal:** [https://mjsechrest2.github.io/ouranos-celestial-forensics/](https://mjsechrest2.github.io/ouranos-celestial-forensics/)  
**v8.0 Master Catalog CSV:** [`data/ouranos_v8_0_master_301_active_catalog.csv`](data/ouranos_v8_0_master_301_active_catalog.csv) · [`docs/ouranos_v8_0_ranked_index.csv`](docs/ouranos_v8_0_ranked_index.csv)  
**Canonical Version & Schema:** [`VERSION.json`](VERSION.json) · [`schemas/ouranos_candidate_v1.schema.json`](schemas/ouranos_candidate_v1.schema.json) · [`docs/data/ouranos_followup_targets_v1.json`](docs/data/ouranos_followup_targets_v1.json)  
**Astronomer Follow-Up Briefs:** [Gaia DR4 Closure Brief (Batches 1–62)](docs/researcher_brief_dr4_closure_20261216.md) · [Ch J14 Exoplanet Brief (`G 82-48`)](docs/researcher_brief_ch_j14_20261216.md) · [v5.0 → v6.0 Migration Report](docs/migration_report_v5_to_v6.md)  
**v5.2 Archive Sheet:** [Google Sheets Master Registry](https://docs.google.com/spreadsheets/d/1s8UIZTEu4Jg82KFmqdhAdHx-UKA6aaNFycYrBpU6SMQ/edit?usp=drivesdk&ouid=112878400479637602625)  
**v5.0 Milestone PDFs:** [Master Technical Report](docs/reports/OURANOS_v5_0_AllSky_Master_Report.pdf) · [Simplified Findings Summary](docs/reports/OURANOS_v5_0_Simplified_Findings_Summary.pdf)

Research by **Michael Sechrest**. Original code and documentation are licensed under [MIT](LICENSE); external survey data (ESA Gaia DR3/DR4, 2MASS, AllWISE, ASAS-SN, VSX) remain subject to their respective providers' terms — see [`CITATION.cff`](CITATION.cff).

> **Scientific Status Disclaimer:** Every system in this repository is an **unconfirmed archival candidate/lead**, not a confirmed compact object or exoplanet. OURANOS ranking scores are heuristic triage indices, not calibrated posterior probabilities (`score_calibrated_probability: false`). Ground-based high-resolution spectroscopy, UV/blue SED checks, and phase-folded light curves are required to rule out hidden luminous companions, active mass-transferring Algols, or inner hierarchical triples.

## Frozen Verified Census Baseline (`v8.0` · Batches 1–51)
- **301 Active Unpublished Discoveries** (`283` orbit-solved — **94.0%** — + `18` unsolved; every Gaia DR4 Batch 31–51 ID cross-checked with **0 collisions** against `gaiadr4.bh_two_body_orbit`, `gaiadr4.vari_eclipsing_binary`, `gaiadr4.nss_multiple_orbits`, and `gaiadr4.nss_multiple_orbits_supp`)
  - **7 Exotic Double-Compact WDs**
  - **108 Class A MS / Turn-Off / Subgiant Hosts**
  - **186 Class B Red Giants & 3D Mass-Gap/BH Systems**
- **219 / 301 Gaia RVS-Confirmed** (verified against live ESA Gaia DR4)
- **197** Gaia DR4 blind discoveries (Batches 31–51, staging-vetted prior to promotion)
- **98 Blind Published Recoveries** (strictly excluded from novel counts; see [`data/ouranos_blind_recoveries_roster.json`](data/ouranos_blind_recoveries_roster.json))
- **6 Transparently Preserved Self-Kills** (score `0.0`) → **307 Audited Rows**

## Gaia DR4 Closure & Staging Sweeps (`Batches 52–63`, Staging-Only)
All post-`v8.0` discovery sweeps are stored strictly under `data/staging/` and `data/priority/` and do **not** alter the frozen `301` active count:
- **10 / 10 Blind Recoveries in `gaiadr4.bh_two_body_orbit` (126 rows):** Independently recovered `Gaia BH1`, `BH4`, `BH7`, `BH12`, `BH18`, `BH19`, `BH20`, `BH21`, plus `5482419311171495808` and `5495274698044307584` (Batch 60).
- **Tier 1A (`SB1_M1` Mass-Gap/BH, Batch 59 & Batch 63):** 5 novel unpublished survivors (`3355861839052660864`, `1830611754174228096`, `4512655690528187392`, `5592279420652449536`, `3315976264481372544`) + `v8.0` #1 `5826524737989544448` (`0` hits in `bh_two_body_orbit`); Batch 63 adds Gaia DR4 `vari_summary` skewness/kurtosis morphology triage for the 3 variable leads.
- **Tier 1B (Halo `ORBITAL_M1` NS/WD, Batches 57–58):** 3 deep-audited metal-poor halo/thick-disk candidates (`4598904715448017792`, `4028823089088954112`, `6118216376702387328`).
- **Priority Freeze (`Ch J14` Exoplanet, Batches 53–56):** `G 82-48` (`3232591299792476672`, M0.5V–M1V at `26.2 pc`, `M2 ≈ 4.90 M_Jup`, `P=1754.7 d`, `e=0.749`, [`data/priority/2026-12-16_3232591299792476672.json`](data/priority/2026-12-16_3232591299792476672.json)).
- **Exhausted Frontier Sweeps (Batches 61–62):** High-latitude `ORBITAL_M1` BH regime exhausted (`0` clean novel BH survivors); final 3 DR4 channels audited (`86` rows in Batch 62: `4` Galactic-plane `CAUTION_INNER_PAIR` leads, `82` kills).

## Hardened Vetter `v6.0` & Schema Governance
The legacy `engine/ouranos_bh_vetter_v5.py` is preserved verbatim for reproducibility. New screening runs use **`engine/ouranos_bh_vetter_v6.py`** (see [`docs/migration_report_v5_to_v6.md`](docs/migration_report_v5_to_v6.md)):
- Explicit RV amplitude provenance (`EPOCH_FIT`, `PROXY_ONLY`, `UNAVAILABLE`) — `rv_err * sqrt(2*N)` is never treated as a verified `K1`.
- Missing extinction `A_G` preserved as `None` (`EXTINCTION_UNAVAILABLE` / `UNCERTAIN` / `CONSTRAINED`).
- Explicit `is None` inclination handling so face-on `inc=0.0°` is never coerced to `60.0°`.
- Enforced DR3 → DR4 astrometric consistency gate (`dplx_sigma`, `dpm_sigma`), parallax `SNR >= 5.0` gating, and uncertainty-widened MS luminosity intervals (`predict_ms_g_interval()`).
- Removed `GOLD_RV_VERIFIED_BH` in favor of `SURVIVE_HIGH_MASS_NEEDS_FOLLOWUP`, and switched HTTP requests to `OURANOS-Celestial-Forensics/6.0`.
- Candidate output conforms to Draft 2020-12 [`schemas/ouranos_candidate_v1.schema.json`](schemas/ouranos_candidate_v1.schema.json), separating `observed`, `derived`, and `hypothesized` fields with explicit nulls and string `source_id`.

## Verification & Reproducibility
Run the full local integrity, schema, and physics test suite (zero network required):
```bash
python3 -m unittest discover -s tests -v
python3 engine/ouranos_bookkeeper.py --check
python3 engine/ouranos_auditor.py
python3 engine/audit_staging_closure.py
python3 engine/validate_candidate_schema.py
```
Print the hardened `v6.0` Gaia DR4 ADQL query:
```bash
python3 engine/ouranos_bh_vetter_v6.py --print-adql --min-abs-b 10.0 --max-m1 2.0 --min-m2-lower 1.9 --min-parallax-snr 5.0
```
