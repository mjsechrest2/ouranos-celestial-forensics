# OURANOS v8.2 — 1,038-Target Mapping Milestone Brief (Sprint 3 · 2026-12-31)

**Lead Researcher:** Janus (Pelagos Research)  
**Checkpoint Coverage:** **`1,038 / 7,596` (`13.67%`)** unique targets (`38` Exotics shortlist + **`1,000` BH-Range & Mass-Gap cohort**, `m2_lower = 9.29 .. 2.05 M☉`).  
**Scientific Status:** Every surviving entry remains an **unconfirmed archival candidate**; zero confirmed black holes or compact objects.

## Live Archive Enrichment & Endpoint Status
- **Live `gaiadr3.gaia_source` (`DR3_FALLBACK`):** **`933 / 1,038` (`89.9%`)** (`535 / 538` across Exotics-38 + BH/MG-500).
- **Live `gaiadr4.gaia_source` (7 priority targets):** **`7 / 7` (`100%`)** — all 7 have **`ipd_frac_multi_peak = 0`** and `19–64` RV transits (`rv_err = 0.11–0.37 km/s`).
- **Live `gaiadr4.nss_masses` posteriors:** **`700 / 1,000` (`70.0%`)** in BH/MG-1000 (including **`500 / 500` complete** across BH/MG-500!) + `38 / 38` Exotics-38 = **`738` total**.
- **Live `gaiadr3.nss_two_body_orbit` matches:** **`252`**.
- **CDS SIMBAD `sim-script` & VizieR `asu-tsv`:** HTTP 404 (logged honestly, zero fabricated values).

## Priority-7 Live `gaiadr4.gaia_source` Variability & RV Check
| Gaia DR4 `source_id` | Tier | DR4 `G` | `BP-RP` | `plx/err` | `nRV` (`rv_err`) | `IPD` | DR4 `phot_variable_flag` |
|---|---|---:|---:|---:|---:|---:|---|
| `471785905309371520` | `TIER_1_DARK_PRIORITY` | 12.05 | 1.66 | 25.2 | 36 (0.26) | 0 | **`NON_VARIABLE`** |
| `5865217647344332928` | `TIER_2_WATCHLIST` (`q=1.29`) | 12.04 | 2.43 | 22.9 | 19 (0.15) | 0 | **`POSSIBLE`** |
| `5818874988883127552` | `TIER_1_DARK_PRIORITY` (`q=1.21`) | 9.50 | 0.74 | 55.2 | 47 (0.11) | 0 | `VARIABLE` |
| `5862730831259845504` | `TIER_1_DARK_PRIORITY` | 13.41 | 2.69 | 30.2 | 37 (0.37) | 0 | `VARIABLE` |
| `2067310631656421248` | `TIER_1_DARK_PRIORITY` | 13.62 | 4.40 | 18.2 | 49 (0.21) | 0 | `VARIABLE` |
| `2222137468167120896` | `TIER_1_DARK_PRIORITY` (`P=32 d`) | 10.29 | 1.49 | 75.8 | 23 (0.22) | 0 | `VARIABLE` |
| `6450739165730115840` | `TIER_2_WATCHLIST` (`|z|=3.4 kpc`) | 11.95 | 1.36 | 22.1 | 64 (0.15) | 0 | `VARIABLE` |

## Empirical Luminous-Secondary Calibration: **`31.0%` (`217 / 700`)**
Across **`700`** BH & Mass-Gap targets with live ESA `gaiadr4.nss_masses` posterior bounds, **`217` (`31.0%`)** have `fluxratio_lower > 0.02` (`FLAGGED_LUMINOUS`). Combined with orbit instability (`35` `dP > 20%`) and strictly negative flux CIs (`4`), **`250 / 1,000` (`25.0%`)** of the BH/MG-1000 cohort are flagged/downgraded as false-positive risks.

## BH/MG-1000 Triage Summary
- **`0` premature new `TIER_1_DARK_PRIORITY` promotions** (strict guard requires live DR4 `fluxratio` CI **and** DR3→DR4 `dP <= 5%`; the `5` Exotics-38 Tier-1 survivors remain top priority).
- **`750` `TIER_2_WATCHLIST`** · **`211` `FLAGGED_LUMINOUS`** · **`29` `FLAGGED_ORBIT_UNSTABLE`** · **`6` `FLAGGED_LUMINOUS_AND_UNSTABLE`** · **`4` `FLAGGED_NEG_FLUX_CI`**.
- Key risk flags: `254` `HIGH_RUWE_GT_1P4` (`146` `> 2.0`), `251` `MASSIVE_PRIMARY_M1_GE_5`, `145` `MARGINAL_POSITIVE_FLUX`, `120` `NEG_FLUX_POINT_EST`, `70` `HIGH_Q_DARK_TENSION`, `11` `MULTI_PEAK_BLEND_RISK`.

## Machine-Readable Artifacts
- Resumable checkpoint (`1,038` targets): [`data/vetting_checkpoint_v1.json`](../data/vetting_checkpoint_v1.json)
- Mirrored BH/MG-1000 cohort: [`data/vetting_cohort_1000_bh_mg_20261231.json`](../data/vetting_cohort_1000_bh_mg_20261231.json) · [`docs/data/ouranos_vetting_cohort_latest.json`](data/ouranos_vetting_cohort_latest.json)
- Coverage summary: [`docs/data/ouranos_vetting_summary.json`](data/ouranos_vetting_summary.json)
