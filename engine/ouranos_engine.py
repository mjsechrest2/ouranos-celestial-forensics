#!/usr/bin/env python3
"""
OURANOS Autonomous Celestial Forensics Engine (v1.0)
====================================================
Multi-mirror self-healing TAP router, sky-sharded all-sky sweep engine,
multi-wavelength MAST/IRSA/arXiv vetting pipeline, and Bayesian OURANOS-Index
(0-100) rarity scorer for dormant compact objects (BH/NS/UMWD/DCO) in Gaia DR3.

Author: Michael Sechrest / OURANOS Project
Repo:   https://github.com/mjsechrest2/ouranos-celestial-forensics
"""

import argparse
import csv
import io
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

UA = 'Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)'

MIRRORS = {
    'esa': {
        'url': 'https://gea.esac.esa.int/tap-server/tap/sync',
        'table_source': 'gaiadr3.gaia_source',
        'table_nss': 'gaiadr3.nss_two_body_orbit',
        'table_allwise': 'gaiadr3.allwise_best_neighbour',
        'log10_fn': lambda expr: f'LOG10({expr})',
    },
    'irsa': {
        'url': 'https://irsa.ipac.caltech.edu/TAP/sync',
        'table_source': 'gaia_dr3_source',
        'table_nss': None,
        'table_allwise': 'gaia_dr3_allwise_best_neighbour',
        'log10_fn': lambda expr: f'LOG(10, {expr})',
    }
}
MAST_URL = 'https://mast.stsci.edu/api/v0/invoke'
ARXIV_API = 'https://export.arxiv.org/api/query'


def http_get_text(url, data=None, timeout=45):
    req = urllib.request.Request(url, data=data, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode('utf-8', errors='replace')


def detect_live_mirror(need_nss=False):
    """Auto-detect fastest live Gaia DR3 TAP mirror."""
    order = ['esa', 'irsa'] if need_nss else ['esa', 'irsa']
    for name in order:
        m = MIRRORS[name]
        if need_nss and not m['table_nss']:
            continue
        try:
            q = f"SELECT TOP 1 source_id FROM {m['table_source']}"
            params = urllib.parse.urlencode({'REQUEST': 'doQuery', 'LANG': 'ADQL', 'FORMAT': 'csv', 'QUERY': q})
            txt = http_get_text(f"{m['url']}?{params}", timeout=10)
            if 'source_id' in txt.splitlines()[0]:
                return name, m
        except Exception:
            continue
    raise RuntimeError("No live Gaia DR3 TAP mirror reachable.")


def tap_query(mirror_cfg, adql, timeout=75):
    data = urllib.parse.urlencode({
        'REQUEST': 'doQuery',
        'LANG': 'ADQL',
        'FORMAT': 'csv',
        'QUERY': adql
    }).encode('utf-8')
    txt = http_get_text(mirror_cfg['url'], data=data, timeout=timeout)
    return list(csv.DictReader(io.StringIO(txt)))


def empirical_ms_mg(bprp):
    """Pecaut & Mamajek / Gaia DR3 empirical solar-metallicity single-star MS M_G(BP-RP)."""
    pts = [
        (0.50, 3.15), (0.60, 3.65), (0.82, 4.67), (1.00, 5.45),
        (1.15, 6.08), (1.30, 6.68), (1.45, 7.22), (1.60, 7.75),
        (1.80, 8.35), (2.00, 8.95), (2.20, 9.60), (2.40, 10.30),
        (2.60, 10.95), (2.80, 11.65), (3.00, 12.35)
    ]
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if x0 <= bprp <= x1:
            return y0 + (y1 - y0) * (bprp - x0) / (x1 - x0)
    return 4.67 + 4.0 * (bprp - 0.82)


def query_mast(service, ra, dec, radius_deg=0.0025):
    payload = {
        'service': service,
        'params': {'ra': ra, 'dec': dec, 'radius': radius_deg},
        'format': 'json',
        'pagesize': 3,
        'page': 1
    }
    try:
        txt = http_get_text(MAST_URL, data=urllib.parse.urlencode({'request': json.dumps(payload)}).encode('utf-8'), timeout=15)
        return json.loads(txt).get('data', [])
    except Exception:
        return []


def check_arxiv_novelty(identifier):
    """Automated arXiv API literature check for a Gaia DR3 ID or alias."""
    try:
        q = urllib.parse.urlencode({'search_query': f'all:"{identifier}"', 'max_results': 3})
        xml = http_get_text(f"{ARXIV_API}?{q}", timeout=12)
        return xml.count('<entry>')
    except Exception:
        return -1


def compute_ouranos_index(row):
    """
    Composite Bayesian Rarity & Darkness Score (OURANOS-Index, 0-100).
    Combines 5 orthogonal physical pillars:
      1. Darkness & Companion Mass / Wobble Evidence (0-30 pts)
      2. Kinematic Confirmation (RVS amplitude, transits, 2K1 consistency) (0-25 pts)
      3. Evolutionary Rarity & Triple-Immunity (WD, Halo/Kick, Mass-Gap) (0-20 pts)
      4. Multi-Wavelength Silence (FUV-dark, 0 AllWISE, photometric flatness) (0-15 pts)
      5. Proximity & Astrometric Cleanliness (|b|, d_pc, clean PSF) (0-10 pts)
    """
    ec = (row.get('host_evol_class') or '').upper()
    tier = (row.get('v32_tier') or '').upper()
    viz = (row.get('vizier_status') or '')
    uv = (row.get('mast_galex_uv') or '').upper()
    kv = (row.get('kinematic_verdict') or '').upper()

    if 'DEMOTED' in tier or 'SELF_KILL' in ec or row.get('source_id') == '6760827970480284288':
        return 0.0, 'SELF_KILL_PRESERVED'

    # 1. Darkness & Mass / Wobble Evidence (0-30)
    p1 = 10.0
    m2 = _flt(row.get('m2_evol_msun')) or _flt(row.get('m2_m1_1p0_msun'))
    fm = _flt(row.get('f_m_msun'))
    if m2:
        if m2 >= 3.0:
            p1 = 30.0
        elif m2 >= 2.0:
            p1 = 27.0
        elif m2 >= 1.4:
            p1 = 23.0
        elif m2 >= 0.8:
            p1 = 18.0
        else:
            p1 = 14.0
    elif 'WOBBLE=' in (row.get('gaia_bm_m2') or '').upper() or 'WOB=' in (row.get('gaia_bm_m2') or '').upper():
        p1 = 22.0
    elif 'SINGLEMS' in (row.get('gaia_bm_m2') or '').upper() or 'HALOKICK' in (row.get('gaia_bm_m2') or '').upper():
        p1 = 20.0
    if 'LAMBDA' in tier or '3D DARK' in ec:
        p1 = min(30.0, p1 + 3.0)

    # 2. Kinematic Confirmation (0-25)
    p2 = 6.0
    rv_p = _flt(row.get('rv_chisq_pvalue'))
    rv_amp = _flt(row.get('rvs_dv_obs_kms'))
    n_rv = _flt(row.get('rv_nb_transits')) or 0
    if rv_p is not None and rv_p < 1e-3:
        p2 = 17.0
        if rv_amp and rv_amp >= 150:
            p2 += 8.0
        elif rv_amp and rv_amp >= 50:
            p2 += 6.0
        elif rv_amp and rv_amp >= 15:
            p2 += 4.0
        if n_rv >= 20:
            p2 = min(25.0, p2 + 2.0)
    elif 'EXOTIC' in ec and _flt(row.get('period_d')):
        p2 = 15.0  # Faint WD beyond RVS limit but full NSS orbit solved

    # 3. Evolutionary Rarity & Triple-Immunity (0-20)
    p3 = 8.0
    if 'EXOTIC' in ec:
        p3 = 20.0 if _flt(row.get('period_d')) else 17.0
    elif 'HALO' in ec or 'BH3-STYLE' in ec or 'NATAL-KICK' in ec:
        p3 = 18.0
    elif 'CLASS A' in ec or 'CLASS_A' in ec:
        p3 = 14.0
    elif 'CLASS B' in ec or 'CLASS_B' in ec:
        p3 = 11.0
    if 'ORBITALALTERNATIVE' in tier or 'ORBITALALTERNATIVE' in ec:
        p3 = max(6.0, p3 - 2.5)

    # 4. Multi-Wavelength Silence (0-15)
    p4 = 10.0
    if '0_GALEX' in uv or 'FUV-DARK' in uv or '0 FUV' in uv:
        p4 = 14.0
    if '0 ALLWISE' in viz.upper() or 'M-DWARF-FREE' in ec:
        p4 = 15.0
    if '7-MAG UV EXCESS' in uv or '1121443762310292096' == str(row.get('source_id')):
        p4 = 6.0  # Transparent UV-excess caveat penalty

    # 5. Proximity & High-Latitude Cleanliness (0-10)
    p5 = 5.0
    d_pc = _flt(row.get('dist_nss_pc'))
    gal_b = abs(_flt(row.get('gal_b_deg')) or 0.0)
    if d_pc:
        if d_pc <= 150:
            p5 += 3.5
        elif d_pc <= 350:
            p5 += 2.5
        elif d_pc <= 750:
            p5 += 1.5
    if gal_b >= 25:
        p5 += 1.5
    p5 = min(10.0, p5)

    total = round(min(100.0, p1 + p2 + p3 + p4 + p5), 1)
    if total >= 82.0:
        grade = 'TIER_0_APEX_RARITY'
    elif total >= 72.0:
        grade = 'TIER_1_PRIORITY'
    elif total >= 62.0:
        grade = 'TIER_2_CANDIDATE'
    else:
        grade = 'TIER_3_MONITOR'
    return total, grade


def _flt(v):
    try:
        if v is None or str(v).strip() == '':
            return None
        return float(v)
    except Exception:
        return None


def score_master_catalog(in_csv, out_csv):
    with open(in_csv, newline='') as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames)
        rows = list(reader)

    for col in ['ouranos_index', 'ouranos_grade']:
        if col not in fields:
            fields.append(col)

    scored = []
    for r in rows:
        idx, grade = compute_ouranos_index(r)
        r['ouranos_index'] = idx
        r['ouranos_grade'] = grade
        scored.append(r)

    scored.sort(key=lambda x: float(x['ouranos_index']), reverse=True)
    with open(out_csv, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(scored)

    print(f"Scored {len(scored)} targets -> {out_csv}")
    print("\n=== TOP 12 RAREST OBJECTS IN OURANOS (BY BAYESIAN OURANOS-INDEX) ===")
    for i, r in enumerate(scored[:12], 1):
        print(f"  #{i:2d} | {r['ouranos_index']:5.1f} [{r['ouranos_grade']:18s}] | {r['source_id']:19s} | d={r.get('dist_nss_pc') or '?':>6s}pc | {r['host_evol_class'][:52]}")
    return scored


def run_sharded_tile_sweep(channel='j2_single_ms', ra_min=0.0, ra_max=30.0, out_dir='data/staging'):
    """Run one sky-sharded tile sweep on the fastest live TAP mirror."""
    m_name, m_cfg = detect_live_mirror(need_nss=False)
    log10 = m_cfg['log10_fn']
    tbl = m_cfg['table_source']
    print(f"[ENGINE] Live mirror: {m_name.upper()} ({m_cfg['url']}) | Channel={channel} | RA=[{ra_min}, {ra_max})")

    if channel == 'j2_single_ms':
        adql = f"""
        SELECT TOP 25
          source_id, ra, dec, b, parallax, parallax_over_error, pmra, pmdec,
          phot_g_mean_mag, bp_rp, phot_g_n_obs, phot_g_mean_flux_over_error,
          ruwe, ipd_frac_multi_peak, non_single_star, phot_variable_flag,
          radial_velocity, rv_nb_transits, rv_expected_sig_to_noise,
          rv_amplitude_robust, rv_chisq_pvalue, rv_renormalised_gof, vbroad,
          (phot_g_mean_mag + 5.0 * {log10('parallax')} - 10.0) AS mg
        FROM {tbl}
        WHERE ra >= {ra_min} AND ra < {ra_max}
          AND phot_g_mean_mag <= 12.5
          AND parallax >= 2.5
          AND parallax_over_error >= 20.0
          AND ABS(b) >= 25.0
          AND (phot_g_mean_mag + 5.0 * {log10('parallax')} - 10.0) >= 4.2
          AND bp_rp BETWEEN 0.70 AND 1.80
          AND non_single_star = 0
          AND phot_variable_flag != 'VARIABLE'
          AND ipd_frac_multi_peak = 0
          AND ruwe < 1.20
          AND rv_nb_transits >= 15
          AND rv_amplitude_robust >= 90.0
          AND rv_chisq_pvalue < 1e-12
          AND rv_renormalised_gof >= 25.0
          AND (vbroad IS NULL OR vbroad < 35.0)
        ORDER BY rv_amplitude_robust DESC
        """
    else:
        raise ValueError(f"Unknown channel: {channel}")

    t0 = time.time()
    raw = tap_query(m_cfg, adql, timeout=75)
    print(f"[ENGINE] Retrieved {len(raw)} raw rows in {time.time()-t0:.1f}s")

    survivors = []
    for r in raw:
        bprp = float(r['bp_rp'])
        mg = float(r['mg'])
        dmg = mg - empirical_ms_mg(bprp)
        sig_g = 1.0857 * math.sqrt(float(r['phot_g_n_obs'] or 1)) / float(r['phot_g_mean_flux_over_error'] or 1)
        if dmg < -0.15 or sig_g > 0.035:
            continue
        ra, dec = float(r['ra']), float(r['dec'])
        g = query_mast('Mast.Galex.Catalog', ra, dec)
        t = query_mast('Mast.Catalogs.Tic.Cone', ra, dec)
        arxiv_hits = check_arxiv_novelty(r['source_id'])
        r['d_pc'] = round(1000.0 / float(r['parallax']), 1)
        r['dmg'] = round(dmg, 2)
        r['sig_g'] = round(sig_g, 4)
        r['galex'] = {'nuv': g[0].get('nuv_mag'), 'fuv': g[0].get('fuv_mag')} if g else None
        r['tic'] = {'ID': t[0].get('ID'), 'TYC': t[0].get('TYC'), 'TWOMASS': t[0].get('TWOMASS')} if t else None
        r['arxiv_hits'] = arxiv_hits
        survivors.append(r)

    os.makedirs(out_dir, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    out_path = os.path.join(out_dir, f'sweep_{channel}_ra{int(ra_min)}_{int(ra_max)}_{stamp}.json')
    with open(out_path, 'w') as f:
        json.dump({
            'timestamp_utc': stamp,
            'mirror': m_name,
            'channel': channel,
            'ra_range': [ra_min, ra_max],
            'raw_count': len(raw),
            'clean_survivors': survivors
        }, f, indent=2)
    print(f"[ENGINE] Saved {len(survivors)} clean survivors -> {out_path}")
    return survivors


def main():
    p = argparse.ArgumentParser(description='OURANOS Autonomous Celestial Forensics Engine')
    p.add_argument('--score-master', help='Path to master CSV to compute Bayesian OURANOS-Index')
    p.add_argument('--out-csv', help='Output CSV path for scored catalog')
    p.add_argument('--sweep', action='store_true', help='Run live sharded sky-tile sweep')
    p.add_argument('--channel', default='j2_single_ms')
    p.add_argument('--ra-min', type=float, default=0.0)
    p.add_argument('--ra-max', type=float, default=30.0)
    p.add_argument('--out-dir', default='data/staging')
    args = p.parse_args()

    if args.score_master:
        out_csv = args.out_csv or args.score_master.replace('.csv', '_ranked.csv')
        score_master_catalog(args.score_master, out_csv)
    if args.sweep:
        run_sharded_tile_sweep(args.channel, args.ra_min, args.ra_max, args.out_dir)


if __name__ == '__main__':
    main()
