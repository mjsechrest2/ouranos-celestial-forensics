# OURANOS v8.2 — 1,538-Target (20.25%) Mapping Sprint 4 Brief (2026-12-31)

**Lead Researcher:** Janus (Pelagos Research)  
**Checkpoint Coverage:** **`1,538 / 7,596` (`20.25%`)** unique targets (`38` Exotics shortlist + **`1,500` BH-Range / Mass-Gap / NS-BH Boundary cohort**, `m2_lower = 9.29 .. 1.85 M☉`).  
**Scientific Status:** Every surviving entry remains an **unconfirmed archival candidate**; zero confirmed black holes or compact objects.

## Live Archive Enrichment & Endpoint Health
- **Live `gaiadr3.gaia_source` (`DR3_FALLBACK`):** **`1205 / 1,538` (`78.3%`)** (`1,030 / 1,038` across Exotics-38 + BH/MG-1000!).
- **Live `gaiadr4.nss_masses` posteriors:** **`975 / 1,500` (`65.0%`)** in cohort (`800 / 1,000` in BH/MG-1000!) + `38 / 38` Exotics-38 = **`975` total**.
- **Live `gaiadr4.gaia_source` variability audit:** **`82` targets** (`7` priority + `75` cleanest `TIER_2_WATCHLIST` leads):
  - `NON_VARIABLE`: **14**
  - `POSSIBLE`: **8**
  - `VARIABLE`: **60**
- **Live `gaiadr3.nss_two_body_orbit` matches:** **`310`**.
- **CDS SIMBAD `sim-script` & VizieR `asu-tsv`:** HTTP 404 (honestly logged, zero fabricated values).

## Empirical Luminous-Secondary Calibration: **`29.5%` (`288 / 975`)**
Across nearly **`1,000` live ESA `gaiadr4.nss_masses` posterior-vetted systems** (`975` in cohort), **`288` (`29.5%`)** have `fluxratio_lower > 0.02` (`FLAGGED_LUMINOUS`). This nearly 1-in-3 luminous-secondary rate is a core empirical calibration benchmark for the `v8.2` catalog.

## Cohort-1500 Triage Summary
- **`0` premature new `TIER_1_DARK_PRIORITY` promotions** (strict guard requires both live DR4 `fluxratio` CI **and** DR3→DR4 `dP <= 5%`; the `5` Exotics-38 Tier-1 survivors remain top priority).
- **`1175` `TIER_2_WATCHLIST`** · **`280` `FLAGGED_LUMINOUS`** · **`30` `FLAGGED_ORBIT_UNSTABLE`** · **`8` `FLAGGED_LUMINOUS_AND_UNSTABLE`** · **`7` `FLAGGED_NEG_FLUX_CI`**.
- Top risk flags: `339` `HIGH_RUWE_GT_1P4` (`204` `> 2.0`), `288` `LUMINOUS_SECONDARY_GT_2PCT`, `288` `MASSIVE_PRIMARY_M1_GE_5`, `187` `NEG_FLUX_POINT_EST`, `101` `HIGH_Q_DARK_TENSION`, `13` `MULTI_PEAK_BLEND_RISK`.

## Machine-Readable Artifacts
- Resumable checkpoint (`1,538` targets): [`data/vetting_checkpoint_v1.json`](../data/vetting_checkpoint_v1.json)
- Mirrored Cohort-1500: [`data/vetting_cohort_1500_20261231.json`](../data/vetting_cohort_1500_20261231.json) · [`docs/data/ouranos_vetting_cohort_latest.json`](data/ouranos_vetting_cohort_latest.json)
- Coverage summary: [`docs/data/ouranos_vetting_summary.json`](data/ouranos_vetting_summary.json)
