# OURANOS v8.2 — Gaia DR4 Epoch & Hardened Vetter `v6.0` All-Sky Dark-Companion Forensics

**Live Interactive Portal:** [https://mjsechrest2.github.io/ouranos-celestial-forensics/](https://mjsechrest2.github.io/ouranos-celestial-forensics/)  
**Research Thesis:** [Read on Portal (`5. Research Thesis` tab)](https://mjsechrest2.github.io/ouranos-celestial-forensics/#thesis)  
**Unified Registry (`v8.2`, 7,507 unique candidates):** [`data/ouranos_v8_2_unified_registry.json`](data/ouranos_v8_2_unified_registry.json) · [`docs/data/ouranos_unified_registry.json`](docs/data/ouranos_unified_registry.json)  
**Core Survey Baseline CSV (`v8.0`, 301 rows):** [`data/ouranos_v8_0_master_301_active_catalog.csv`](data/ouranos_v8_0_master_301_active_catalog.csv) · [`docs/ouranos_v8_0_ranked_index.csv`](docs/ouranos_v8_0_ranked_index.csv)  
**Canonical Version & Schema:** [`VERSION.json`](VERSION.json) · [`schemas/ouranos_candidate_v1.schema.json`](schemas/ouranos_candidate_v1.schema.json) · [`docs/data/ouranos_followup_targets_v1.json`](docs/data/ouranos_followup_targets_v1.json)  
**Astronomer Follow-Up Briefs:** [Gaia DR4 Closure Brief (Batches 1–62)](docs/researcher_brief_dr4_closure_20261216.md) · [Ch J14 Exoplanet Brief (`G 82-48`)](docs/researcher_brief_ch_j14_20261216.md) · [v5.0 → v6.0 Migration Report](docs/migration_report_v5_to_v6.md)  
**Archive Sheet (`v5.2`):** [Google Sheets Master Registry](https://docs.google.com/spreadsheets/d/1s8UIZTEu4Jg82KFmqdhAdHx-UKA6aaNFycYrBpU6SMQ/edit)  
**v5.0 Milestone PDFs:** [Master Technical Report](docs/reports/OURANOS_v5_0_AllSky_Master_Report.pdf) · [Simplified Findings Summary](docs/reports/OURANOS_v5_0_Simplified_Findings_Summary.pdf)

Research by **Pelagos Research**. Original code and documentation are licensed under [MIT](LICENSE); external survey data (ESA Gaia DR3/DR4, 2MASS, AllWISE, ASAS-SN, VSX) remain subject to their respective providers' terms — see [`CITATION.cff`](CITATION.cff).

> **Scientific Status Disclaimer:** Every system in this repository is an **unconfirmed archival candidate**, not a confirmed compact object or exoplanet. OURANOS ranking scores are heuristic triage indices, not calibrated posterior probabilities (`score_calibrated_probability: false`). Ground-based high-resolution spectroscopy, UV/blue SED checks, and phase-folded light curves are required to rule out hidden luminous companions, active mass-transferring Algols, or inner hierarchical triples.

## Unified Registry Summary (`v8.2` · Batches 1–246 · Updated 2026-12-24)
- **7,507 Unique Unconfirmed Archival Candidates** (`301` Core Survey `v8.0` baseline + **`7,206`** new candidates from Batches 52–246; **7,513 total audited** including `6` preserved zero-score controls/self-kills).
  - **1,136 / 7,187** entries with `nss_masses.fluxratio` have negative point estimates (`f_G < 0`, min `−0.2610`), reflecting unconstrained posterior fits consistent with zero secondary flux (not negative luminosity).
  - **Web-vet scope:** `7,067` `ZERO_WEB_HITS`, `87` `WEB_HIT_NON_BINARY`, `353` `PRE_SCHEMA_AUDIT` (`0` pending).
  - **DR3→DR4 consistency gate:** `1,925` `PASS`, `628` `DIFF` (period difference >5%), `4,601` `NO_DR3_ORBIT`, `353` `PRE_SCHEMA`.
- **105 Blind Published Recoveries** (strictly excluded from novel counts; see [`data/ouranos_blind_recoveries_roster.json`](data/ouranos_blind_recoveries_roster.json)), including **7/7 published black holes** recovered at the top of the inverted-$q$ query:
  - `Gaia BH3` (`4318465066420528000` · DR4 `31.11 (+0.62/−0.60) M☉`)
  - `Gaia BH2` (`5870569352746779008` · `8.97 M☉`)
  - `Gaia BH12` (`2898663433685425024` · `9.40 M☉`)
  - `Gaia BH26` (`6905816175086865792` · `8.13 M☉`)
  - `Gaia BH18` (`4631221011454900864` · DR4 `17.23 (+0.71/−0.68) M☉`)
  - `Gaia BH1` (`4373465352415301632` · DR4 `8.69 ± 0.20 M☉`)
  - `Gaia BH16` (`4235627310590648832` · `7.59 M☉`, `e=0.905`)

## Core Survey Baseline (`v8.0` · Batches 1–51)
- **301 Active Candidates** (`283` orbit-solved — **94.0%** — + `18` unsolved; Gaia DR4 Batch 31–51 IDs cross-checked against `gaiadr4.bh_two_body_orbit`, `gaiadr4.vari_eclipsing_binary`, `gaiadr4.nss_multiple_orbits`, and `gaiadr4.nss_multiple_orbits_supp`):
  - **7** Double-Compact WD Candidates
  - **108** Class A MS / Turn-Off / Subgiant Hosts
  - **186** Class B Red Giants & 3D Mass-Gap/BH Candidates
- **219 / 301** with Gaia RVS measurements verified against ESA Gaia DR4
- **6** transparently preserved zero-score controls (`307` baseline audited rows)

## Post-`v8.0` Sweeps & Lane Progress (`Batches 52–143`)
- **Tier 1A (`SB1_M1` Mass-Gap/BH, Batches 59 & 63):** 5 follow-up leads (`3355861839052660864`, `1830611754174388096`, `4512655690528187392`, `5592279420652449536`, `3315976264481372544`) + `v8.0` #1 `5826524737989544448`.
- **Tier 1B (Halo `ORBITAL_M1` NS/WD, Batches 57–58):** 3 metal-poor halo/thick-disk candidates (`4598904715448017792`, `4028823089088954112`, `6118216376702387328`).
- **Priority Target (`Ch J14` Exoplanet, Batches 53–56):** `G 82-48` (`3232591299792476672`, M0.5V–M1V at `26.2 pc`, `M2 ≈ 4.90 M_Jup`, `P=1754.7 d`, `e=0.749`, [`data/priority/2026-12-16_3232591299792476672.json`](data/priority/2026-12-16_3232591299792476672.json)).
- **Completed Lanes:** Inner Galactic Bulge completed in **Batch 97** (`0` remaining).
- **Active Lane:** Outer Galactic Plane (`40° < l < 320°`, `|b| <= 15°`), started in **Batch 98** and expanded in **Batch 143**.

## Known Limitations & Red-Team Disclosures
1. **Unconfirmed archival candidates:** No entry has been spectroscopically confirmed by this project; all scores are heuristic triage indices (`score_calibrated_probability: false`).
2. **Removed contamination (`2026-12-19` audit):** `V2012 Cyg` (`2053893497434322048`), flagged as a literature hit in Batch 71 and accidentally re-ingested in Batch 98, has been removed from `v8.2` (`1,461 → 3,372`).
3. **Baseline overlaps retained for continuity:** `6037767326131854592` appears in both the frozen `v8.0` baseline and the blind-recovery roster (El-Badry 2024); 4 `PRE_SCHEMA_AUDIT` baseline rows (`3082412751767070720`, `5369309453349923456`, `5750619883999186176`, `6687541573416724608`) have external catalog mentions; `4107479230476640768` carries a `WEB_HIT_NON_BINARY` mention.
4. **Negative flux ratios:** `1,136 / 7,187` `nss_masses.fluxratio` values are negative (`min −0.2610`), indicating unconstrained posterior fits consistent with zero secondary light rather than physical negative luminosity.
5. **Web-vet scope:** `353` earlier B1–B68 rows carry `PRE_SCHEMA_AUDIT` and were not re-queried under the B69+ web-vet protocol.

## Hardened Vetter `v6.0` & Schema Governance
The legacy `engine/ouranos_bh_vetter_v5.py` is preserved verbatim for reproducibility. New screening runs use **`engine/ouranos_bh_vetter_v6.py`** (see [`docs/migration_report_v5_to_v6.md`](docs/migration_report_v5_to_v6.md)):
- Explicit RV amplitude provenance (`EPOCH_FIT`, `PROXY_ONLY`, `UNAVAILABLE`) — `rv_err * sqrt(2*N)` is never treated as a verified `K1`.
- Missing extinction `A_G` preserved as `None` (`EXTINCTION_UNAVAILABLE` / `UNCERTAIN` / `CONSTRAINED`).
- Explicit `is None` inclination handling so face-on `inc=0.0°` is never coerced to `60.0°`.
- Enforced DR3 → DR4 astrometric consistency gate (`dplx_sigma`, `dpm_sigma`), parallax `SNR >= 5.0` gating, and uncertainty-widened MS luminosity intervals (`predict_ms_g_interval()`).
- Candidate output conforms to Draft 2020-12 [`schemas/ouranos_candidate_v1.schema.json`](schemas/ouranos_candidate_v1.schema.json), separating `observed`, `derived`, and `hypothesized` fields with explicit nulls and string `source_id`.

## Verification & Reproducibility
Run the full local integrity, schema, and physics test suite (zero network required):
```bash
python3 -m unittest discover -s tests -v
python3 engine/ouranos_auditor.py
python3 engine/validate_candidate_schema.py
```

## Acknowledgments
This work has made use of data from the European Space Agency (ESA) mission *Gaia* ([https://www.cosmos.esa.int/gaia](https://www.cosmos.esa.int/gaia)), processed by the *Gaia* Data Processing and Analysis Consortium (DPAC, [https://www.cosmos.esa.int/web/gaia/dpac/consortium](https://www.cosmos.esa.int/web/gaia/dpac/consortium)). Funding for the DPAC has been provided by national institutions, in particular the institutions participating in the *Gaia* Multilateral Agreement.
