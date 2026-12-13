# OURANOS — Autonomous 12-Channel Uncharted Celestial Discovery Engine

**Research by Michael Sechrest** · **Live Interactive Portal:** [https://mjsechrest2.github.io/ouranos-celestial-forensics/](https://mjsechrest2.github.io/ouranos-celestial-forensics/)

Modeled on the **Pelagos** forensic discovery architecture, **OURANOS** fuses **12 distinct astrophysical, kinematic, photometric, interferometric, computer-vision, relativistic, and unsupervised anomaly-detection channels** over live open astronomical archives (**ESA Gaia DR3**, **AllWISE**, **2MASS**, **Gaia NSS**, **NASA Exoplanet Archive**, **STScI MAST**, and **CDS Aladin HiPS2FITS**) using calibrated Bayesian log-Bayes-Factor fusion and direct multi-band visual falsification.

## v1.2 Release Highlights (Operation First Sky + Operation Deep Halo)
- **3,444 unique Gaia DR3 stars** screened across 7 live sky theaters (Pleiades Halo, Taurus Nursery, Hyades Core, Galactic Bulge / Baade's Window, Orion Outskirts, Upper Scorpius, Cygnus / Kepler Deep Field)
- **254 high-confidence uncharted hits (`log BF >= 10`)** passing the automated NASA Exoplanet Archive Uncharted Gate (10 confirmed exoplanets and 3 TESS TOIs screened out)
- **241 Gaia DR3 `astrophysical_parameters`**, **196 2MASS J/H/Ks**, and **23 Gaia variability classifier** matches
- **49 Common Proper Motion (CPM) wide-companion pairs** discovered via 3D phase-space clustering
- **Global Record Target:** `Gaia 66521213693847808` (Pleiades Halo, 123.1 pc, RUWE 19.45, **+32.31 log BF**)

## Quick Start
```bash
python3 ouranos.py --preset pleiades_halo --max-stars 500 --top-n 4 --out-dir ./ouranos_out
python3 ouranos.py --ra 270.89 --dec -30.03 --radius 0.12 --top-n 4 --out-dir ./bulge_out
```
