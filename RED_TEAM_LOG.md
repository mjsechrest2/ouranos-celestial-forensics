# OURANOS Red Team Log — Exotic Hunt (Batch 52, 2026-12-16)

**Mode:** Staging-only (`0` promotions into active catalog).  
**Baseline Frozen:** `v8.0` (`301` active leads: `7` Exotic WD + `108` Class A + `186` Class B; `283` orbit-solved + `18` unsolved; `219/301` RVS; `307` audited incl. `6` preserved self-kills).  
**Batch Outcome:** **HONEST NULL** (`2` staged -> `2` Red-Team kills -> `0` survivors -> `0` promoted).

---

## 1. Bookkeeper Reconciliation (Single Count Universe)

- `staged`: `2` (`2924341084643425024`, `4617874623921982848`)
- `red_team_killed`: `2`
- `survivors`: `0`
- `promoted`: `0`
- `self_kills_preserved`: `6` (unchanged in `docs/ouranos_v8_0_ranked_index.csv`)
- **Re-sum check:** `staged (2) = survivors (0) + red_team_killed (2)`; `active_after (301) = active_before (301) + promoted (0)`.
- **Blind Recoveries Reconciliation:** `44` (Batches 1–27) + `54` (Batches 28–51 web-vet exclusions) = **`98`** across `docs/data/ouranos_stats.json`, `data/ouranos_blind_recoveries_roster.json`, and `docs/index.html`.

---

## 2. Scout Summary (Scout Rejections Counted Separately from Red-Team Kills)

| Scout | Target Regime (Gaia DR4 TAP) | Raw Screened | Scout Rejections | Staged |
|---|---|---:|---:|---:|
| **Scout 1** | WD/sdB hosts, orbit-solved, `M2` in `1.4–5.0 Msun` (`nss_masses` `m2 >= 1.15`, `SB1`/`AstroSpectroSB1` `f(M) >= 0.15`, `Orbital` `f_a >= 0.25`) | `2,223` | `2,223` (all `108` `nss_masses` hits were red M/K dwarfs with `BP-RP >= 1.42`, `0` WD/sdB; `0` `SB1`/`Orbital` WD/sdB hits) | `0` |
| **Scout 2** | Halo / thick-disk high-velocity (`vtan >= 90–120 km/s`) exotic WDs/sdBs in `nss_two_body_orbit` | `800` | `800` (`0` on WD/sdB color-magnitude locus) | `0` |
| **Scout 3** | Ultra-massive dark WD companions (`m2 >= 1.10 Msun`) in `gaiadr4.nss_masses` | `109` | `109` (`0` with `BP-RP < 0.85`) | `0` |
| **Scout 4** | Unsolved RUWE+RVS exotic tail (`ruwe >= 2.0`, `rv_nb_transits >= 4`, `rv_renormalised_gof >= 4.0`, `ipd_frac_multi_peak < 10`) | `4` (`BP-RP < 0.75`) | `2` (`3361718662615551872`, `4566143529548160128` rejected at Scout gate as G/K dwarfs `M_G = 6.12–6.63, BP-RP = 0.59–0.68`) | `2` |

---

## 3. Red-Team Kill Cascade (Separate Context, Kill Credit Only)

Every staged candidate was tested in strict order:
`(1) SIMBAD/alias` -> `(2) TIC/TESS EB` -> `(3) WDS/visual double` -> `(4) Photometric blend/crowding` -> `(5) Hierarchical triple` -> `(6) Instrument/OrbitalAlternative artifact` -> `(7) arXiv prior claim`.

### Candidate 1: `2924341084643425024` (Scout 4)
- **Gaia `source_id`:** `"2924341084643425024"`
- **Host class:** Blue / Late-A–Early-F Turnoff (`G = 10.694`, `M_G = 3.948`, `BP-RP = 0.283`, `parallax = 4.474 ± 0.055 mas`, `vtan = 32.6 km/s`) — not a degenerate WD
- **Companion mass + uncertainty + method:** Unconstrained (NSS `Orbital` has no `K1` / `nss_masses` entry; `P = 593.08 d`, `e = 0.038`, `gof = 10.92`, `sig = 112.97`)
- **Orbit solved or not:** **Solved** in `gaiadr4.nss_two_body_orbit` (`Orbital`, `P = 593.08 d`) — violates Scout 4 unsolved requirement
- **RVS status:** `rv_nb_transits = 69`, `rv_renormalised_gof = 15.165`, `rv_assumed_sb2 = False`
- **Alias checks performed:** `gaiadr4.gaia_source`, `gaiadr4.nss_two_body_orbit`, `gaiadr4.nss_two_body_orbit_supp`, `gaiadr4.nss_multiple_orbits`, `gaiadr4.nss_multiple_orbits_supp`, `gaiadr4.vari_eclipsing_binary`, `gaiadr4.bh_two_body_orbit`, SIMBAD TAP 10" cone (0 matches), Google web search (`"2924341084643425024"` — 0 hits)
- **Red-team kill attempts & outcomes:**
  1. SIMBAD/alias: Pass (0 matches in SIMBAD TAP 10" cone; 0 web hits)
  2. TIC/TESS EB: Pass (`0` in `gaiadr4.vari_eclipsing_binary`)
  3. WDS/visual double: Pass (`1` source within 5" in Gaia DR4, `ipd_frac_multi_peak = 0`)
  4. Photometric blend/crowding: Pass (isolated within 5")
  5. Hierarchical triple: Pass (`0` in `nss_multiple_orbits` / `_supp`)
  6. Instrument / NSS status artifact: **KILLED** — already present in `gaiadr4.nss_two_body_orbit` (`Orbital`, `gof = 10.92 > 10` threshold) and `M_G = 3.95, BP-RP = 0.283` is a normal A/F star rather than a WD/sdB.
  7. arXiv prior claim: Not reached (already killed at step 6)
- **Confidence:** High (kill)
- **Unchecked items:** TESS lightcurve, VizieR WDS/TIC (aborted after Step 6 kill)

### Candidate 2: `4617874623921982848` (Scout 4)
- **Gaia `source_id`:** `"4617874623921982848"`
- **Host class:** Blue B/A/sdB-locus star (`G = 11.658`, `M_G = 4.053`, `BP-RP = -0.074`, `parallax = 3.014 ± 0.036 mas`, `vtan = 31.7 km/s`)
- **Companion mass + uncertainty + method:** Unconstrained (unsolved RUWE+RVS; `RUWE = 2.261`, `rv_nb_transits = 6`, `rv_renormalised_gof = 22.155`)
- **Orbit solved or not:** **Unsolved** (`0` hits in `gaiadr4.nss_two_body_orbit` and `_supp`)
- **RVS status:** `rv_nb_transits = 6`, `rv_renormalised_gof = 22.155`, `rv_assumed_sb2 = False`
- **Alias checks performed:** `gaiadr4.gaia_source`, `gaiadr4.nss_two_body_orbit`, `gaiadr4.nss_two_body_orbit_supp`, `gaiadr4.nss_multiple_orbits`, `gaiadr4.nss_multiple_orbits_supp`, `gaiadr4.vari_eclipsing_binary`, `gaiadr4.bh_two_body_orbit`, SIMBAD TAP 10" cone (0 matches), Google web search (`"4617874623921982848"` — 0 hits)
- **Red-team kill attempts & outcomes:**
  1. SIMBAD/alias: Pass (0 matches in SIMBAD TAP 10" cone; 0 web hits)
  2. TIC/TESS EB: Pass (`0` in `gaiadr4.vari_eclipsing_binary`)
  3. WDS/visual double & 4. Photometric blend/crowding: **KILLED** — `gaiadr4.gaia_source` 5" cone reveals bright physical companion `4617874619625353984` at **`sep = 1.488"`** with **`G = 8.815 mag`** (`2.84 mag` / `13.7x` brighter than target!), `BP-RP = 0.489`, matching parallax `2.988 mas` (`RUWE = 4.825`), plus `ipd_frac_multi_peak = 9`. Resolved luminous binary blend explains both `RUWE = 2.26` and RVS contamination.
  5–7. Not reached (killed at Steps 3–4)
- **Confidence:** High (kill)
- **Unchecked items:** TESS lightcurve, arXiv (aborted after Steps 3–4 kill)

---

## 4. Neon Adjudication

- **Batch 52 Verdict:** **HONEST NULL** (`0` survivors, `0` promotions, `0` Priority Freezes).
- **Deciding Evidence:** Exhaustive live Gaia DR4 TAP sweeps across `gaiadr4.nss_masses` (`m2 >= 1.15`), `gaiadr4.nss_two_body_orbit` (`SB1`/`AstroSpectroSB1`/`Orbital` + `nss_two_body_orbit_supp`), and high-`vtan` halo orbits yielded `0` novel WD/sdB dark-companion leads; the `2` blue unsolved RUWE+RVS candidates staged by Scout 4 were both killed by the Red Team (`2924341084643425024` already in `nss_two_body_orbit` with `gof=10.92` on an F-star locus; `4617874623921982848` blended with a `1.488"` `G=8.81` physical companion).
- **Kill Criteria Status:** This is **Batch 1** of Exotic Hunt honest null (`0` survivors). Per kill criteria, a second consecutive exotic batch yielding only alias-known objects, blends, or triples will mark the current-sensitivity exotic channel exhausted and pivot the swarm.
