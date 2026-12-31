# OURANOS v8.2 — 38-Target Exotics Shortlist Live Vetting Brief (2026-12-31)

**Lead Researcher:** Janus (Pelagos Research)  
**Scope:** All 38 unique targets from the `v8.2` exotics shortlist (`16` Gold-Gate BH-range, `14` Extreme-Eccentricity Heavy-Kick, `5` Extreme Halo Massive, `3` Tight Short-Period Massive Dark Binaries).  
**Scientific Status:** Every surviving entry remains an **unconfirmed archival candidate**, not a confirmed black hole or compact object.

## Live Archive Verification Summary
- **ESA Gaia DR4 TAP `gaiadr4.nss_masses`:** `38 / 38` retrieved (full `m1`, `m2`, `fluxratio` posteriors & 1σ bounds).
- **ESA Gaia DR4 TAP `gaiadr4.bh_two_body_orbit`:** `0 / 38` matches (none are published DR4 BHs).
- **ESA Gaia DR4 TAP `gaiadr4.vari_eclipsing_binary`:** `0 / 38` matches.
- **ESA Gaia DR4 TAP `gaiadr4.nss_multiple_orbits` & `_supp`:** `0 / 38` matches.
- **ESA Gaia DR3 TAP `gaiadr3.nss_two_body_orbit`:** `22 / 38` matches (independent period & `goodness_of_fit` cross-check).
- **Web literature check (2026-12-31):** `0 / 12` prior claims across the top 12 priority IDs.
- **Outcome:** **`5` Tier-1 Dark Priority** · **`22` Tier-2 Watchlist** · **`11` Flagged / Downgraded** (`1` unphysical negative `fluxratio` CI, `6` luminous secondary `fG_lower > 0.02`, `1` luminous + unstable, `3` DR3→DR4 period shift > 20%).

## Tier-1 Dark Priority Survivors (5 Unconfirmed Archival Candidates)
| Gaia DR4 `source_id` | Group | `M1` (`M☉`) | `M2` (`M☉`, CI) | `q` | `fG` (CI) | `P` (d) | DR3→DR4 `dP` |
|---|---|---:|---:|---:|---:|---:|---:|
| `2067310631656421248` | `GOLD_BH` | 6.95 | 5.80 [5.30, 6.39] | 0.835 | 0.0142 [-0.0353, 0.0709] | 660.68 | 1.64% |
| `5818874988883127552` | `GOLD_BH` | 3.96 | 4.79 [4.16, 5.59] | 1.210 | 0.0095 [-0.0538, 0.0873] | 88.24 | 0.02% |
| `471785905309371520` | `GOLD_BH` | 4.01 | 3.91 [3.62, 4.22] | 0.975 | 0.0085 [-0.0317, 0.0503] | 653.30 | 0.76% |
| `5862730831259845504` | `GOLD_BH` | 3.90 | 3.36 [3.13, 3.61] | 0.863 | -0.0318 [-0.0737, 0.0162] | 209.83 | 0.51% |
| `2222137468167120896` | `TIGHT_SHORT` | 3.39 | 2.25 [2.11, 2.48] | 0.663 | -0.0304 [-0.1029, 0.0595] | 32.05 | 0.05% |

### Key Astrophysics Note on Massive Primaries
All 16 Gold-Gate BH-range candidates have massive primaries (`M1 = 3.89–10.75 M☉`). A main-sequence companion with `q = M2/M1 < 0.7` can remain below current `fG` upper bounds without being compact. The strongest immediate spectroscopic follow-up targets are therefore those with **`q >= 0.80` (especially inverted `5818874988883127552` at `q = 1.21` and `471785905309371520` at `q = 0.975`)** or **tightest `fG` upper limit (`5862730831259845504`, `fG_upper = +0.0162`)**, plus tight short-period `2222137468167120896` (`P = 32.05 d`, `dP = 0.05%`).

## Flagged & Downgraded Targets (11)
| Gaia DR4 `source_id` | Tier | `fG` (CI) | DR3→DR4 `dP` | Reason |
|---|---|---:|---:|---|
| `2932698025854266752` | `FLAGGED_ORBIT_UNSTABLE` | 0.0860 [-0.0265, 0.2099] | 117.7% | DR3_DR4_ORBIT_UNSTABLE_GT20PCT |
| `442730692070919424` | `FLAGGED_ORBIT_UNSTABLE` | -0.0117 [-0.0971, 0.1118] | 69.5% | NEG_FLUX_POINT_EST, DR3_DR4_ORBIT_UNSTABLE_GT20PCT, DR3_HIGH_GOF_GT5 |
| `2029424656436066048` | `FLAGGED_ORBIT_UNSTABLE` | -0.0186 [-0.0803, 0.0397] | 285.9% | NEG_FLUX_POINT_EST, DR3_DR4_ORBIT_UNSTABLE_GT20PCT, MASSIVE_PRIMARY_M1_GE_5 |
| `2016017654009520512` | `FLAGGED_LUMINOUS` | 0.0725 [0.0453, 0.1013] | — | LUMINOUS_SECONDARY_GT_2PCT, MASSIVE_PRIMARY_M1_GE_5 |
| `559877063238238080` | `FLAGGED_LUMINOUS` | 0.0792 [0.0338, 0.1204] | — | LUMINOUS_SECONDARY_GT_2PCT |
| `431516291942060672` | `FLAGGED_LUMINOUS` | 0.0640 [0.0408, 0.0869] | — | LUMINOUS_SECONDARY_GT_2PCT |
| `2026875266926509696` | `FLAGGED_LUMINOUS` | 0.0512 [0.0219, 0.0818] | — | LUMINOUS_SECONDARY_GT_2PCT |
| `5611947141054080512` | `FLAGGED_LUMINOUS` | 0.0585 [0.0253, 0.0929] | — | LUMINOUS_SECONDARY_GT_2PCT |
| `6384666664454416768` | `FLAGGED_LUMINOUS` | 0.0635 [0.0203, 0.1111] | — | LUMINOUS_SECONDARY_GT_2PCT |
| `1971547596983970048` | `FLAGGED_LUMINOUS_AND_UNSTABLE` | 0.0918 [0.0607, 0.1265] | 24.6% | LUMINOUS_SECONDARY_GT_2PCT, DR3_DR4_ORBIT_UNSTABLE_GT20PCT, DR3_HIGH_GOF_GT5 |
| `3030994537177832064` | `FLAGGED_NEG_FLUX_CI` | -0.0532 [-0.0909, -0.0146] | — | NEG_FLUX_CI_UNPHYSICAL |

## Archive Limitations & Next Step
- `gaiadr4.gaia_source` returned HTTP 503 during this audit window, and CDS SIMBAD TAP / VizieR TAP were unreachable (`404` / timeout). **Next concrete research step:** run a retry pass against `gaiadr4.gaia_source` (`ruwe`, `ipd_frac_multi_peak`, `bp_rp`, `phot_g_mean_mag`, `rv_nb_transits`, `teff_gspphot`, `logg_gspphot`) and CDS SIMBAD/VizieR/2MASS/AllWISE/TESS/ZTF cone searches specifically targeting the **5 Tier-1 survivors** and the highest-`|z|` halo survivor (`6450739165730115840`, `|z| = 3,432 pc`).
- Machine-readable audit JSON: [`data/exotics_38_vetting_audit_20261231.json`](../data/exotics_38_vetting_audit_20261231.json) · [`docs/data/ouranos_exotics_38_vetted.json`](data/ouranos_exotics_38_vetted.json).

## Live `gaiadr3.gaia_source` Enrichment Pass (2026-12-31 · `DR3_FALLBACK`)
Using `engine/ouranos_archive_pipeline.py` (with explicit `DR3_FALLBACK` tagging while `gaiadr4.gaia_source` returned HTTP 503), **`37 / 38`** shortlist targets now carry live astrometry, photometry, and GSP-Phot parameters (`1755822492203795328` has no DR3 row). Across the 37 matched targets: `10` have `RUWE > 1.4` (`5` `> 2.0`), and **`0` have `ipd_frac_multi_peak >= 5`**.

| Gaia DR4 `source_id` | Tier | `G` | `BP-RP` | `RUWE` | `IPD` | `Teff` (K) | `log g` | `A_G` | Key Note |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `5818874988883127552` | `TIER_1_DARK_PRIORITY` | 9.49 | 0.74 | 1.16 | 0 | — | — | — | Bright, isolated PSF; top 1-m RV target (`q=1.21`) |
| `471785905309371520` | `TIER_1_DARK_PRIORITY` | 12.02 | 1.65 | **1.68** | 0 | — | — | — | Flagged `HIGH_RUWE_GT_1P4` (orbital reflex or inner pair) |
| `5862730831259845504` | `TIER_1_DARK_PRIORITY` | 13.37 | 2.69 | 1.17 | 0 | — | — | — | Clean isolated PSF; tightest `fG_up=+0.0162` |
| `2067310631656421248` | `TIER_1_DARK_PRIORITY` | 13.61 | **4.41** | 1.32 | 0 | 5,928 | **1.92** | **6.42** | Heavily reddened evolved giant; IR/UV SED needed |
| `2222137468167120896` | `TIER_1_DARK_PRIORITY` | 10.26 | 1.49 | 1.07 | 1 | 6,093 | **2.37** | 1.52 | Bright yellow giant; `P=32.05 d` |
| `6450739165730115840` | `TIER_2_WATCHLIST` | 11.93 | 1.35 | 1.33 | 0 | — | — | — | Halo leader (`|z|=3,432 pc`), clean PSF |
