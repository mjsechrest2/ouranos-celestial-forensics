# OURANOS v8.2 — BH-Range 200-Target Scaled Vetting Batch Brief (2026-12-31)

**Lead Researcher:** Janus (Pelagos Research)  
**Cohort:** Next `200` highest-priority unvetted BH-range registry targets (`m2_lower = 9.29 .. 3.12 M☉`), bringing `data/vetting_checkpoint_v1.json` from **`38` → `238`** unique targets (`212 / 238` enriched with live `gaiadr3.gaia_source`).  
**Scientific Status:** Every surviving entry remains an **unconfirmed archival candidate**; zero confirmed black holes or compact objects.

## Live Archive Endpoint Status (2026-12-31)
- `gaiadr3.gaia_source` (`DR3_FALLBACK`): **UP** (`175 / 200` in BH-200 cohort; `212 / 238` total checkpoint).
- `gaiadr3.nss_two_body_orbit`: **UP** (`70` live matches across checkpoint).
- `gaiadr4.nss_masses`: **Intermittent HTTP 503** (`25 / 200` fetched in BH-200 cohort before 503 backoff; `38 / 38` already cached for Exotics-38).
- `gaiadr4.gaia_source`: **HTTP 503** (honestly logged, zero fabricated values).
- CDS SIMBAD `sim-script` & VizieR `asu-tsv`: **HTTP 404** (honestly logged, queued for retry).

## Triage Outcome (BH-200 Cohort)
- **`0` new `TIER_1_DARK_PRIORITY` promotions** (strict guard blocks promotion without live DR4 `nss_masses` posterior bounds + DR3→DR4 `dP <= 5%`).
- **`187` `TIER_2_WATCHLIST`** unconfirmed archival candidates.
- **`8` `FLAGGED_LUMINOUS`** (`fG_lower > 0.02` among the 25 returned DR4 `nss_masses` rows — **32% luminous-secondary flag rate**!).
- **`5` `FLAGGED_ORBIT_UNSTABLE`** (`DR3→DR4 dP > 20%`).
- Key risk flags across the 175 live DR3 rows: `108` `MASSIVE_PRIMARY_M1_GE_5`, `44` `HIGH_RUWE_GT_1P4`, `22` `EXTREME_RUWE_GT_2P0`, `6` `MULTI_PEAK_BLEND_RISK` (`ipd_frac_multi_peak >= 5`).

## Standout `TIER_2_WATCHLIST` Follow-Up Leads (Clean PSF, `RUWE < 1.4`, `IPD < 5`)
| Gaia DR4 `source_id` | `M1` (`M☉`) | `M2` (`M☉`, `m2_lo`) | `q` | `fG` | `P` (d) | `G` | `BP-RP` | `RUWE` | `Teff` / `log g` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `5865217647344332928` | 5.83 | 7.52 (7.24) | **1.291** | **0.0024** | 1,916.2 | 12.01 | 2.42 | 1.12 | 6,341 K / 1.30 |
| `2165577215661667840` | 5.94 | 7.45 (7.06) | **1.253** | 0.0477 | 453.5 | **11.10** | 2.40 | 1.12 | 6,027 K / 1.66 |
| `2199766353613691392` | 11.29 | 9.68 (6.89) | 0.858 | 0.0115 | 957.2 | 11.80 | 2.89 | 1.18 | — |
| `5325728935593593344` | 7.95 | 6.55 (6.06) | 0.825 | **0.0032** | 1,701.0 | 12.13 | 3.19 | 1.31 | — |
| `2012946928501469824` | 8.41 | 7.78 (6.84) | 0.926 | 0.0679 | 1,612.2 | **10.41** | 2.72 | 1.06 | — |

## Newly Flagged High-Risk Targets (13)
| Gaia DR4 `source_id` | Tier | `M2` (`M☉`) | `fG` [lo, hi] | DR3→DR4 `dP` | `RUWE` | Flags |
|---|---|---:|---:|---:|---:|---|
| `5524867675550497792` | `FLAGGED_ORBIT_UNSTABLE` | 8.936 | 0.0223 [None,None] | 23.4% | 1.33 | DR3_DR4_ORBIT_UNSTABLE_GT20PCT, MASSIVE_PRIMARY_M1_GE_5 |
| `2027930488871660288` | `FLAGGED_ORBIT_UNSTABLE` | 6.48 | 0.0045 [None,None] | 142.5% | 1.07 | DR3_DR4_ORBIT_UNSTABLE_GT20PCT, MASSIVE_PRIMARY_M1_GE_5 |
| `2197837127336168448` | `FLAGGED_LUMINOUS` | 5.327 | 0.0620 [0.0291,0.0948] | — | 1.34 | LUMINOUS_SECONDARY_GT_2PCT, MASSIVE_PRIMARY_M1_GE_5 |
| `2030541554129131264` | `FLAGGED_LUMINOUS` | 5.388 | 0.0823 [0.0424,0.126] | — | 1.15 | LUMINOUS_SECONDARY_GT_2PCT, MASSIVE_PRIMARY_M1_GE_5 |
| `5258005620720207104` | `FLAGGED_LUMINOUS` | 5.338 | 0.0878 [0.0473,0.1286] | — | 1.17 | LUMINOUS_SECONDARY_GT_2PCT |
| `3443597579848870016` | `FLAGGED_LUMINOUS` | 4.922 | 0.0750 [0.029,0.1238] | — | 1.04 | LUMINOUS_SECONDARY_GT_2PCT, MASSIVE_PRIMARY_M1_GE_5 |
| `5882244826202753792` | `FLAGGED_LUMINOUS` | 4.673 | 0.0671 [0.0283,0.1065] | 1.0% | 1.49 | LUMINOUS_SECONDARY_GT_2PCT, HIGH_RUWE_GT_1P4, MASSIVE_PRIMARY_M1_GE_5 |
| `426654457682466048` | `FLAGGED_LUMINOUS` | 4.536 | 0.0857 [0.0505,0.1226] | 0.1% | 1.67 | LUMINOUS_SECONDARY_GT_2PCT, HIGH_RUWE_GT_1P4 |
| `5862235020263899008` | `FLAGGED_LUMINOUS` | 4.375 | 0.0352 [0.0227,0.0476] | — | 3.74 | LUMINOUS_SECONDARY_GT_2PCT, EXTREME_RUWE_GT_2P0, MASSIVE_PRIMARY_M1_GE_5 |
| `2005315836772282624` | `FLAGGED_LUMINOUS` | 4.376 | 0.0857 [0.0625,0.108] | — | 1.44 | LUMINOUS_SECONDARY_GT_2PCT, HIGH_RUWE_GT_1P4 |
| `5858353950361287424` | `FLAGGED_ORBIT_UNSTABLE` | 4.238 | 0.0312 [None,None] | 143.8% | 1.71 | DR3_DR4_ORBIT_UNSTABLE_GT20PCT, DR3_HIGH_GOF_GT5, HIGH_RUWE_GT_1P4, MASSIVE_PRIMARY_M1_GE_5 |
| `516138731208683008` | `FLAGGED_ORBIT_UNSTABLE` | 3.574 | 0.0768 [None,None] | 35.1% | — | DR3_DR4_ORBIT_UNSTABLE_GT20PCT |
| `1825522625930085376` | `FLAGGED_ORBIT_UNSTABLE` | 3.695 | -0.0282 [None,None] | 89.0% | — | NEG_FLUX_POINT_EST, DR3_DR4_ORBIT_UNSTABLE_GT20PCT, MASSIVE_PRIMARY_M1_GE_5 |

## Machine-Readable Artifacts
- Resumable checkpoint: [`data/vetting_checkpoint_v1.json`](../data/vetting_checkpoint_v1.json)
- Mirrored BH-200 cohort: [`data/vetting_cohort_200_bh_20261231.json`](../data/vetting_cohort_200_bh_20261231.json) · [`docs/data/ouranos_vetting_cohort_latest.json`](data/ouranos_vetting_cohort_latest.json)
- Coverage summary: [`docs/data/ouranos_vetting_summary.json`](data/ouranos_vetting_summary.json)
