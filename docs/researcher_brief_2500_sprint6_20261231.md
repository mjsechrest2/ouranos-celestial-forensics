# OURANOS Sprint 6 Researcher Brief — 2,538 / 7,596 (33.41%) Milestone & 9/9 AllWISE+2MASS Priority Closure

**Date:** 2026-12-31 (UTC) · **Lead Researcher:** Janus (Pelagos Research) · **Base Commit:** `dd7c27c`  
**Scientific Status:** All surviving entries are **unconfirmed archival candidates** (never confirmed black holes, compact objects, or discoveries).

## Summary Metrics

| Metric | Before (Sprint 5) | After (Sprint 6) | Notes |
| --- | ---: | ---: | --- |
| Registry Checkpoint | 2,038 / 7,596 (26.83%) | **2,538 / 7,596 (33.41%)** | +500 unique unvetted targets (`m2_lower = 1.730–1.632 M☉`) |
| `gaia_source` Enriched (`DR3_FALLBACK`) | 2,022 / 2,038 (99.2%) | **2,518 / 2,538 (99.2%)** | +496/500 via IRSA `gaia_dr3_source` (20 total absent in DR3) |
| IRSA AllWISE + 2MASS Priority Cross-Matches | 7 / 7 | **16 / 16 (100%)** | +9/9 sub-arcsecond (`0.020"–0.143"`) via IRSA Gator |
| DR4 `nss_masses` Posteriors (Cohort) | 1,175 | **1,175** | ESA TAP HTTP 503; stopped cleanly, zero fabricated values |
| DR4 `gaia_source` Variability Audits | 182 | **182** | `VARIABLE: 110 (60.4%)` · `NON_VARIABLE: 46 (25.3%)` · `POSSIBLE: 26 (14.3%)` |
| Empirical Luminous-Secondary Rate (`fluxratio_lower > 0.02`) | 351 / 1,175 (29.9%) | **351 / 1,175 (29.9%)** | Unchanged pending ESA TAP recovery |
| Cohort Tier Counts (`n = 2,500`) | 9 Tier 1 / 1,601 Tier 2 / 390 Flagged | **9 Tier 1 / 2,101 Tier 2 / 390 Flagged** | Strict guard: DR4 `fluxratio` CI AND DR3→DR4 `dP <= 5%` |

## 9 / 9 Live IRSA AllWISE + 2MASS Photometry (`TIER_1_DARK_PRIORITY` Cohort Promotions)

Queried via Caltech IRSA Gator (`allwise_p3as_psd`, 5" cone search, including 2MASS `J/H/K`). All 9 targets are **clean photospheric across W1–W3** (`W1−W2` from `-0.161` to `-0.071`, `W1−W3` from `-0.030` to `+0.214`), ruling out hot circumstellar dust or strong AGN/YSO IR excess.

| `source_id` | Sep (`"`) | AllWISE Designation | `J` | `K` | `W1` | `W2` | `W3` | `W4` | `W1−W2` | `W1−W3` | `W1−W4` | Notes |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `6056466085746487424` | 0.029 | `J125048.80-601221.5` | 9.123 | 7.880 | 7.731 | 7.892 | 7.685 | 7.492 | -0.161 | +0.046 | +0.239 | Clean photospheric (`RUWE=1.12`) |
| `5861107505442312960` | 0.139 | `J123339.47-645317.5` | 9.810 | 8.673 | 8.502 | 8.608 | 8.288 | 7.406 | -0.106 | +0.214 | +1.096 | Clean W1–W3; moderate W4 excess (`RUWE=1.11`) |
| `6053956209913597696` | 0.088 | `J123611.18-621413.0` | 9.281 | 7.883 | 7.661 | 7.750 | 7.679 | 8.049 | -0.089 | -0.018 | -0.388 | Clean photospheric (`RUWE=1.37`) |
| `5328999780838334720` | 0.034 | `J084105.49-483914.8` | 10.665 | 9.769 | 9.577 | 9.648 | 9.519 | 8.858 | -0.071 | +0.058 | +0.719 | Clean W1–W3; mild W4 (`RUWE=1.35`) |
| `5308192176129948160` | 0.143 | `J095241.83-543130.0` | 10.439 | 9.181 | 9.002 | 9.103 | 8.804 | 7.756 | -0.101 | +0.198 | +1.246 | Clean W1–W3; moderate W4 (`RUWE=1.78`) |
| `2177980668889710592` | 0.029 | `J213345.62+565334.4` | 10.597 | 9.408 | 9.202 | 9.296 | 9.189 | 8.817 | -0.094 | +0.013 | +0.385 | Clean photospheric (`RUWE=1.61`) |
| `5355122012448012800` | 0.087 | `J101453.10-554709.6` | 10.442 | 9.420 | 9.275 | 9.370 | 9.136 | 8.354 | -0.095 | +0.139 | +0.921 | Clean W1–W3; moderate W4 (`RUWE=1.82`) |
| `4111282612939072896` | 0.058 | `J172631.25-235638.8` | 9.885 | 8.491 | 8.273 | 8.380 | 8.303 | 8.130 | -0.107 | -0.030 | +0.143 | Clean photospheric (`RUWE=2.10`) |
| `5950919630929436160` | 0.020 | `J171222.26-470022.1` | 10.043 | 8.778 | 8.599 | 8.716 | 8.609 | 8.845 | -0.117 | -0.010 | -0.246 | Clean photospheric (`RUWE=2.03`) |

## Endpoint Status & Follow-Up Queue

- **Caltech IRSA Gator (`allwise_p3as_psd`):** UP & fast — preferred workaround for IRSA TAP VOTABLE-JSON wrapping and CDS VizieR HTTP 404.
- **Caltech IRSA TAP (`gaia_dr3_source`, `FORMAT=csv`):** UP & reliable (`496/500` returned on the new slice).
- **ESA Gaia DR4 TAP (`gaiadr4.gaia_source`, `gaiadr4.nss_masses`):** Returned HTTP 503 across 3 consecutive checks; stopped cleanly with zero fabricated values.
- **Next Sprint Priorities:** Re-run `gaiadr4.gaia_source` variability/PSF-blend audits on the 9 Cohort Tier 1 promotions + expand past `n = 250+`, backfill remaining `gaiadr4.nss_masses` posteriors (`1,175 / 2,500`), and push checkpoint coverage past `3,000 / 7,596`.
