# OURANOS Ch J14 — Researcher Follow-Up Brief (2026-12-16)

**Status:** Candidate / lead only (staging; `v8.0` active count remains `301`). No claim of discovery or confirmation pending ground-based radial-velocity (RV) spectroscopy and high-contrast imaging.

## 1. Priority-Frozen Candidate: Gaia DR4 `3232591299792476672` (`G 82-48`)
- **Priority Freeze:** `data/priority/2026-12-16_3232591299792476672.json` (`SHA-256: f4bd50fbee47f620a2ae7fcd5d6ab3a1cf2893d6c44aa71ccbb755846ae0a540`)
- **Aliases:** `G 82-48`, `TYC 88-356-1`, `2MASS J04471174+0209396`
- **Coordinates (J2000, propagated from DR4 J2016):** `04h47m11.74s +02d09m39.7s` (`71.798903, +2.161031 deg`)
- **Host:** M0.5V–M1V dwarf (`G = 10.582`, `BP-RP = 1.986`, `d = 26.20 pc`, `M_G = 8.490`, `delta_MG = -0.099 mag` vs. single-star MS, `Teff_gspspec = 3917 K`, `logg = 5.02`, `[M/H] = -0.16`, `M1 ≈ 0.502 Msun`)
- **DR4 `Orbital` Solution:** `P = 1754.66 ± 116.47 d`, `e = 0.749 ± 0.078`, `a0 = 0.804 ± 0.064 mas`, `i = 53.04 ± 7.14 deg`, `gof = 2.89`, `significance = 12.50`, `tuwe = 0.891`, `483/578` good AL obs (`k1_a0 = 0` rows)
- **Inferred Companion (assuming `F2 = 0`):** `M2 ≈ 4.90 M_Jup`, `a_rel ≈ 2.27 AU (86.6 mas)`, max projected separation `21.8 mas` (periastron) to `151.5 mas` (apoastron)
- **Key Supporting Checks:**
  - Flat DR4 RVS: `rv_renormalised_gof = -0.928` (`21` transits, `8.163 ± 0.178 km/s`), ruling out a `10.29 km/s` equal-mass twin.
  - DR3→DR4 proper-motion shift: `Δμ = (+0.509, +0.302) mas/yr` (`>10σ`), consistent with the `1754.7 d` reflex orbit.
  - Absent from `gaiadr4.gaia_exoplanet_candidates`, `nss_multiple_orbits`, `vari_planetary_transit`, `vari_eclipsing_binary`, NASA Exoplanet Archive (`pscomppars`), and web literature.
- **Recommended Follow-Up:**
  - **Precision RV** (CARMENES / NEID / HARPS / ESPRESSO): predicted `K1 ≈ 156.6 m/s` (high SNR near periastron given `e = 0.749`).
  - **High-contrast AO imaging** (Keck/NIRC2, VLT/SPHERE): rule out a faint unresolved stellar/brown-dwarf blend inside `150 mas`.
  - **TESS photometry:** verify rotation/activity period and check for transits.

## 2. Sub-Threshold Staged Candidate: Gaia DR4 `5882042344287383936` (`TYC 8707-267-1`)
- **Aliases:** `TYC 8707-267-1`, `2MASS J15305186-5851353`
- **Coordinates (J2000, propagated from DR4 J2016):** `15h30m51.86s -58d51m35.4s` (`232.716099, -58.859835 deg`)
- **Host:** M0.5V–M1V dwarf (`G = 10.225`, `BP-RP = 1.972`, `d = 25.18 pc`, `M_G = 8.220`, `delta_MG = -0.329 mag`, `Teff_gspspec = 3807 K`, `logg = 4.93`, `[M/H] = -0.23`, `M1 ≈ 0.506 Msun`)
- **DR4 `Orbital` Solution:** `P = 1702.4 ± 308.4 d`, `e = 0.299 ± 0.291`, `a0 = 0.161 ± 0.016 mas`, `i = 116.7 ± 8.1 deg`, `gof = 3.88`, `significance = 9.96` (below 12.0 DPAC cut), `tuwe = 0.911`, `608/886` good AL obs (`k1_a0 = 0` rows)
- **Inferred Companion (assuming `F2 = 0`):** `M2 ≈ 0.97 M_Jup`, `a_rel ≈ 2.23 AU (88.4 mas)`, predicted `K1 ≈ 24.3 m/s`
- **Key Checks & Caveats:**
  - Flat DR4 RVS: `rv_renormalised_gof = -1.422` (`21` transits, `0.546 ± 0.164 km/s`), ruling out an `8.10 km/s` twin.
  - Neighbor `5882042344272444544` (`G = 19.37`) confirmed as an unrelated background star (`parallax = 0.03 ± 0.54 mas`, `μ = (-4.87, -3.90) mas/yr`).
  - DR3→DR4 proper-motion shift: `Δμ = (+0.139, -0.066) mas/yr` (`~5.1σ` in PMRA).
  - Caveat: low astrometric significance (`9.96`), large period/eccentricity errors, and borderline CMD offset (`-0.329 mag`). Treat strictly as a sub-threshold lead.
- **Recommended Follow-Up:** High-precision southern RV (HARPS / ESPRESSO, `K1 ≈ 24.3 m/s`) and TESS/AO screening.
