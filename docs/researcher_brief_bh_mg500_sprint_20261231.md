# OURANOS v8.2 — BH-Range & Upper Mass-Gap 500-Target Sprint Brief (2026-12-31)

**Lead Researcher:** Janus (Pelagos Research)  
**Checkpoint Coverage:** **`538 / 7,596` (`7.08%`)** unique targets (`38` Exotics shortlist + **`500` highest-mass BH-range & upper Mass-Gap cohort**, `m2_lower = 9.29 .. 2.50 M☉`).  
**Scientific Status:** Every surviving entry remains an **unconfirmed archival candidate**; zero confirmed black holes or compact objects.

## Live Archive Enrichment & Endpoint Status
- **Total live `gaiadr3.gaia_source` (`DR3_FALLBACK`):** **`485 / 538` (`90.1%`)** (`448 / 500` in BH/MG-500; `236 / 238` in Exotics-38 + BH-200).
- **Total live `gaiadr3.nss_two_body_orbit` matches:** **`147`**.
- **Live `gaiadr4.nss_masses` posterior bounds (BH/MG-500):** **`225 / 500`** (plus `38 / 38` already cached for Exotics-38).
- `gaiadr4.gaia_source`: HTTP 503 during sprint (honestly logged, zero fabricated values).
- CDS SIMBAD `sim-script` & VizieR `asu-tsv`: HTTP 404 during sprint (honestly logged, queued for retry).

## Key Scientific Calibration Finding: **28.9% Luminous-Secondary False-Positive Rate**
Across the **`225`** BH/MG-500 targets with live ESA `gaiadr4.nss_masses` posterior bounds, **`65` (`28.9%`)** have `fluxratio_lower > 0.02` (`FLAGGED_LUMINOUS`) — demonstrating quantitatively that point-estimate `fluxratio_g` screening alone admits nearly 3 in 10 statistically luminous ordinary companions.

## BH/MG-500 Triage Summary
- **`0` new `TIER_1_DARK_PRIORITY` promotions** (strict guard requires both live DR4 `fluxratio` CI **and** DR3→DR4 `dP <= 5%`).
- **`417` `TIER_2_WATCHLIST`** unconfirmed archival candidates.
- **`65` `FLAGGED_LUMINOUS`** (`fG_lower > 0.02`).
- **`17` `FLAGGED_ORBIT_UNSTABLE`** (`DR3→DR4 dP > 20%`).
- **`1` `FLAGGED_NEG_FLUX_CI`** (strictly negative `fluxratio` posterior interval).
- Major risk flags: `188` `MASSIVE_PRIMARY_M1_GE_5`, `129` `HIGH_RUWE_GT_1P4` (`56` `> 2.0`), `56` `NEG_FLUX_POINT_EST`, `9` `MULTI_PEAK_BLEND_RISK`, `23` `HIGH_Q_DARK_TENSION`.

## Top BH-200 Backfill Discoveries (Live DR4 `nss_masses` Posteriors)
| Gaia DR4 `source_id` | `M1` (`M☉`) | `M2` (`M☉`, CI) | `q` | `fG` (CI) | `G` / `RUWE` / `log g` | Scientific Note |
|---|---:|---:|---:|---:|---|---|
| `5865217647344332928` | 5.83 | 7.52 [7.24, 7.81] | **1.291** | **+0.0024 [-0.0382, +0.0422]** | 12.01 / 1.12 / 1.30 | Inverted `q > 1.29` dark-floor supergiant; `fG_up = +4.2%` vs MS `L2/L1 ≈ 2.45×` |
| `5325728935593593344` | 7.95 | 6.55 [6.06, 7.06] | 0.825 | **+0.0032 [-0.0270, +0.0338]** | 12.13 / 1.31 / — | Tight `+3.4%` upper flux bound on massive companion |
| `2165577215661667840` | 5.94 | 7.45 [7.06, 7.93] | **1.253** | +0.0477 [+0.0137, +0.0840] | 11.10 / 1.12 / 1.66 | Marginal positive flux (`fG_lo = +0.014`); watch evolved giant |
| `2199766353613691392` | 11.29 | 9.68 [6.89, 13.98] | 0.858 | +0.0115 [-0.1095, +0.1844] | 11.80 / 1.18 / — | Wide posterior CI (`fG_up = +0.184`) |

## Machine-Readable Artifacts
- Resumable checkpoint (`538` targets): [`data/vetting_checkpoint_v1.json`](../data/vetting_checkpoint_v1.json)
- Mirrored BH/MG-500 cohort: [`data/vetting_cohort_500_bh_mg_20261231.json`](../data/vetting_cohort_500_bh_mg_20261231.json) · [`docs/data/ouranos_vetting_cohort_latest.json`](data/ouranos_vetting_cohort_latest.json)
- Coverage summary: [`docs/data/ouranos_vetting_summary.json`](data/ouranos_vetting_summary.json)
