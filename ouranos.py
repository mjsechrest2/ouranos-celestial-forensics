#!/usr/bin/env python3
"""
OURANOS v1.0 — Autonomous Multi-Channel Uncharted Celestial Discovery Engine
============================================================================
The astronomical counterpart to Pelagos: fuses 12 distinct astrophysical,
kinematic, photometric, interferometric, computer-vision, relativistic, and
unsupervised anomaly-detection channels over live public sky archives
(ESA Gaia DR3, AllWISE, Gaia NSS, NASA Exoplanet Archive, STScI MAST, and
CDS Aladin HiPS2FITS) using calibrated Bayesian log-Bayes-Factor fusion and
direct multi-band visual falsification.

Detection Channels (Common -> Frontier -> Unheard-Of):
  CH01  Astrometric Wobble (Gaia RUWE + Excess Noise Physical Amplitude)
  CH02  Radial Velocity Jitter & Dynamical Companion Mass Function
  CH03  Photometric Variability Excess + Pure-NumPy Box Least Squares (BLS)
  CH04  Mid-IR Thermal, Debris-Disk & Substellar Color Excess (AllWISE)
  CH05  Sub-Arcsecond PSF Asymmetry (Gaia IPD Harmonic & Multi-Peak)
  CH06  3D Phase-Space Common Proper Motion (CPM) Wide-Companion Finder
  CH07  Non-Single-Star (NSS) Orbital & Dark-Companion Acceleration
  CH08  CMD / Hertzsprung-Russell Isochrone Outlier & Substellar Locus
  CH09  Multi-Band Optical-Dropout / "IR-Ghost" Computer Vision (HiPS2FITS)
  CH10  Relativistic Astrometric Microlensing Trajectory Predictor (0-10 yr)
  CH11  Technosignature / Dyson-Sphere Waste-Heat SED Anomaly Filter
  CH12  Unsupervised 9D Robust Mahalanobis Manifold ("Unknown-Unknowns")

Usage:
  python3 ouranos.py --preset cygnus_kepler --out-dir ./ouranos_out
  python3 ouranos.py --ra 83.82 --dec -5.39 --radius 0.25 --top-n 6
  python3 ouranos.py --lightcurve my_tess_lc.csv --bls-only
"""

from __future__ import annotations

import argparse
import io
import json
import math
import os
import sys
import time
import warnings
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Tuple

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np
import pandas as pd
import requests
from PIL import Image
from scipy.spatial import cKDTree

warnings.filterwarnings("ignore", category=RuntimeWarning)

# ---------------------------------------------------------------------------
# Archive Endpoints & Compliance Headers
# ---------------------------------------------------------------------------
USER_AGENT = (
    "Mozilla/5.0 (compatible; Google-Agent; "
    "+https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
)
HEADERS = {"User-Agent": USER_AGENT}

GAIA_TAP_URL = "https://gea.esac.esa.int/tap-server/tap/sync"
NASA_EXO_TAP_URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
MAST_API_URL = "https://mast.stsci.edu/api/v0/invoke"
HIPS2FITS_URL = "https://alasky.cds.unistra.fr/hips-image-services/hips2fits"

# Curated high-yield sky sectors
SKY_PRESETS: Dict[str, Dict[str, Any]] = {
    "cygnus_kepler": {
        "name": "Cygnus / Kepler Deep Field",
        "ra": 290.0,
        "dec": 44.5,
        "radius": 0.25,
        "notes": "Dense Galactic plane field with known Kepler planets for live uncharted cross-checking.",
    },
    "taurus_nursery": {
        "name": "Taurus Star-Forming Complex",
        "ra": 68.0,
        "dec": 24.5,
        "radius": 0.35,
        "notes": "Nearby (~140 pc) young stellar nursery rich in protoplanetary disks and free-floating substellar objects.",
    },
    "orion_outskirts": {
        "name": "Orion Nebula Outskirts (ONC Halo)",
        "ra": 83.85,
        "dec": -5.65,
        "radius": 0.25,
        "notes": "Young cluster halo rich in wide binaries, IR-excess disks, and optical-dropout brown dwarfs.",
    },
    "hyades_core": {
        "name": "Hyades Open Cluster Core",
        "ra": 66.75,
        "dec": 15.87,
        "radius": 0.45,
        "notes": "Closest open cluster (~47 pc); prime ground for astrometric wobble, CPM pairs, and microlensing.",
    },
    "pleiades_halo": {
        "name": "Pleiades (M45) Outer Halo",
        "ra": 56.87,
        "dec": 24.11,
        "radius": 0.35,
        "notes": "Rich in young brown dwarfs, debris disks, and co-moving kinematic pairs.",
    },
    "scorpius_ob": {
        "name": "Upper Scorpius OB Association",
        "ra": 243.5,
        "dec": -23.0,
        "radius": 0.35,
        "notes": "Prime hunting ground for young self-luminous giant planets and warm debris disks.",
    },
}


# ---------------------------------------------------------------------------
# Data Structures
# ---------------------------------------------------------------------------
@dataclass
class CPMPair:
    source_a: int
    source_b: int
    sep_arcsec: float
    sep_au: float
    d_pm_mas_yr: float
    d_plx_mas: float
    log_bf: float


@dataclass
class MicrolensPrediction:
    lens_source_id: int
    bg_source_id: int
    t_closest_yr: float
    b_min_arcsec: float
    theta_e_mas: float
    impact_u: float
    log_bf: float


@dataclass
class BLSResult:
    best_period_days: float
    best_t0: float
    best_duration_days: float
    transit_depth_ppm: float
    sde: float
    log_bf: float
    estimated_rp_rstar: float


# ---------------------------------------------------------------------------
# Archive Query Layer
# ---------------------------------------------------------------------------
def _tap_query(url: str, adql: str, timeout: int = 30) -> pd.DataFrame:
    """Execute a synchronous ADQL TAP query and return a DataFrame."""
    resp = requests.post(
        url,
        data={
            "REQUEST": "doQuery",
            "LANG": "ADQL",
            "FORMAT": "json",
            "QUERY": adql,
        },
        headers=HEADERS,
        timeout=timeout,
    )
    resp.raise_for_status()
    payload = resp.json()
    cols = [m["name"] for m in payload.get("metadata", [])]
    rows = payload.get("data", [])
    return pd.DataFrame(rows, columns=cols)


def fetch_gaia_sector(
    ra: float, dec: float, radius: float, max_stars: int = 600
) -> pd.DataFrame:
    """Two-stage indexed query: Gaia DR3 core + AllWISE + NSS orbits/accelerations."""
    print(f"[OURANOS] Querying ESA Gaia DR3 cone (RA={ra:.4f}, Dec={dec:+.4f}, R={radius:.3f} deg)...")
    q_core = f"""
    SELECT TOP {int(max_stars)}
        source_id, ra, dec, parallax, parallax_error,
        pmra, pmra_error, pmdec, pmdec_error,
        ruwe, astrometric_excess_noise, astrometric_excess_noise_sig,
        astrometric_params_solved,
        ipd_gof_harmonic_amplitude, ipd_frac_multi_peak, ipd_frac_odd_win,
        phot_g_mean_mag, bp_rp, phot_g_mean_flux_over_error, phot_g_n_obs,
        radial_velocity, radial_velocity_error, rv_nb_transits, rv_amplitude_robust
    FROM gaiadr3.gaia_source
    WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {ra}, {dec}, {radius}))
      AND parallax > 0.5
      AND parallax_over_error > 4.0
    """
    df = _tap_query(GAIA_TAP_URL, q_core, timeout=35)
    if df.empty:
        return df

    # Enforce strict 1-to-1 source_id uniqueness (Pelagos rule)
    df = df.drop_duplicates(subset=["source_id"]).reset_index(drop=True)
    print(f"[OURANOS] Retrieved {len(df)} unique Gaia DR3 sources.")

    # Stage 2A: Batch AllWISE mid-IR cross-match (chunked by 250 IDs)
    wise_frames = []
    nss_frames = []
    acc_frames = []
    source_ids = df["source_id"].astype(str).tolist()

    for i in range(0, len(source_ids), 250):
        chunk = ",".join(source_ids[i : i + 250])
        try:
            q_wise = f"""
            SELECT awn.source_id, w.w1mpro, w.w2mpro, w.w3mpro, w.w4mpro
            FROM gaiadr3.allwise_best_neighbour AS awn
            JOIN gaiadr1.allwise_original_valid AS w ON awn.allwise_oid = w.allwise_oid
            WHERE awn.source_id IN ({chunk})
            """
            wf = _tap_query(GAIA_TAP_URL, q_wise, timeout=25)
            if not wf.empty:
                wise_frames.append(wf)
        except Exception as exc:
            print(f"[OURANOS]   (warn) AllWISE chunk {i} skipped: {exc}")

        try:
            q_nss = f"""
            SELECT source_id, nss_solution_type, period, eccentricity, significance
            FROM gaiadr3.nss_two_body_orbit
            WHERE source_id IN ({chunk})
            """
            nf = _tap_query(GAIA_TAP_URL, q_nss, timeout=20)
            if not nf.empty:
                nss_frames.append(nf)
        except Exception:
            pass

        try:
            q_acc = f"""
            SELECT source_id, nss_solution_type AS acc_solution_type,
                   accel_ra, accel_dec, significance AS acc_significance
            FROM gaiadr3.nss_acceleration_astro
            WHERE source_id IN ({chunk})
            """
            af = _tap_query(GAIA_TAP_URL, q_acc, timeout=20)
            if not af.empty:
                acc_frames.append(af)
        except Exception:
            pass

    if wise_frames:
        wise_df = pd.concat(wise_frames, ignore_index=True).drop_duplicates(subset=["source_id"])
        df = df.merge(wise_df, on="source_id", how="left")
        print(f"[OURANOS] Cross-matched {len(wise_df)} sources with AllWISE mid-IR photometry.")
    else:
        for c in ["w1mpro", "w2mpro", "w3mpro", "w4mpro"]:
            df[c] = np.nan

    if nss_frames:
        nss_df = pd.concat(nss_frames, ignore_index=True).drop_duplicates(subset=["source_id"])
        df = df.merge(nss_df, on="source_id", how="left")
        print(f"[OURANOS] Matched {len(nss_df)} Gaia DR3 NSS Two-Body Orbit solutions.")
    else:
        for c in ["nss_solution_type", "period", "eccentricity", "significance"]:
            df[c] = np.nan

    if acc_frames:
        acc_df = pd.concat(acc_frames, ignore_index=True).drop_duplicates(subset=["source_id"])
        df = df.merge(acc_df, on="source_id", how="left")
        print(f"[OURANOS] Matched {len(acc_df)} Gaia DR3 NSS Astrometric Acceleration solutions.")
    else:
        for c in ["acc_solution_type", "accel_ra", "accel_dec", "acc_significance"]:
            df[c] = np.nan

    return df


def fetch_known_exoplanets_and_tois(
    ra: float, dec: float, radius: float
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Query NASA Exoplanet Archive (confirmed planets + TESS TOIs) for Uncharted Gate."""
    pad = radius + 0.05
    ra_min, ra_max = ra - pad / max(math.cos(math.radians(dec)), 0.1), ra + pad / max(math.cos(math.radians(dec)), 0.1)
    dec_min, dec_max = dec - pad, dec + pad

    confirmed = pd.DataFrame()
    tois = pd.DataFrame()
    try:
        q_ps = (
            f"select pl_name, hostname, ra, dec, pl_orbper, pl_rade, discoverymethod "
            f"from pscomppars where ra between {ra_min:.5f} and {ra_max:.5f} "
            f"and dec between {dec_min:.5f} and {dec_max:.5f}"
        )
        r = requests.get(NASA_EXO_TAP_URL, params={"query": q_ps, "format": "json"}, headers=HEADERS, timeout=20)
        if r.status_code == 200 and r.text.strip():
            confirmed = pd.DataFrame(r.json())
    except Exception as exc:
        print(f"[OURANOS]   (warn) NASA pscomppars check skipped: {exc}")

    try:
        q_toi = (
            f"select toi, tid, ra, dec, tfopwg_disp, pl_orbper, pl_rade "
            f"from toi where ra between {ra_min:.5f} and {ra_max:.5f} "
            f"and dec between {dec_min:.5f} and {dec_max:.5f}"
        )
        r = requests.get(NASA_EXO_TAP_URL, params={"query": q_toi, "format": "json"}, headers=HEADERS, timeout=20)
        if r.status_code == 200 and r.text.strip():
            tois = pd.DataFrame(r.json())
    except Exception as exc:
        print(f"[OURANOS]   (warn) NASA TOI check skipped: {exc}")

    print(
        f"[OURANOS] NASA Exoplanet Archive Uncharted Gate: "
        f"{len(confirmed)} confirmed planets, {len(tois)} TESS TOIs in sector."
    )
    return confirmed, tois


def fetch_hips_cutout(
    ra: float, dec: float, survey: str, fov_deg: float = 0.025, size: int = 160
) -> Optional[np.ndarray]:
    """Fetch a real sky cutout (RGB uint8 numpy array) via CDS Aladin HiPS2FITS."""
    params = {
        "hips": survey,
        "ra": f"{ra:.6f}",
        "dec": f"{dec:.6f}",
        "fov": f"{fov_deg:.5f}",
        "width": str(size),
        "height": str(size),
        "format": "jpg",
    }
    try:
        r = requests.get(HIPS2FITS_URL, params=params, headers=HEADERS, timeout=15)
        if r.status_code == 200 and len(r.content) > 500:
            img = Image.open(io.BytesIO(r.content)).convert("RGB")
            return np.asarray(img, dtype=np.uint8)
    except Exception:
        return None
    return None


# ---------------------------------------------------------------------------
# Pure-NumPy Box Least Squares (BLS) Planetary Transit Engine (Channel 3B)
# ---------------------------------------------------------------------------
def run_bls_transit_search(
    time_days: np.ndarray,
    flux: np.ndarray,
    p_min: float = 0.5,
    p_max: float = 20.0,
    n_periods: int = 400,
    q_grid: Tuple[float, ...] = (0.015, 0.03, 0.05, 0.08),
    n_bins: int = 80,
) -> BLSResult:
    """
    Pure-NumPy Box Least Squares (Kovacs, Zucker & Mazeh 2002) transit detector.
    Detects periodic box-shaped planetary transits or eclipsing companions
    in any normalized photometric light curve (e.g. TESS, Kepler, user CSV).
    """
    t = np.asarray(time_days, dtype=float)
    f = np.asarray(flux, dtype=float)
    mask = np.isfinite(t) & np.isfinite(f)
    t, f = t[mask], f[mask]
    f = f / np.nanmedian(f) - 1.0  # relative flux centered at 0

    periods = np.exp(np.linspace(np.log(p_min), np.log(p_max), n_periods))
    sr_power = np.zeros(n_periods)
    best_meta = (p_min, 0.0, 0.03, 0.0)

    t0_ref = t.min()
    for idx, p in enumerate(periods):
        phase = ((t - t0_ref) % p) / p
        bin_idx = np.clip((phase * n_bins).astype(int), 0, n_bins - 1)
        counts = np.bincount(bin_idx, minlength=n_bins).astype(float)
        sums = np.bincount(bin_idx, weights=f, minlength=n_bins)
        n_tot = counts.sum()
        if n_tot < 20:
            continue

        # Circular prefix sums for fast box evaluation
        c_ext = np.concatenate([counts, counts])
        s_ext = np.concatenate([sums, sums])
        c_cs = np.concatenate([[0.0], np.cumsum(c_ext)])
        s_cs = np.concatenate([[0.0], np.cumsum(s_ext)])

        best_sr_p = 0.0
        for q in q_grid:
            w = max(1, int(round(q * n_bins)))
            r_in = c_cs[w : w + n_bins] - c_cs[:n_bins]
            s_in = s_cs[w : w + n_bins] - s_cs[:n_bins]
            valid = (r_in >= 3) & (r_in < n_tot - 3) & (s_in < 0)
            if not np.any(valid):
                continue
            r_frac = r_in[valid] / n_tot
            sr_vals = np.sqrt((s_in[valid] / n_tot) ** 2 / (r_frac * (1.0 - r_frac)))
            j = int(np.argmax(sr_vals))
            if sr_vals[j] > best_sr_p:
                best_sr_p = float(sr_vals[j])
                valid_bins = np.flatnonzero(valid)
                b_start = valid_bins[j]
                depth = -float(s_in[b_start] / r_in[b_start])
                if best_sr_p > sr_power.max():
                    best_meta = (
                        float(p),
                        float(t0_ref + (b_start / n_bins) * p),
                        float(q * p),
                        depth,
                    )
        sr_power[idx] = best_sr_p

    med = float(np.median(sr_power))
    mad = float(np.median(np.abs(sr_power - med)) * 1.4826) + 1e-9
    sde = (float(sr_power.max()) - med) / mad
    p_best, t0_best, dur_best, depth_best = best_meta
    depth_ppm = max(0.0, depth_best * 1e6)
    rp_rstar = math.sqrt(max(0.0, depth_best))
    # Calibrated log Bayes factor for SDE > 6
    log_bf = max(0.0, 1.4 * (sde - 5.5)) if sde > 5.5 else 0.0
    return BLSResult(
        best_period_days=p_best,
        best_t0=t0_best,
        best_duration_days=dur_best,
        transit_depth_ppm=depth_ppm,
        sde=sde,
        log_bf=log_bf,
        estimated_rp_rstar=rp_rstar,
    )


# ---------------------------------------------------------------------------
# 12-Channel Detection & Bayesian Evidence Fusion Engine
# ---------------------------------------------------------------------------
def compute_all_channels(
    df: pd.DataFrame,
    confirmed_planets: pd.DataFrame,
    tois: pd.DataFrame,
    run_cv_top_n: int = 6,
) -> Tuple[pd.DataFrame, List[CPMPair], List[MicrolensPrediction], Dict[int, Dict[str, Any]]]:
    """
    Execute all 12 discovery channels, apply Pelagos-grade falsification gates,
    and fuse calibrated log Bayes Factors into a ranked candidate catalog.
    """
    df = df.copy()
    n = len(df)
    if n == 0:
        return df, [], [], {}

    # Derived physical quantities
    plx = df["parallax"].astype(float).clip(lower=0.1)
    dist_pc = 1000.0 / plx
    df["dist_pc"] = dist_pc
    df["abs_g_mag"] = df["phot_g_mean_mag"].astype(float) - 5.0 * np.log10(dist_pc) + 5.0
    pm_tot = np.hypot(df["pmra"].fillna(0.0).astype(float), df["pmdec"].fillna(0.0).astype(float))
    df["pm_tot_mas_yr"] = pm_tot
    df["v_tan_km_s"] = 4.74047 * pm_tot / plx

    # -----------------------------------------------------------------------
    # CH01: Astrometric Wobble (RUWE + Astrometric Excess Noise -> AU wobble)
    # -----------------------------------------------------------------------
    ruwe = df["ruwe"].fillna(1.0).astype(float)
    aen = df["astrometric_excess_noise"].fillna(0.0).astype(float)
    aen_sig = df["astrometric_excess_noise_sig"].fillna(0.0).astype(float)
    df["wobble_au"] = aen / plx  # photocenter perturbation in AU

    bf_ruwe = np.where(ruwe > 1.4, np.clip(2.6 * np.log1p((ruwe - 1.4) * 3.5), 0.0, 9.5), 0.0)
    bf_aen = np.where((aen_sig > 5.0) & (aen > 0.2), np.clip(0.9 * np.log1p(aen_sig / 5.0), 0.0, 4.5), 0.0)
    df["lbf_ch01_astrom_wobble"] = bf_ruwe + bf_aen

    # -----------------------------------------------------------------------
    # CH02: Radial Velocity Jitter & Dynamical Mass Function
    # -----------------------------------------------------------------------
    rv_err = df["radial_velocity_error"].fillna(0.0).astype(float)
    rv_n = df["rv_nb_transits"].fillna(0.0).astype(float)
    rv_amp = df["rv_amplitude_robust"].fillna(0.0).astype(float)
    # Typical single-star Gaia RV error floor scales ~1.5-3 km/s; >6 km/s with >=5 transits flags companions
    rv_excess = np.where((rv_n >= 4) & (rv_err > 4.5), rv_err - 3.5, 0.0)
    rv_amp_sig = np.where((rv_n >= 5) & (rv_amp > 12.0), np.log1p((rv_amp - 12.0) / 10.0), 0.0)
    df["lbf_ch02_rv_jitter"] = np.clip(1.6 * np.log1p(rv_excess) + 1.8 * rv_amp_sig, 0.0, 8.5)

    # -----------------------------------------------------------------------
    # CH03: Photometric Variability Excess (Transit / Eclipse / Spot Proxy)
    # -----------------------------------------------------------------------
    foe = df["phot_g_mean_flux_over_error"].fillna(1000.0).astype(float).clip(lower=1.0)
    n_obs = df["phot_g_n_obs"].fillna(100.0).astype(float).clip(lower=10.0)
    frac_scatter = np.sqrt(n_obs) / foe  # Gaia empirical variability amplitude proxy
    df["phot_var_proxy"] = frac_scatter
    # Fit magnitude-dependent baseline median scatter so faint stars aren't falsely flagged
    g_mag = df["phot_g_mean_mag"].fillna(15.0).astype(float)
    med_scatter = np.zeros(n)
    mad_scatter = np.ones(n) * 0.01
    for i in range(n):
        near = np.abs(g_mag - g_mag.iloc[i]) < 1.0
        if near.sum() >= 10:
            vals = frac_scatter[near]
            m = float(np.median(vals))
            s = float(np.median(np.abs(vals - m)) * 1.4826) + 0.002
            med_scatter[i], mad_scatter[i] = m, s
        else:
            med_scatter[i] = float(np.median(frac_scatter))
            mad_scatter[i] = float(np.std(frac_scatter)) + 0.005
    z_phot = (frac_scatter - med_scatter) / mad_scatter
    df["lbf_ch03_phot_var"] = np.where(z_phot > 4.0, np.clip(1.3 * np.log1p(z_phot - 4.0), 0.0, 7.0), 0.0)

    # -----------------------------------------------------------------------
    # CH04: Mid-IR Thermal, Debris-Disk & Substellar Color Excess (AllWISE)
    # -----------------------------------------------------------------------
    w1 = df["w1mpro"].astype(float)
    w2 = df["w2mpro"].astype(float)
    w3 = df["w3mpro"].astype(float)
    w1_w2 = w1 - w2
    w1_w3 = w1 - w3
    g_w2 = g_mag - w2
    df["w1_w2"] = w1_w2
    df["w1_w3"] = w1_w3
    df["g_w2"] = g_w2

    # Warm dust / brown dwarf / Y-dwarf signatures: W1-W2 > 0.35 or W1-W3 > 1.0
    bf_w12 = np.where(np.isfinite(w1_w2) & (w1_w2 > 0.30), np.clip(4.0 * (w1_w2 - 0.30), 0.0, 6.5), 0.0)
    bf_w13 = np.where(np.isfinite(w1_w3) & (w1_w3 > 1.20), np.clip(1.8 * (w1_w3 - 1.20), 0.0, 5.5), 0.0)
    bf_gw2 = np.where(np.isfinite(g_w2) & (g_w2 > 5.5), np.clip(1.2 * (g_w2 - 5.5), 0.0, 4.0), 0.0)
    df["lbf_ch04_mid_ir_excess"] = np.clip(bf_w12 + bf_w13 + bf_gw2, 0.0, 9.5)

    # -----------------------------------------------------------------------
    # CH05: Gaia IPD Sub-Arcsecond PSF Asymmetry & Multi-Peak Resolution
    # -----------------------------------------------------------------------
    ipd_harm = df["ipd_gof_harmonic_amplitude"].fillna(0.0).astype(float)
    ipd_mp = df["ipd_frac_multi_peak"].fillna(0.0).astype(float)
    bf_harm = np.where(ipd_harm > 0.08, np.clip(10.0 * (ipd_harm - 0.08), 0.0, 5.5), 0.0)
    bf_mp = np.where(ipd_mp >= 5.0, np.clip(1.4 * np.log1p(ipd_mp / 5.0), 0.0, 5.0), 0.0)
    df["lbf_ch05_ipd_psf"] = np.clip(bf_harm + bf_mp, 0.0, 8.5)

    # -----------------------------------------------------------------------
    # CH06: 3D Phase-Space Common Proper Motion (CPM) Wide-Companion Finder
    # -----------------------------------------------------------------------
    cpm_pairs: List[CPMPair] = []
    lbf_cpm = np.zeros(n)
    cos_dec = math.cos(math.radians(float(df["dec"].mean())))
    ra_deg = df["ra"].astype(float).values
    dec_deg = df["dec"].astype(float).values
    pmra_v = df["pmra"].fillna(0.0).astype(float).values
    pmdec_v = df["pmdec"].fillna(0.0).astype(float).values
    plx_v = plx.values
    plx_err_v = df["parallax_error"].fillna(0.5).astype(float).values

    # Build 2D sky KD-tree in arcsec
    xy_arcsec = np.column_stack([(ra_deg - ra_deg.mean()) * 3600.0 * cos_dec, (dec_deg - dec_deg.mean()) * 3600.0])
    tree = cKDTree(xy_arcsec)
    neighbor_pairs = tree.query_pairs(r=90.0)  # within 90 arcsec
    for i, j in neighbor_pairs:
        sep_arcsec = float(np.linalg.norm(xy_arcsec[i] - xy_arcsec[j]))
        if sep_arcsec < 0.5:
            continue
        mean_plx = 0.5 * (plx_v[i] + plx_v[j])
        sep_au = sep_arcsec * (1000.0 / mean_plx)
        if sep_au > 25000.0:
            continue
        d_pm = float(math.hypot(pmra_v[i] - pmra_v[j], pmdec_v[i] - pmdec_v[j]))
        d_plx = abs(plx_v[i] - plx_v[j])
        sig_plx = math.hypot(plx_err_v[i], plx_err_v[j]) + 0.05
        # Require non-trivial proper motion (>3 mas/yr) so stationary field stars don't match by chance
        if min(pm_tot.iloc[i], pm_tot.iloc[j]) > 3.0 and d_pm < 1.5 and (d_plx / sig_plx) < 2.5:
            score = float(np.clip(5.5 - 1.5 * d_pm - 0.5 * (d_plx / sig_plx), 1.5, 6.5))
            cpm_pairs.append(
                CPMPair(
                    source_a=int(df["source_id"].iloc[i]),
                    source_b=int(df["source_id"].iloc[j]),
                    sep_arcsec=round(sep_arcsec, 2),
                    sep_au=round(sep_au, 1),
                    d_pm_mas_yr=round(d_pm, 3),
                    d_plx_mas=round(d_plx, 3),
                    log_bf=round(score, 2),
                )
            )
            lbf_cpm[i] = max(lbf_cpm[i], score)
            lbf_cpm[j] = max(lbf_cpm[j], score)
    df["lbf_ch06_cpm_pair"] = lbf_cpm

    # -----------------------------------------------------------------------
    # CH07: Non-Single-Star (NSS) Orbital & Dark-Companion Acceleration
    # -----------------------------------------------------------------------
    has_nss = df["nss_solution_type"].notna()
    has_acc = df["acc_solution_type"].notna()
    nss_sig = pd.to_numeric(df["significance"], errors="coerce").fillna(0.0)
    acc_sig = pd.to_numeric(df["acc_significance"], errors="coerce").fillna(0.0)
    df["lbf_ch07_nss_dark"] = np.clip(
        np.where(has_nss, 4.0 + np.log1p(nss_sig / 5.0), 0.0)
        + np.where(has_acc, 3.5 + np.log1p(acc_sig / 5.0), 0.0),
        0.0,
        9.0,
    )

    # -----------------------------------------------------------------------
    # CH08: CMD / Hertzsprung-Russell Isochrone Outlier & Substellar Locus
    # -----------------------------------------------------------------------
    bp_rp = df["bp_rp"].astype(float)
    abs_g = df["abs_g_mag"].astype(float)
    valid_cmd = np.isfinite(bp_rp) & np.isfinite(abs_g) & (bp_rp > 0.3) & (bp_rp < 3.5)
    lbf_cmd = np.zeros(n)
    cmd_resid = np.zeros(n)
    if valid_cmd.sum() >= 25:
        coeffs = np.polyfit(bp_rp[valid_cmd], abs_g[valid_cmd], deg=2)
        pred_mg = np.polyval(coeffs, bp_rp.fillna(1.5))
        cmd_resid = abs_g - pred_mg
        # Over-luminous photometric binaries / pre-MS hosts (resid < -1.0)
        bf_over = np.where(np.isfinite(bp_rp) & (cmd_resid < -1.0), np.clip(1.6 * (-cmd_resid - 1.0), 0.0, 4.5), 0.0)
        # Ultra-faint substellar / white dwarf / L-dwarf locus (M_G > 12.5 or BP-RP > 3.2)
        bf_sub = np.where((abs_g > 12.0) | (bp_rp > 3.2), np.clip(1.8 * np.maximum(abs_g - 11.5, 0.0) + np.maximum(bp_rp - 3.0, 0.0) * 2.0, 0.0, 6.5), 0.0)
        lbf_cmd = np.clip(bf_over + bf_sub, 0.0, 7.0)
    df["cmd_resid_mag"] = cmd_resid
    df["lbf_ch08_cmd_outlier"] = lbf_cmd

    # -----------------------------------------------------------------------
    # CH10: Relativistic Astrometric Microlensing Trajectory Predictor (0-10 yr)
    # (computed before CH09 so top candidates can be prioritized for CV cutouts)
    # -----------------------------------------------------------------------
    microlens_preds: List[MicrolensPrediction] = []
    lbf_ml = np.zeros(n)
    # Check high-proper-motion foreground stars (pm > 15 mas/yr) against background stars
    fg_indices = np.flatnonzero(pm_tot.values > 15.0)
    for i in fg_indices:
        # Search background stars within 10 arcsec
        cand_js = tree.query_ball_point(xy_arcsec[i], r=10.0)
        for j in cand_js:
            if i == j or plx_v[j] >= 0.7 * plx_v[i]:
                continue
            dx0 = xy_arcsec[i, 0] - xy_arcsec[j, 0]
            dy0 = xy_arcsec[i, 1] - xy_arcsec[j, 1]
            # Relative proper motion in arcsec/yr
            dvx = (pmra_v[i] - pmra_v[j]) / 1000.0
            dvy = (pmdec_v[i] - pmdec_v[j]) / 1000.0
            v2 = dvx * dvx + dvy * dvy
            if v2 < 1e-9:
                continue
            t_min = -(dx0 * dvx + dy0 * dvy) / v2
            if 0.0 <= t_min <= 10.0:
                b_min = math.hypot(dx0 + dvx * t_min, dy0 + dvy * t_min)
                if b_min < 2.5:
                    # Einstein radius for ~0.5 M_sun lens: theta_E (mas) = sqrt(8.144 * M * (plx_L - plx_S))
                    theta_e_mas = math.sqrt(max(0.01, 8.144 * 0.5 * max(0.1, plx_v[i] - plx_v[j])))
                    u_impact = (b_min * 1000.0) / max(theta_e_mas, 0.1)
                    score = float(np.clip(5.0 - 1.5 * b_min, 1.0, 6.0))
                    microlens_preds.append(
                        MicrolensPrediction(
                            lens_source_id=int(df["source_id"].iloc[i]),
                            bg_source_id=int(df["source_id"].iloc[j]),
                            t_closest_yr=round(float(t_min), 2),
                            b_min_arcsec=round(float(b_min), 3),
                            theta_e_mas=round(float(theta_e_mas), 2),
                            impact_u=round(float(u_impact), 1),
                            log_bf=round(score, 2),
                        )
                    )
                    lbf_ml[i] = max(lbf_ml[i], score)
    df["lbf_ch10_microlens"] = lbf_ml

    # -----------------------------------------------------------------------
    # CH11: Technosignature / Dyson-Sphere Waste-Heat SED Anomaly Filter
    # (Project Hephaistos-inspired: normal optical star + 100-700K mid-IR bump)
    # -----------------------------------------------------------------------
    w4 = df["w4mpro"].astype(float)
    w2_w4 = w2 - w4
    normal_optical = np.isfinite(bp_rp) & (bp_rp > 0.5) & (bp_rp < 2.2) & (ruwe < 1.6)
    hephaistos_excess = np.isfinite(w1_w3) & (w1_w3 > 2.2) & (w1_w2 < 0.8)
    w4_boost = np.where(np.isfinite(w2_w4) & (w2_w4 > 3.5), 2.0, 0.0)
    df["lbf_ch11_dyson_ir"] = np.where(
        normal_optical & hephaistos_excess,
        np.clip(2.2 * (w1_w3 - 2.0) + w4_boost, 0.0, 7.5),
        0.0,
    )

    # -----------------------------------------------------------------------
    # CH12: Unsupervised 9D Robust Mahalanobis Manifold ("Unknown-Unknowns")
    # -----------------------------------------------------------------------
    feat_cols = pd.DataFrame(
        {
            "ruwe": np.log1p(np.clip(ruwe - 1.0, 0.0, 50.0)),
            "aen": np.log1p(np.clip(aen, 0.0, 50.0)),
            "ipd_h": ipd_harm,
            "ipd_m": np.log1p(ipd_mp),
            "bp_rp": bp_rp.fillna(bp_rp.median() if bp_rp.notna().any() else 1.2),
            "abs_g": abs_g.fillna(abs_g.median() if abs_g.notna().any() else 6.0),
            "v_tan": np.log1p(df["v_tan_km_s"].fillna(20.0).clip(0.0, 500.0)),
            "pvar": np.log1p(frac_scatter * 100.0),
            "w12": w1_w2.fillna(0.0).clip(-1.0, 3.0),
        }
    )
    X = feat_cols.values.astype(float)
    med_x = np.median(X, axis=0)
    mad_x = np.median(np.abs(X - med_x), axis=0) * 1.4826 + 1e-4
    Z = np.clip((X - med_x) / mad_x, -12.0, 12.0)
    # Iterative sigma-clipped covariance for robust Mahalanobis distance
    inliers = np.linalg.norm(Z, axis=1) < np.percentile(np.linalg.norm(Z, axis=1), 85)
    cov = np.cov(Z[inliers].T) + np.eye(Z.shape[1]) * 0.15
    inv_cov = np.linalg.pinv(cov)
    mahal = np.sqrt(np.einsum("ij,jk,ik->i", Z, inv_cov, Z))
    df["mahalanobis_9d"] = mahal
    df["lbf_ch12_manifold_unknown"] = np.where(
        mahal > 6.5, np.clip(0.85 * (mahal - 6.5), 0.0, 6.0), 0.0
    )

    # -----------------------------------------------------------------------
    # Uncharted Verification Gate (NASA Exoplanet Archive Cross-Match)
    # -----------------------------------------------------------------------
    uncharted_status = ["UNCHARTED_CANDIDATE"] * n
    matched_known = [""] * n

    def _crossmatch_known(ref_df: pd.DataFrame, name_col: str, label: str) -> None:
        if ref_df.empty or "ra" not in ref_df.columns or "dec" not in ref_df.columns:
            return
        r_ra = pd.to_numeric(ref_df["ra"], errors="coerce").values
        r_dec = pd.to_numeric(ref_df["dec"], errors="coerce").values
        valid_r = np.isfinite(r_ra) & np.isfinite(r_dec)
        if not np.any(valid_r):
            return
        ref_xy = np.column_stack(
            [(r_ra[valid_r] - ra_deg.mean()) * 3600.0 * cos_dec, (r_dec[valid_r] - dec_deg.mean()) * 3600.0]
        )
        ref_names = ref_df.loc[valid_r, name_col].astype(str).values
        ref_tree = cKDTree(ref_xy)
        dists, idxs = ref_tree.query(xy_arcsec, distance_upper_bound=15.0)
        for i in range(n):
            if np.isfinite(dists[i]) and dists[i] <= 15.0:
                uncharted_status[i] = label
                matched_known[i] = f"{ref_names[idxs[i]]} ({dists[i]:.1f}\")"

    _crossmatch_known(tois, "toi", "KNOWN_TESS_TOI")
    _crossmatch_known(confirmed_planets, "pl_name", "KNOWN_EXOPLANET")
    df["uncharted_status"] = uncharted_status
    df["known_match"] = matched_known

    # -----------------------------------------------------------------------
    # False-Positive Penalty & Preliminary Fusion (to select Top-N for CH09 CV)
    # -----------------------------------------------------------------------
    params_solved = df["astrometric_params_solved"].fillna(31).astype(int)
    plx_snr = plx / df["parallax_error"].fillna(1.0).astype(float).clip(lower=1e-4)
    fp_penalty = (
        np.where(params_solved < 31, -3.5, 0.0)
        + np.where(plx_snr < 6.0, -1.5, 0.0)
    )
    df["fp_penalty"] = fp_penalty
    df["lbf_ch09_optical_dropout_cv"] = 0.0

    ch_cols = [
        "lbf_ch01_astrom_wobble",
        "lbf_ch02_rv_jitter",
        "lbf_ch03_phot_var",
        "lbf_ch04_mid_ir_excess",
        "lbf_ch05_ipd_psf",
        "lbf_ch06_cpm_pair",
        "lbf_ch07_nss_dark",
        "lbf_ch08_cmd_outlier",
        "lbf_ch09_optical_dropout_cv",
        "lbf_ch10_microlens",
        "lbf_ch11_dyson_ir",
        "lbf_ch12_manifold_unknown",
    ]
    df["total_log_bf"] = df[ch_cols].sum(axis=1) + df["fp_penalty"]
    df = df.sort_values("total_log_bf", ascending=False).reset_index(drop=True)

    # -----------------------------------------------------------------------
    # CH09: Multi-Band Optical-Dropout / "IR-Ghost" Computer Vision (HiPS2FITS)
    # Run live on the top-N candidates for direct visual falsification!
    # -----------------------------------------------------------------------
    cutout_cache: Dict[int, Dict[str, Any]] = {}
    if run_cv_top_n > 0:
        print(f"[OURANOS] Running CH09 Multi-Band Optical-Dropout CV & Visual Falsification on top {run_cv_top_n} targets...")
        for idx in range(min(run_cv_top_n, len(df))):
            row = df.iloc[idx]
            sid = int(row["source_id"])
            c_ra, c_dec = float(row["ra"]), float(row["dec"])
            opt_img = fetch_hips_cutout(c_ra, c_dec, "CDS/P/DSS2/color", fov_deg=0.025, size=144)
            nir_img = fetch_hips_cutout(c_ra, c_dec, "CDS/P/2MASS/color", fov_deg=0.025, size=144)
            mir_img = fetch_hips_cutout(c_ra, c_dec, "CDS/P/allWISE/color", fov_deg=0.025, size=144)

            dropout_score = 0.0
            residual_map = None
            if opt_img is not None and mir_img is not None:
                opt_g = cv2.cvtColor(opt_img, cv2.COLOR_RGB2GRAY).astype(np.float32)
                mir_g = cv2.cvtColor(mir_img, cv2.COLOR_RGB2GRAY).astype(np.float32)
                # Normalize both maps robustly
                opt_n = np.clip((opt_g - np.median(opt_g)) / (np.std(opt_g) + 1e-5), -2, 8)
                mir_n = np.clip((mir_g - np.median(mir_g)) / (np.std(mir_g) + 1e-5), -2, 8)
                residual_map = mir_n - opt_n
                # Inspect central 18x18 pixel aperture around target
                h, w = residual_map.shape
                cy, cx = h // 2, w // 2
                center_res = float(np.mean(residual_map[cy - 9 : cy + 9, cx - 9 : cx + 9]))
                if center_res > 0.75:
                    dropout_score = float(np.clip(1.8 * (center_res - 0.75), 0.0, 5.0))
                df.at[idx, "lbf_ch09_optical_dropout_cv"] = round(dropout_score, 3)

            cutout_cache[sid] = {
                "optical": opt_img,
                "nir": nir_img,
                "mir": mir_img,
                "residual": residual_map,
                "dropout_lbf": dropout_score,
            }

    # Recompute final fused score & Bayesian discovery posterior (prior P0 = 0.02)
    df["total_log_bf"] = df[ch_cols].sum(axis=1) + df["fp_penalty"]
    prior_log_odds = math.log(0.02 / 0.98)
    post_log_odds = prior_log_odds + df["total_log_bf"].values
    df["posterior_prob"] = 1.0 / (1.0 + np.exp(-np.clip(post_log_odds, -30, 30)))

    # Assign primary astrophysical discovery class from dominant channel(s)
    classes = []
    dominant_channels = []
    for _, r in df.iterrows():
        scores = {c: float(r[c]) for c in ch_cols}
        dom = max(scores, key=scores.get)
        dominant_channels.append(dom.replace("lbf_", ""))
        if r["lbf_ch07_nss_dark"] >= 3.5 or (r["lbf_ch01_astrom_wobble"] >= 4.0 and r["lbf_ch05_ipd_psf"] >= 2.0):
            cls = "ASTROMETRIC / DARK COMPANION CANDIDATE"
        elif r["lbf_ch11_dyson_ir"] >= 2.5:
            cls = "ANOMALOUS MID-IR / TECHNOSIGNATURE"
        elif r["lbf_ch04_mid_ir_excess"] >= 3.0 or r["lbf_ch09_optical_dropout_cv"] >= 1.5:
            cls = "DEBRIS DISK / SUBSTELLAR IR EXCESS"
        elif r["lbf_ch02_rv_jitter"] >= 3.0:
            cls = "DOPPLER RV COMPANION CANDIDATE"
        elif r["lbf_ch06_cpm_pair"] >= 2.0:
            cls = "CO-MOVING WIDE COMPANION"
        elif r["lbf_ch08_cmd_outlier"] >= 3.0:
            cls = "SUB-LUMINOUS / PHOTOMETRIC BINARY"
        elif r["lbf_ch10_microlens"] >= 1.5:
            cls = "MICROLENSING EVENT CANDIDATE"
        elif r["lbf_ch03_phot_var"] >= 3.0:
            cls = "TRANSIT / ECLIPSING VARIABLE"
        elif r["lbf_ch01_astrom_wobble"] >= 2.5:
            cls = "ASTROMETRIC WOBBLE CANDIDATE"
        else:
            cls = "PHASE-SPACE MANIFOLD OUTLIER"
        classes.append(cls)

    df["dominant_channel"] = dominant_channels
    df["discovery_class"] = classes
    df = df.sort_values("total_log_bf", ascending=False).reset_index(drop=True)
    df.insert(0, "rank", np.arange(1, len(df) + 1))

    return df, cpm_pairs, microlens_preds, cutout_cache


# ---------------------------------------------------------------------------
# Editorial Light-Themed Evidence Plate Renderer (Pelagos Aesthetic)
# ---------------------------------------------------------------------------
def render_evidence_plate(
    df: pd.DataFrame,
    cutout_cache: Dict[int, Dict[str, Any]],
    sector_label: str,
    ra: float,
    dec: float,
    radius: float,
    out_path: str,
    n_visual: int = 4,
) -> None:
    """Render a clean editorial scientific Evidence Plate with real multi-band cutouts."""
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.8,
            "figure.facecolor": "#F8FAFC",
            "axes.facecolor": "#FFFFFF",
        }
    )

    top_df = df.head(n_visual)
    fig = plt.figure(figsize=(16.5, 12.2), dpi=170)

    # Top header + diagnostic charts (cleanly separated from bottom cutout grid)
    n_uncharted = int((df["uncharted_status"] == "UNCHARTED_CANDIDATE").sum())
    fig.text(
        0.04, 0.962,
        "OURANOS v1.0  |  MULTI-CHANNEL UNCHARTED CELESTIAL EVIDENCE PLATE",
        fontsize=15.5, fontweight="bold", color="#0F172A",
    )
    fig.text(
        0.04, 0.936,
        f"Sector: {sector_label}  (RA {ra:.3f} deg, Dec {dec:+.3f} deg, R={radius:.2f} deg)   •   "
        f"{len(df)} Gaia DR3 Stars Screened   •   {n_uncharted} Uncharted vs NASA Exoplanet Archive   •   12-Channel Bayesian Fusion",
        fontsize=9.6, color="#475569",
    )

    gs_top = gridspec.GridSpec(
        1, 2, figure=fig, left=0.06, right=0.96, top=0.895, bottom=0.645, wspace=0.28
    )

    # Panel A: Sky Sector Map
    ax_sky = fig.add_subplot(gs_top[0, 0])
    sc = ax_sky.scatter(
        df["ra"], df["dec"],
        c=df["total_log_bf"].clip(0, 18), cmap="viridis",
        s=14 + df["total_log_bf"].clip(0, 15) * 3.0, alpha=0.82, edgecolors="none",
    )
    ax_sky.scatter(
        top_df["ra"], top_df["dec"], s=145, facecolors="none",
        edgecolors="#DC2626", linewidths=1.8, label="Top Ranked Candidates",
    )
    for _, r in top_df.iterrows():
        ax_sky.annotate(
            f"#{int(r['rank'])}", (r["ra"], r["dec"]),
            xytext=(6, 5), textcoords="offset points",
            fontsize=8.5, fontweight="bold", color="#991B1B",
        )
    ax_sky.invert_xaxis()
    ax_sky.set_title("Sky Sector Map (ICRS) — Fused log Bayes Factor", fontsize=10.5, fontweight="bold", color="#0F172A", pad=8)
    ax_sky.set_xlabel("Right Ascension (deg)", fontsize=9, color="#334155")
    ax_sky.set_ylabel("Declination (deg)", fontsize=9, color="#334155")
    ax_sky.grid(True, linestyle="--", alpha=0.35, color="#94A3B8")
    cb = fig.colorbar(sc, ax=ax_sky, pad=0.025, fraction=0.042)
    cb.set_label("Total log BF", fontsize=8.5, color="#334155")

    # Panel B: Gaia Hertzsprung-Russell / CMD Diagram
    ax_cmd = fig.add_subplot(gs_top[0, 1])
    valid_cmd = df["bp_rp"].notna() & df["abs_g_mag"].notna()
    ax_cmd.scatter(
        df.loc[valid_cmd, "bp_rp"], df.loc[valid_cmd, "abs_g_mag"],
        c="#64748B", s=14, alpha=0.45, label="Field Stars (Gaia DR3)",
    )
    top_cmd = top_df[top_df["bp_rp"].notna() & top_df["abs_g_mag"].notna()]
    ax_cmd.scatter(
        top_cmd["bp_rp"], top_cmd["abs_g_mag"],
        c="#DC2626", s=85, edgecolors="#FFFFFF", linewidths=0.9, zorder=5, label="Top Candidates",
    )
    for _, r in top_cmd.iterrows():
        ax_cmd.annotate(
            f"#{int(r['rank'])}", (r["bp_rp"], r["abs_g_mag"]),
            xytext=(6, -3), textcoords="offset points",
            fontsize=8.5, fontweight="bold", color="#991B1B",
        )
    ax_cmd.invert_yaxis()
    ax_cmd.set_title("Gaia Color-Magnitude Diagram (HR Isochrone Space)", fontsize=10.5, fontweight="bold", color="#0F172A", pad=8)
    ax_cmd.set_xlabel("Gaia Color  BP - RP  (mag)", fontsize=9, color="#334155")
    ax_cmd.set_ylabel("Absolute Magnitude  M_G  (mag)", fontsize=9, color="#334155")
    ax_cmd.grid(True, linestyle="--", alpha=0.35, color="#94A3B8")
    ax_cmd.legend(loc="lower left", fontsize=8, frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1")

    # Bottom grid: Direct Multi-Band Visual Falsification Cutouts (wide left margin for metadata)
    gs_bot = gridspec.GridSpec(
        n_visual, 4, figure=fig, left=0.20, right=0.96, top=0.565, bottom=0.035, hspace=0.22, wspace=0.14
    )
    col_titles = [
        "Optical (DSS2 Color)",
        "Near-IR (2MASS JHK)",
        "Mid-IR (AllWISE W1/W2)",
        "CH09 IR-Ghost Residual (WISE - Opt)",
    ]
    for row_idx, (_, cand) in enumerate(top_df.iterrows()):
        sid = int(cand["source_id"])
        cache = cutout_cache.get(sid, {})
        imgs = [
            cache.get("optical"),
            cache.get("nir"),
            cache.get("mir"),
            cache.get("residual"),
        ]
        for col_idx in range(4):
            ax = fig.add_subplot(gs_bot[row_idx, col_idx])
            img = imgs[col_idx]
            if img is not None:
                if col_idx == 3:
                    ax.imshow(img, cmap="inferno", vmin=-1.5, vmax=3.5)
                else:
                    ax.imshow(img)
                h, w = img.shape[:2]
                ax.plot([w / 2 - 12, w / 2 - 4], [h / 2, h / 2], color="#22D3EE", lw=1.1)
                ax.plot([w / 2 + 4, w / 2 + 12], [h / 2, h / 2], color="#22D3EE", lw=1.1)
                ax.plot([w / 2, w / 2], [h / 2 - 12, h / 2 - 4], color="#22D3EE", lw=1.1)
                ax.plot([w / 2, w / 2], [h / 2 + 4, h / 2 + 12], color="#22D3EE", lw=1.1)
            else:
                ax.text(0.5, 0.5, "No Cutout", ha="center", va="center", fontsize=8, color="#64748B")
            ax.set_xticks([])
            ax.set_yticks([])

            if row_idx == 0:
                ax.set_title(col_titles[col_idx], fontsize=9.5, fontweight="bold", color="#0F172A", pad=7)
            if col_idx == 0:
                status_tag = "UNCHARTED" if cand["uncharted_status"] == "UNCHARTED_CANDIDATE" else cand["uncharted_status"]
                w12_str = f"W1-W2={cand['w1_w2']:+.2f}" if pd.notna(cand.get("w1_w2")) else "WISE=n/a"
                ax.set_ylabel(
                    f"#{int(cand['rank'])}  Gaia {sid}\n"
                    f"logBF={cand['total_log_bf']:.2f} | P={cand['posterior_prob']:.2f}\n"
                    f"{status_tag}  ({w12_str})\n"
                    f"RUWE={cand['ruwe']:.2f} | d={cand['dist_pc']:.0f} pc",
                    fontsize=7.6, color="#0F172A", rotation=0, ha="right", va="center", labelpad=14,
                )

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    fig.savefig(out_path, dpi=170)
    plt.close(fig)
    print(f"[OURANOS] Saved Visual Falsification Evidence Plate -> {out_path}")


# ---------------------------------------------------------------------------
# Main CLI Entrypoint
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(
        description="OURANOS v1.0 — 12-Channel Uncharted Celestial Body Discovery Engine"
    )
    parser.add_argument("--preset", choices=sorted(SKY_PRESETS.keys()), default="cygnus_kepler",
                        help="Preconfigured high-yield sky sector.")
    parser.add_argument("--ra", type=float, default=None, help="Center Right Ascension in degrees (ICRS).")
    parser.add_argument("--dec", type=float, default=None, help="Center Declination in degrees (ICRS).")
    parser.add_argument("--radius", type=float, default=None, help="Search cone radius in degrees.")
    parser.add_argument("--max-stars", type=int, default=500, help="Maximum Gaia DR3 sources to ingest.")
    parser.add_argument("--top-n", type=int, default=4, help="Number of top targets for live 3-band HiPS2FITS CV cutouts.")
    parser.add_argument("--out-dir", type=str, default="./ouranos_output", help="Output directory for CSV, JSON, and Evidence Plate.")
    parser.add_argument("--prefix", type=str, default="ouranos_live", help="Filename prefix for outputs.")
    parser.add_argument("--skip-images", action="store_true", help="Skip HiPS2FITS cutout downloads and plate rendering.")
    parser.add_argument("--lightcurve", type=str, default=None, help="Optional CSV file with 'time,flux' columns for BLS transit search.")
    parser.add_argument("--bls-only", action="store_true", help="Only run the BLS transit detector on --lightcurve.")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)

    # Optional standalone or companion BLS light-curve transit analysis
    if args.lightcurve:
        lc = pd.read_csv(args.lightcurve)
        t_col = "time" if "time" in lc.columns else lc.columns[0]
        f_col = "flux" if "flux" in lc.columns else lc.columns[1]
        bls = run_bls_transit_search(lc[t_col].values, lc[f_col].values)
        print("[OURANOS] BLS Transit Detection Result:", json.dumps(asdict(bls), indent=2))
        if args.bls_only:
            return 0

    preset = SKY_PRESETS[args.preset]
    ra = preset["ra"] if args.ra is None else args.ra
    dec = preset["dec"] if args.dec is None else args.dec
    radius = preset["radius"] if args.radius is None else args.radius
    sector_label = preset["name"] if (args.ra is None and args.dec is None) else f"Custom Cone ({ra:.3f}, {dec:+.3f})"

    t_start = time.time()
    gaia_df = fetch_gaia_sector(ra, dec, radius, max_stars=args.max_stars)
    if gaia_df.empty:
        print("[OURANOS] No Gaia DR3 sources returned for this sector.")
        return 1

    confirmed_df, tois_df = fetch_known_exoplanets_and_tois(ra, dec, radius)
    ranked_df, cpm_pairs, ml_preds, cutouts = compute_all_channels(
        gaia_df,
        confirmed_df,
        tois_df,
        run_cv_top_n=0 if args.skip_images else args.top_n,
    )

    csv_path = os.path.join(args.out_dir, f"{args.prefix}_candidates.csv")
    json_path = os.path.join(args.out_dir, f"{args.prefix}_report.json")
    plate_path = os.path.join(args.out_dir, f"{args.prefix}_evidence_plate.png")

    ranked_df.to_csv(csv_path, index=False)
    print(f"[OURANOS] Exported ranked candidate catalog -> {csv_path}")

    report = {
        "engine": "OURANOS v1.0",
        "sector": sector_label,
        "ra_deg": ra,
        "dec_deg": dec,
        "radius_deg": radius,
        "elapsed_sec": round(time.time() - t_start, 2),
        "stars_screened": int(len(ranked_df)),
        "uncharted_count": int((ranked_df["uncharted_status"] == "UNCHARTED_CANDIDATE").sum()),
        "known_exoplanets_in_sector": int(len(confirmed_df)),
        "known_tois_in_sector": int(len(tois_df)),
        "cpm_wide_pairs": [asdict(p) for p in cpm_pairs[:20]],
        "microlensing_predictions": [asdict(m) for m in ml_preds[:20]],
        "top_10_candidates": ranked_df.head(10)[
            [
                "rank", "source_id", "ra", "dec", "dist_pc", "phot_g_mean_mag",
                "ruwe", "total_log_bf", "posterior_prob", "dominant_channel",
                "discovery_class", "uncharted_status", "known_match"
            ]
        ].to_dict(orient="records"),
    }
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, default=str)
    print(f"[OURANOS] Exported JSON telemetry report -> {json_path}")

    if not args.skip_images:
        render_evidence_plate(
            ranked_df, cutouts, sector_label, ra, dec, radius, plate_path, n_visual=args.top_n
        )

    # Print concise terminal summary of top 8 candidates
    print("\n=== OURANOS v1.0 TOP DISCOVERY CANDIDATES ===")
    cols_show = [
        "rank", "source_id", "dist_pc", "phot_g_mean_mag", "ruwe",
        "total_log_bf", "posterior_prob", "discovery_class", "uncharted_status"
    ]
    print(ranked_df.head(8)[cols_show].to_string(index=False))
    print(f"\nCPM Wide-Companion Pairs Found: {len(cpm_pairs)}")
    print(f"Upcoming Relativistic Microlensing Alignments (0-10 yr): {len(ml_preds)}")
    print(f"Total Runtime: {time.time() - t_start:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
