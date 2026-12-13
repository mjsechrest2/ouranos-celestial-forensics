# OURANOS — Autonomous 12-Channel Uncharted Celestial Discovery Engine

**Research by Michael Sechrest** · **Live Interactive Portal:** [https://mjsechrest2.github.io/ouranos-celestial-forensics/](https://mjsechrest2.github.io/ouranos-celestial-forensics/)

Modeled on the **Pelagos** forensic discovery architecture, **OURANOS** fuses **12 distinct astrophysical, kinematic, photometric, interferometric, computer-vision, relativistic, and unsupervised anomaly-detection channels** over live open astronomical archives (**ESA Gaia DR3**, **AllWISE**, **2MASS**, **Gaia NSS**, **NASA Exoplanet Archive**, **STScI MAST**, and **CDS Aladin HiPS2FITS**) using calibrated Bayesian log-Bayes-Factor fusion and direct multi-band visual falsification.

## v1.4 Release Highlights (Operation Solar Neighborhood — 11-Sector Release)
- **5,147 unique Gaia DR3 stars** screened across 11 live sky theaters (Solar Neighborhood `< 30 pc`, Chamaeleon I, Rho Ophiuchi, Carina Nebula, Pleiades Halo, Taurus Nursery, Hyades Core, Galactic Bulge / Baade's Window, Orion Outskirts, Upper Scorpius, and Cygnus / Kepler Deep Field)
- **501 high-confidence uncharted hits (`log BF >= 10`)** passing the automated NASA Exoplanet Archive Uncharted Gate (36 confirmed exoplanets and 5 TESS TOIs screened out)
- **485 Gaia DR3 `astrophysical_parameters`**, **422 2MASS J/H/Ks**, and **62 Gaia variability classifier** matches
- **78 Common Proper Motion (CPM) wide-companion pairs** discovered via 3D phase-space clustering
- **7 Upcoming Relativistic Astrometric Microlensing Alignments (2027–2038)** predicted via CH10 forward propagation (`b_min < 5"`), including **5 HST/JWST/Gaia-resolvable lensing events** (`0.40–0.80 mas` deflection) driven by `Gaia 1872046574983497216` (`3.50 pc`, `5,178.7 mas/yr`)
- **All-Time Global Record Target:** `Gaia 5201126475432043776` (Chamaeleon I, 188.2 pc, RUWE 28.09, **+36.93 log BF**)
- **Top Solar Neighborhood (`< 30 pc`) Hit:** `Gaia 207033680124098048` (17.59 pc, G 15.90, RUWE 4.82, **+35.30 log BF**)

## Autonomous GitHub Actions Sweeps
This repository includes `.github/workflows/ouranos_nightly_sweep.yml`, which runs weekly automated Gaia DR3 sweeps and supports on-demand custom-coordinate sweeps from the **Actions** tab (`workflow_dispatch` with `preset`, `ra`, `dec`, `radius`, `max_stars`, and `top_n`).

## Quick Start
```bash
python3 ouranos.py --preset pleiades_halo --max-stars 500 --top-n 4 --out-dir ./ouranos_out
python3 ouranos.py --ra 270.89 --dec -30.03 --radius 0.12 --top-n 4 --out-dir ./bulge_out
```
