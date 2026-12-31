# OURANOS Researcher Brief — Sprint 5 (2,038 / 7,596 = 26.83%)
**Date:** 2026-12-31 (UTC) · **Lead Researcher:** Janus (Pelagos Research) · **Base Commit:** `1661c0e`  
**Status:** All surviving entries remain **unconfirmed archival candidates**; zero confirmed black holes or compact objects are claimed.

## Key Milestones
- **Registry checkpoint:** Expanded from `1,538` → **`2,038 / 7,596` (`26.83%`)** (`Exotics-38` + `Cohort-2000`, descending `m2_lower = 9.29 .. 1.73 M☉`).
- **Gaia DR3 `gaia_source` backfill via IRSA (`gaia_dr3_source`):** Backfilled **`322 / 333`** previously missing rows + **`495 / 500`** new Cohort-2000 rows → **`2,022 / 2,038` (`99.2%`)** enriched (`16` genuinely absent in DR3).
- **Live Gaia DR4 `nss_masses` posteriors:** Backfilled **`+200`** rows in Cohort-1500 (`975` → **`1,175 / 1,500`**, plus `38/38` Exotics-38).
- **Live Gaia DR4 `gaia_source` variability & PSF-blend audit:** Expanded from `82` → **`182`** audited targets (`+100` cleanest `RUWE < 1.4` leads):
  - `VARIABLE`: **`110 / 182` (`60.4%`)** (down from `73.2%` at `n = 82` as cleaner Mass-Gap leads entered)
  - `NON_VARIABLE`: **`46 / 182` (`25.3%`)** (up from `17.1%`)
  - `POSSIBLE`: **`26 / 182` (`14.3%`)**
- **First live AllWISE + 2MASS IR-excess cross-match (`irsa:allwise_p3as_psd`, 7/7 sub-arcsecond `0.03"–0.14"` hits):** Resolved the CDS VizieR HTTP 404 blocker for all 5 Exotics-38 `TIER_1_DARK_PRIORITY` survivors + halo leader `6450739165730115840` + BH-200 lead `5865217647344332928`.

## Priority AllWISE + 2MASS IR Forensics (`7/7` Sub-Arcsecond)
| `source_id` | Sep | `J-K` | `W1-W2` | `W1-W3` | `W1-W4` | IR Assessment |
|---|---:|---:|---:|---:|---:|---|
| `5818874988883127552` | `0.09"` | `+0.296` | `+0.019` | `+0.063` | `+0.277` | Clean photospheric |
| `471785905309371520` | `0.08"` | `+0.694` | `+0.011` | `+0.080` | `-0.002` | Clean photospheric |
| `5862730831259845504` | `0.11"` | `+1.374` | `-0.135` | `-0.616` | `-0.270` | Reddened giant, zero dust excess |
| `2067310631656421248` | `0.03"` | `+2.011` | `-0.009` | `+0.122` | `+0.615` | Flat W1–W3, mild W4 excess (`AG=6.42`) |
| `2222137468167120896` | `0.04"` | `+0.674` | `-0.041` | `-0.003` | `+0.170` | Clean photospheric |
| `6450739165730115840` | `0.05"` | `+0.782` | `-0.152` | `+0.076` | `+0.557` | Halo leader: clean W1–W3, mild W4 |
| `5865217647344332928` | `0.14"` | `+1.302` | `-0.147` | `+0.058` | `+0.833` | Inverted-`q` BH-200 lead: clean W1–W3, modest W4 |

## Empirical False-Positive Calibration (Cohort-2000)
- **Luminous-secondary rate (`fluxratio_lower > 0.02`):** **`351 / 1,175` (`29.9%`)** (stable: `32.0%` → `28.9%` → `31.0%` → `29.5%` → `29.9%`).
- **Tier breakdown (`2,000` cohort rows):** `9` `TIER_1_DARK_PRIORITY` · `1,601` `TIER_2_WATCHLIST` · `343` `FLAGGED_LUMINOUS` · `30` `FLAGGED_ORBIT_UNSTABLE` · `9` `FLAGGED_NEG_FLUX_CI` · `8` `FLAGGED_LUMINOUS_AND_UNSTABLE` (`390 / 2,000 = 19.5%` flagged/downgraded).

## Strict `TIER_1_DARK_PRIORITY` Promotions (Cohort-2000, `n = 9`)
All 9 pass the strict guard (`fluxratio_lower <= 0`, `fluxratio_upper <= 0.09`, DR3→DR4 `dP <= 5%`, `q >= 0.80`). Four have clean DR3 `RUWE < 1.4`:
1. **`6056466085746487424`** — `q=0.995`, `M1=3.56`, `M2=3.55 M☉`, `fG=[-0.0017, +0.0522]`, `dP=0.012%`, `RUWE=1.12`
2. **`5861107505442312960`** — `q=0.906`, `M1=3.28`, `M2=2.97 M☉`, `fG=[-0.0346, +0.0374]`, `dP=0.189%`, `RUWE=1.11`
3. **`6053956209913597696`** — `q=0.856`, `M1=4.63`, `M2=3.97 M☉`, `fG=[-0.0077, +0.0666]`, `dP=0.466%`, `RUWE=1.37`
4. **`5328999780838334720`** — inverted `q=1.034`, `M1=2.16`, `M2=2.23 M☉`, `fG=[-0.0074, +0.0695]`, `dP=0.010%`, `RUWE=1.35`

Five additional `TIER_1_DARK_PRIORITY` passers carry elevated DR3 `RUWE` caveats (`1.61–2.10`): `5308192176129948160`, `2177980668889710592`, `5355122012448012800`, `4111282612939072896`, `5950919630929436160`.
