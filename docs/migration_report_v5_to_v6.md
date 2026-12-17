# Migration Report: OURANOS Vetter `v5.0` → `v6.0` (P0 Audit Remediation)

**Effective date:** 2026-12-17  
**Frozen catalog baseline (untouched):** `v8.0` (`301` active: `7` WD, `108` A, `186` B; `283` orbit-solved + `18` unsolved; `219/301` RVS; `6` self-kills; `98` blind recoveries)  
**Legacy vetter preserved:** `engine/ouranos_bh_vetter_v5.py`  
**Hardened vetter introduced:** `engine/ouranos_bh_vetter_v6.py`

This report documents the methodological changes between `v5.0` and `v6.0` without rewriting or overwriting any historical staging JSONs, priority freezes, or `v8.0` catalog records.

## Side-by-Side Methodology Changes

| # | Audit Area | `v5.0` Behavior (`ouranos_bh_vetter_v5.py`) | `v6.0` Behavior (`ouranos_bh_vetter_v6.py`) |
|---|---|---|---|
| 1 | **RV semi-amplitude provenance** | Treated `rv_err * sqrt(2*N)` as an implied `K1` and used it in the `KILL_RV_MISMATCH` gate. | Tracks explicit `RvAmplitudeSource` (`EPOCH_FIT`, `PROXY_ONLY`, `UNAVAILABLE`). Only verified `EPOCH_FIT` amplitudes may gate RV consistency; `rv_err * sqrt(2*N)` is marked `PROXY_ONLY` and never kills or confirms a target. |
| 2 | **Missing extinction (`A_G`)** | Coerced `None` to `0.0` via `ap.get("ag_gspphot") or 0.0`. | Preserves missing `A_G` as `None` and returns explicit `ExtinctionStatus` (`CONSTRAINED`, `UNCERTAIN`, `EXTINCTION_UNAVAILABLE`), deferring luminosity kills when extinction is unavailable. |
| 3 | **Face-on inclination (`inc = 0.0°`)** | Used `h["inclination"] or 60.0`, silently coercing `0.0°` to `60.0°`. | Uses explicit `is None` checks (`60.0 if inc_deg is None else float(inc_deg)`), preserving face-on `0.0°` orbits (`K1_pred = 0.0 km/s`). |
| 4 | **DR3→DR4 astrometric consistency** | Computed `dplx_sigma` and `dpm` for display only; not enforced in verdict logic. | Enforces `AstrometricConsistencyStatus` (`CONSISTENT`, `INCONSISTENT`, `UNAVAILABLE`) inside `evaluate_candidate_verdict_v6`, returning `KILL_ASTROMETRIC_INCONSISTENCY` on threshold violations. |
| 5 | **Main-sequence luminosity exclusion** | Step-function `ms_abs_mag_g()` with fixed point offsets (`+0.8` single, `+0.5` pair). | Piecewise-linear `ms_abs_mag_g()` paired with uncertainty-widened `predict_ms_g_interval()` accounting for mass uncertainty and intrinsic scatter. |
| 6 | **Parallax SNR gating** | Filtered only `g.parallax > 0.2` in ADQL before computing `d_pc = 1000 / parallax`. | Requires `parallax / parallax_error >= 5.0` both in `compute_distance_pc_gated()` and in `build_orbital_m1_adql()`; low-SNR rows return `DEFER_LOW_PARALLAX_SNR`. |
| 7 | **Overclaiming verdict label** | Returned `GOLD_RV_VERIFIED_BH` for surviving `M2_lower >= 2.0 M_sun` rows. | Removed `GOLD_RV_VERIFIED_BH`. Replaced with `SURVIVE_HIGH_MASS_NEEDS_FOLLOWUP` reflecting that external epoch spectroscopy is still required. |
| 8 | **HTTP User-Agent** | Used a generic `Google-Agent` string. | Uses truthful `OURANOS-Celestial-Forensics/6.0 (+https://github.com/mjsechrest2/ouranos-celestial-forensics)`. |

## Impact Assessment on Historical Records (No Historical Rewrites)

### Batches 57–58 (Halo NS / Massive-WD Candidates)
- **Batch 57 (`6649242903366012032`):** The initial `SPURIOUS_SB1_SOLUTION` kill was later refined in Batch 59 to astrometry-vs-SB1 impossibility (`a1 = 28.7 mas` vs `RUWE = 2.34`) plus a `2.80"` physical M-dwarf twin (`6649243109518412032`, `ΔG = 0.70 mag`). Under `v6.0`, the `PROXY_ONLY` rule prevents that initial `radial_velocity_error` shortcut from triggering a spurious RV mismatch verdict in the first place.
- **Batch 58 (`4598904715448017792`, `4028823089088954112`, `6118216376702387328`):** All three remain staged follow-up targets (`SURVIVE_STAGE_PRIORITY` / `SURVIVE_STAGE`). Under `v6.0`, uncertainty-widened MS intervals keep the inner-pair caveat explicit for `4028823089088954112` and `6118216376702387328`, while `4598904715448017792` remains the cleanest single-MS-excluded candidate pending external spectra.

### Batch 59 (`SB1_M1` Low-Mass Host BH/Mass-Gap Sweep)
- **Methodology alignment:** Batch 59 documented that `gaia_source.radial_velocity_error` on `nss_two_body_orbit` rows is the center-of-mass velocity error rather than raw RV scatter. `v6.0` codifies that finding directly in `estimate_rv_amplitude()` via `RvAmplitudeSource.UNAVAILABLE` for `SB1_M1` rows lacking epoch-fit `K1`.
- **Top survivors (`5826524737989544448`, `5592279420652449536`):** Remain staged follow-up candidates. Note that `5592279420652449536` has small parallax (`0.221 mas`), so `v6.0` explicitly enforces parallax SNR checks before trusting `1000 / parallax` distances.

### Batch 60 (High-Latitude `|b| >= 10°` DR4 BH Sweep)
- All `10/10` official ESA `gaiadr4.bh_two_body_orbit` blind recoveries remain intact in `data/staging/highlat_bh_batch60_20261216.json` and continue to be verified by `engine/audit_staging_closure.py`.
- Under `v6.0`, any novel surviving `M2_lower >= 2.0 M_sun` candidate from future runs is labeled `SURVIVE_HIGH_MASS_NEEDS_FOLLOWUP` rather than `GOLD_RV_VERIFIED_BH`.

### Batch 61 (NS-Desert `ORBITAL_M1` Sweep)
- **Pass 61A (`4299153377290229248`, `6681932071251023872`):** Both remain luminous single-MS kills in the historical staging log; `v6.0` re-evaluation would only enforce explicit `A_G` constraint checks and widened MS intervals.
- **Pass 61B (`5805568321200905728`):** Previously noted `A_G = 0.02` and `M_G0 = 4.22`. Under `v6.0`, its `k1_rvs_implied` value is treated strictly as `PROXY_ONLY`, so follow-up verification relies on epoch spectroscopy rather than the Gaia summary RV error.

### Batch 62 (Final DR4 Frontier Sweep)
- Preserved verbatim in `data/staging/dr4_closure_batch62_20261216.json`. Future re-sweeps using `v6.0` will tag each candidate under the `schemas/ouranos_candidate_v1.schema.json` contract separating `observed`, `derived`, and `hypothesized` attributes.

### G 82-48 Priority Freeze (`3232591299792476672`)
- **Freeze record unchanged:** `data/priority/2026-12-16_3232591299792476672.json` retains its verified SHA-256 `f4bd50fbee47f620a2ae7fcd5d6ab3a1cf2893d6c44aa71ccbb755846ae0a540`.
- **v6.0 compatibility:** G 82-48 is nearby (`plx = 38.169 ± 0.015 mas`, SNR `> 2500`), has a well-constrained inclination (`53.04° ± 7.14°`, non-zero), and is an exoplanet-channel (`j14_dr4_exoplanet`) astrometric orbit candidate. It passes the `v6.0` parallax SNR gate easily and remains `CANDIDATE_STAGED_PRIORITY_FREEZE` awaiting independent radial-velocity/direct-imaging confirmation.
