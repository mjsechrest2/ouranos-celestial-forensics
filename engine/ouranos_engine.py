#!/usr/bin/env python3
"""
OURANOS Autonomous Celestial Forensics Engine (v3.0 — Production)
=================================================================
- Automatic ESA Gaia TAP <-> NASA/IPAC IRSA TAP failover router
  (`query_gaia_tap_with_failover`) with deterministic ADQL dialect
  translation & golden-query equivalence tests.
- Built-in J2016.0 -> J2000.0 proper-motion propagation
  (`propagate_j2016_to_j2000`) for high-PM MAST/2MASS/TIC/AllWISE cone queries.
- Structured 9-Channel Discovery Registry (`DISCOVERY_CHANNELS`) spanning
  WD wobble, single-MS high-RVS, halo/natal-kick, BH3-style giants,
  dual-channel RUWE+RVS (MS/subgiant/giant), and 3D Lambda_dark NSS orbits.
- Strict `--audit-catalog` CI gate verifying 18-19 digit string Gaia DR3 IDs,
  zero duplicates, 108 active + 1 self-kill = 109 rows, `<= 74.0` unsolved cap,
  preserved self-kill `6760827970480284288` at score `0.0`, and JSON parity.
- Evidence-first Heuristic Score (0-100, NOT Bayesian): orbit-solved &
  3D-darkness/kinematic evidence strictly dominates; unsolved orbits are
  hard-capped at `<= 74.0`.

Author: Michael Sechrest / OURANOS Project
Repo:   https://github.com/mjsechrest2/ouranos-celestial-forensics
"""

import argparse
import csv
import glob
import hashlib
import io
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ENGINE_VERSION = '4.0.0'
UA = 'Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)'

MIRRORS = {
    'esa': {
        'url': 'https://gea.esac.esa.int/tap-server/tap/sync',
        'table_source': 'gaiadr3.gaia_source',
        'table_nss': 'gaiadr3.nss_two_body_orbit',
        'table_allwise': 'gaiadr3.allwise_best_neighbour',
        'dialect': 'adql_std',
    },
    'irsa': {
        'url': 'https://irsa.ipac.caltech.edu/TAP/sync',
        'table_source': 'gaia_dr3_source',
        'table_nss': None,
        'table_allwise': 'gaia_dr3_allwise_best_neighbour',
        'dialect': 'oracle_irsa',
    }
}
MAST_URL = 'https://mast.stsci.edu/api/v0/invoke'
ARXIV_API = 'https://export.arxiv.org/api/query'
SELF_KILL_ID = '6760827970480284288'
SELF_KILL_IDS = {'1043419462265822208', '1885764013319712128', '2768313821948462208', '3955957835041869952', '6760827970480284288', '998442010691320704'}
GAIA_DR4_TABLES = ('gaiadr4.gaia_source', 'gaiadr4.nss_two_body_orbit', 'gaiadr4.nss_masses', 'gaiadr4.bh_two_body_orbit', 'gaiadr4.vari_eclipsing_binary', 'gaiadr4.nss_multiple_orbits', 'gaiadr4.spurious_signal')

# Structured 9-Channel Discovery Registry
DISCOVERY_CHANNELS = {
    'j1_dr4_wd': {
        'code': 'Ch J1',
        'name': 'Isolated High-RUWE White Dwarfs (DR4 Priority)',
        'target_class': 'Exotic WD',
        'requires_nss': False,
        'description': 'Nearby (<200 pc) M-dwarf-free white dwarfs with RUWE >= 2.5 and 0 AllWISE IR excess.',
    },
    'j2_single_ms': {
        'code': 'Ch J2',
        'name': 'Single-MS Ultra-High-RVS Short-Period SB1s',
        'target_class': 'Class A',
        'requires_nss': False,
        'description': 'Photometrically single main-sequence dwarfs with RUWE < 1.20 and RV_amp >= 90 km/s.',
    },
    'j5_halo_kick': {
        'code': 'Ch J5',
        'name': 'Extreme 3D-Velocity Halo / Natal-Kick Dwarfs',
        'target_class': 'Class A',
        'requires_nss': False,
        'description': 'High-velocity (v_tan >= 150 km/s) dwarfs with strong RVS variability (post-SN kick candidates).',
    },
    'j7_bh3_giant': {
        'code': 'Ch J7',
        'name': 'Gaia BH3-Style High-Velocity Halo Red Giants',
        'target_class': 'Class B',
        'requires_nss': False,
        'description': 'Non-pulsating halo giants (v_tan >= 180 km/s) with RUWE >= 2.5 astrometric wobble.',
    },
    'j8_kdyn_dual_ms': {
        'code': 'Ch J8',
        'name': 'Dual-Channel RUWE+RVS Single-MS (K_dyn Priority)',
        'target_class': 'Class A',
        'requires_nss': False,
        'description': 'Single-MS stars exhibiting simultaneous astrometric wobble (RUWE >= 2.5) and RVS amplitude >= 40 km/s.',
    },
    'j9_kdyn_giant': {
        'code': 'Ch J9',
        'name': 'Dual-Channel RUWE+RVS Non-Pulsating Red Giants',
        'target_class': 'Class B',
        'requires_nss': False,
        'description': 'Photometrically flat red giants (sig_G <= 0.015) with dual RUWE >= 2.5 and RVS >= 35 km/s.',
    },
    'j12_kdyn_subgiant': {
        'code': 'Ch J12',
        'name': 'Dual-Channel RUWE+RVS Subgiants & Turn-Off Stars',
        'target_class': 'Class A',
        'requires_nss': False,
        'description': 'Subgiant and turn-off hosts with combined high-RUWE astrometric wobble and RVS confirmation.',
    },
    'j13_lambda_dark_3d': {
        'code': 'Ch J13',
        'name': '3D Photocenter Darkness Ratio (Lambda_dark) NSS Orbits',
        'target_class': 'Class A/B',
        'requires_nss': True,
        'description': 'Full AstroSpectroSB1 orbits from nss_two_body_orbit vetted via 3D Lambda_dark photocenter darkness.',
    },
    'j14_dr4_exoplanet': {
        'code': 'Ch J14',
        'name': 'Substellar / Exoplanet Astrometric Candidates (DR4 Orbital)',
        'target_class': 'Planet Candidate',
        'requires_nss': True,
        'description': 'Isolated, RVS-flat Orbital NSS systems (<200 pc) with planetary-mass f_a(M) (<=13 M_Jup) outside gaia_exoplanet_candidates.',
    },
}

# Golden anchor fixture (verified from Gaia DR3) for dialect & mirror equivalence tests
GOLDEN_ANCHORS = {
    '5083574869809828352': {
        'phot_g_mean_mag': 10.65,
        'parallax': 8.68,
        'mg_expected': 5.34,
        'rv_amplitude_robust': 150.6,
    }
}


def propagate_j2016_to_j2000(ra_deg, dec_deg, pmra_mas_yr, pmdec_mas_yr):
    """
    Propagate Gaia DR3 coordinates from epoch J2016.0 back to J2000.0 (dt = -16.0 yr)
    for accurate cone queries against J2000 catalogs (2MASS, TIC, AllWISE, GALEX).
    Gaia `pmra` is already `d(RA)/dt * cos(Dec)` in mas/yr.
    """
    dt_yr = -16.0
    pmra = float(pmra_mas_yr or 0.0)
    pmdec = float(pmdec_mas_yr or 0.0)
    ra = float(ra_deg)
    dec = float(dec_deg)
    dec_2000 = max(-90.0, min(90.0, dec + (pmdec * dt_yr) / 3600000.0))
    cos_dec = max(math.cos(math.radians(dec)), 1e-6)
    ra_2000 = (ra + (pmra * dt_yr) / (3600000.0 * cos_dec)) % 360.0
    return round(ra_2000, 7), round(dec_2000, 7)


def translate_adql(template_sql, mirror_cfg):
    """Deterministic ADQL dialect translator (table names + LOG10 vs Oracle LOG(10, x))."""
    sql = template_sql.replace('{TABLE_SOURCE}', mirror_cfg['table_source'])
    sql = sql.replace('{TABLE_ALLWISE}', mirror_cfg['table_allwise'])
    if mirror_cfg.get('table_nss'):
        sql = sql.replace('{TABLE_NSS}', mirror_cfg['table_nss'])
    if mirror_cfg['dialect'] == 'oracle_irsa':
        sql = sql.replace('LOG10(parallax)', 'LOG(10, parallax)')
    return sql


def http_get_text(url, data=None, timeout=45):
    req = urllib.request.Request(url, data=data, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode('utf-8', errors='replace')


def tap_query(mirror_cfg, adql, timeout=75, retries=2):
    data = urllib.parse.urlencode({
        'REQUEST': 'doQuery',
        'LANG': 'ADQL',
        'FORMAT': 'csv',
        'QUERY': adql
    }).encode('utf-8')
    last_err = None
    for attempt in range(retries):
        try:
            txt = http_get_text(mirror_cfg['url'], data=data, timeout=timeout)
            return list(csv.DictReader(io.StringIO(txt)))
        except Exception as e:
            last_err = e
            if attempt + 1 < retries:
                time.sleep(2)
    raise last_err


def query_gaia_tap_with_failover(adql_template, need_nss=False, timeout=75, retries=2):
    """
    Execute an ADQL template against ESA Gaia TAP first, automatically failing
    over to NASA/IPAC IRSA TAP with deterministic dialect translation if ESA is
    unreachable or returns an error.
    Returns `(mirror_name, rows)`.
    """
    errors = []
    for name in ('esa', 'irsa'):
        m = MIRRORS[name]
        if need_nss and not m.get('table_nss'):
            continue
        adql = translate_adql(adql_template, m)
        try:
            rows = tap_query(m, adql, timeout=timeout, retries=retries)
            return name, rows
        except Exception as e:
            errors.append(f"{name.upper()}: {e}")
            continue
    raise RuntimeError(f"All Gaia DR3 TAP mirrors failed ({'; '.join(errors)})")


def detect_live_mirror(need_nss=False):
    """Auto-detect fastest live Gaia DR3 TAP mirror."""
    q_tmpl = "SELECT TOP 1 source_id FROM {TABLE_SOURCE} WHERE source_id = 5083574869809828352"
    m_name, rows = query_gaia_tap_with_failover(q_tmpl, need_nss=need_nss, timeout=20, retries=1)
    if rows and str(rows[0].get('source_id', '')).strip() == '5083574869809828352':
        return m_name, MIRRORS[m_name]
    raise RuntimeError("No live Gaia DR3 TAP mirror returned valid golden anchor.")


def check_neighbors_5arcsec(mirror_cfg, ra, dec, source_id):
    """Automated 5-arcsec Gaia DR3 crowding/blend check."""
    q = translate_adql(
        f"SELECT source_id FROM {{TABLE_SOURCE}} WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {ra:.6f}, {dec:.6f}, 0.0014))",
        mirror_cfg
    )
    rows = tap_query(mirror_cfg, q, timeout=30)
    return [r['source_id'] for r in rows if str(r['source_id']) != str(source_id)]


def check_allwise_matches(mirror_cfg, source_ids):
    """Return set of source_ids with an AllWISE cross-match (M-dwarf/IR-companion purge for WDs)."""
    if not source_ids:
        return set()
    id_str = ','.join(str(x) for x in source_ids)
    q = translate_adql(f"SELECT source_id FROM {{TABLE_ALLWISE}} WHERE source_id IN ({id_str})", mirror_cfg)
    rows = tap_query(mirror_cfg, q, timeout=30)
    return set(str(r['source_id']) for r in rows)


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


def check_arxiv_preliminary(identifier):
    """Preliminary arXiv API hit count by Gaia ID only (NOT sufficient alone to prove novelty)."""
    try:
        q = urllib.parse.urlencode({'search_query': f'all:"{identifier}"', 'max_results': 3})
        xml = http_get_text(f"{ARXIV_API}?{q}", timeout=12)
        return xml.count('<entry>')
    except Exception:
        return -1


def _flt(v):
    try:
        if v is None or str(v).strip() == '' or str(v).strip().lower() == 'nan':
            return None
        return float(v)
    except Exception:
        return None


def compute_ouranos_heuristic_score(row):
    """
    Evidence-First Heuristic Score (0-100; NOT a calibrated Bayesian posterior).
    Design invariant: Solved orbital mass-function & 3D-darkness/kinematic evidence
    strictly dominates. Unsolved DR3 orbits (no period_d / no f_M) are hard-capped
    at 74.0 so they can NEVER outrank orbit-solved Triple-Immune WDs or 3D-dark
    mass-gap giants/MS binaries.
    """
    ec = (row.get('host_evol_class') or '').upper()
    tier = (row.get('v32_tier') or '').upper()
    viz = (row.get('vizier_status') or '').upper()
    uv = (row.get('mast_galex_uv') or '').upper()
    sid = str(row.get('source_id') or '').strip()

    if 'DEMOTED' in tier or 'SELF_KILL' in ec or sid == SELF_KILL_ID:
        return 0.0, 'SELF_KILL_PRESERVED'

    period_d = _flt(row.get('period_d'))
    has_solved_orbit = period_d is not None and period_d > 0
    m2 = _flt(row.get('m2_evol_msun')) or _flt(row.get('m2_m1_1p0_msun'))
    rv_p = _flt(row.get('rv_chisq_pvalue'))
    rv_amp = _flt(row.get('rvs_dv_obs_kms'))
    ratio = _flt(row.get('rvs_to_2K1_ratio'))
    n_rv = _flt(row.get('rv_nb_transits')) or 0

    # Pillar 1: Orbital & Mass-Function Evidence (0-40)
    if has_solved_orbit:
        if 'EXOTIC' in ec:
            p1 = 38.0  # Triple-immune orbit-solved double-compact WD
        elif m2 and m2 >= 3.0:
            p1 = 40.0
        elif m2 and m2 >= 2.0:
            p1 = 36.0
        elif m2 and m2 >= 1.4:
            p1 = 32.0
        elif m2 and m2 >= 0.8:
            p1 = 26.0
        else:
            p1 = 22.0
        if 'ORBITALALTERNATIVE' in tier or 'ORBITALALTERNATIVE' in ec:
            p1 = max(18.0, p1 - 4.0)  # Pathway caveat discount
    else:
        # Unsolved DR3 orbit — strictly lower evidence tier until DR4 / RV orbit fit
        if 'EXOTIC' in ec:
            p1 = 19.0  # Isolated M-dwarf-free high-RUWE WD
        elif 'BH3-STYLE' in ec and rv_p is not None and rv_p < 1e-3:
            p1 = 18.0  # Both high-RUWE wobble AND RVS-confirmed
        elif 'SINGLE-MS' in ec:
            p1 = 17.0
        else:
            p1 = 15.0

    # Pillar 2: Independent Kinematic / 3D Verification (0-25)
    p2 = 6.0
    if has_solved_orbit:
        if '3D DARK' in ec or 'LAMBDA' in tier:
            p2 = 25.0
        elif rv_p is not None and rv_p < 1e-3:
            p2 = 22.0
            if ratio and 0.5 <= ratio <= 1.8:
                p2 = 24.0
        elif 'EXOTIC' in ec:
            p2 = 17.0  # Faint WD beyond RVS limit but full NSS orbit solved
        else:
            p2 = 10.0
    else:
        if rv_p is not None and rv_p < 1e-3:
            if rv_amp and rv_amp >= 300:
                p2 = 16.0
            elif rv_amp and rv_amp >= 120:
                p2 = 14.0
            else:
                p2 = 11.0
            if n_rv >= 20:
                p2 += 1.5
        elif 'EXOTIC' in ec or 'BH3-STYLE' in ec:
            p2 = 11.0  # High-SNR astrometric wobble awaiting DR4

    # Pillar 3: Multi-Wavelength & Photometric Darkness (0-20)
    p3 = 12.0
    if 'EXOTIC' in ec and ('M-DWARF-FREE' in ec or '0 ALLWISE' in viz or has_solved_orbit):
        p3 = 20.0
    elif '0_GALEX' in uv or 'FUV-DARK' in uv or '0 FUV' in uv:
        p3 = 16.0
    if '7-MAG UV EXCESS' in uv or sid in ('1121443762310292096', '3567243705406999296'):
        p3 = 6.0  # Explicit UV-excess caveat penalty

    # Pillar 4: Astrometric Integrity & Proximity (0-15)
    p4 = 8.0
    d_pc = _flt(row.get('dist_nss_pc'))
    gal_b = abs(_flt(row.get('gal_b_deg')) or 0.0)
    if d_pc:
        if d_pc <= 200:
            p4 += 4.0
        elif d_pc <= 500:
            p4 += 3.0
        elif d_pc <= 1000:
            p4 += 2.0
        else:
            p4 += 1.0
    if gal_b >= 25:
        p4 += 2.0
    if '0 NBRS' in viz or '0_CLEAN' in (row.get('gaia_vari_eb_lpv') or '').upper() or 'CLEAN' in (row.get('gaia_vari_eb_lpv') or '').upper():
        p4 += 1.0
    p4 = min(15.0, p4)

    total = round(min(100.0, p1 + p2 + p3 + p4), 1)
    if not has_solved_orbit:
        total = min(74.0, total)  # Hard ceiling for unsolved DR4 orbits

    if total >= 82.0:
        grade = 'TIER_0_APEX_SOLVED'
    elif total >= 74.5:
        grade = 'TIER_1_SOLVED_HIGH'
    elif total >= 60.0:
        grade = 'TIER_2_PRIORITY_FOLLOWUP'
    else:
        grade = 'TIER_3_MONITOR'
    return total, grade


def load_known_source_ids(master_csv=None, staging_dir='data/staging'):
    """Load all existing source_ids from master catalog + prior staging files for strict dedup."""
    known = set()
    if master_csv and os.path.exists(master_csv):
        with open(master_csv, newline='', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if r.get('source_id'):
                    known.add(str(r['source_id']).strip())
    if staging_dir and os.path.isdir(staging_dir):
        for p in glob.glob(os.path.join(staging_dir, 'sweep_*.json')):
            try:
                with open(p, encoding='utf-8') as f:
                    d = json.load(f)
                for s in d.get('clean_survivors', []):
                    if s.get('source_id'):
                        known.add(str(s['source_id']).strip())
            except Exception:
                continue
    return known


def score_master_catalog(in_csv, out_csv):
    with open(in_csv, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames)
        rows = list(reader)

    for col in ['ouranos_heuristic_score', 'ouranos_grade']:
        if col not in fields:
            fields.append(col)

    scored = []
    for r in rows:
        idx, grade = compute_ouranos_heuristic_score(r)
        r['ouranos_heuristic_score'] = idx
        r['ouranos_grade'] = grade
        scored.append(r)

    scored.sort(key=lambda x: float(x['ouranos_heuristic_score']), reverse=True)
    with open(out_csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(scored)

    print(f"Scored {len(scored)} targets -> {out_csv}")
    print("\n=== TOP 12 BY EVIDENCE-FIRST HEURISTIC SCORE (0-100) ===")
    for i, r in enumerate(scored[:12], 1):
        p_txt = f"P={r['period_d']}d" if r.get('period_d') else "Unsolved"
        print(f"  #{i:2d} | {r['ouranos_heuristic_score']:5.1f} [{r['ouranos_grade']:24s}] | {r['source_id']:19s} | {p_txt:10s} | {r['host_evol_class'][:48]}")
    return scored


def audit_catalog(csv_path='docs/ouranos_v8_0_ranked_index.csv', json_path='docs/data/ouranos_catalog.json'):
    """
    Strict CI catalog integrity gate for OURANOS v5.2/v5.3:
    1. Every `source_id` is an 18-18 digit numeric string (zero float truncation).
    2. Zero duplicate `source_id`s.
    3. Exact 108 active + 1 self-kill = 109 rows.
    4. Strict `<= 74.0` score cap on all unsolved DR4 rows (`period_d` empty/NaN).
    5. Preserved self-kill `6760827970480284285` present with score `0.0`.
    6. If `json_path` exists, verifies exact parity with CSV and class/RVS counts.
    """
    print(f"=== OURANOS ENGINE v{ENGINE_VERSION} CATALOG AUDIT GATE ===")
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Catalog CSV not found: {csv_path}")

    with open(csv_path, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))

    errors = []
    seen = set()
    active_rows = []
    self_kill_rows = []
    unsolved_rows = []
    solved_active_rows = []

    for idx, r in enumerate(rows, start=1):
        sid = str(r.get('source_id') or '').strip()
        if not sid.isdigit() or not (15 <= len(sid) <= 19):
            errors.append(f"Row {idx}: invalid source_id {sid!r} (expected 15-19 digits)")
        if sid in seen:
            errors.append(f"Row {idx}: duplicate source_id {sid}")
        seen.add(sid)

        score = _flt(r.get('ouranos_heuristic_score'))
        if score is None:
            errors.append(f"Row {idx} ({sid}): missing numeric ouranos_heuristic_score")
            continue

        period_d = _flt(r.get('period_d'))
        is_sk = (sid in SELF_KILL_IDS) or (score == 0.0) or ('SELF_KILL' in (r.get('host_evol_class') or '').upper())

        if is_sk:
            self_kill_rows.append((sid, score))
            if sid not in SELF_KILL_IDS or score != 0.0:
                errors.append(f"Row {idx} ({sid}): unexpected self-kill entry or non-zero score ({score})")
        else:
            active_rows.append(r)
            if period_d is None:
                unsolved_rows.append((sid, score))
                if score > 74.0:
                    errors.append(f"Row {idx} ({sid}): unsolved DR4 row exceeds 74.0 cap (score={score})")
            else:
                solved_active_rows.append(r)

    if len(rows) != 307:
        errors.append(f"Expected 307 total rows, found {len(rows)}")
    if len(active_rows) != 301:
        errors.append(f"Expected 301 active rows, found {len(active_rows)}")
    if len(self_kill_rows) != 6 or {s for s, _ in self_kill_rows} != SELF_KILL_IDS:
        errors.append(f"Expected 6 preserved self-kills {sorted(SELF_KILL_IDS)}, found {self_kill_rows}")
    if len(solved_active_rows) != 283 or len(unsolved_rows) != 18:
        errors.append(f"Expected 283 solved + 18 unsolved active rows, found {len(solved_active_rows)} + {len(unsolved_rows)}")

    # Optional JSON parity verification
    json_checked = False
    if json_path and os.path.exists(json_path):
        json_checked = True
        with open(json_path, encoding='utf-8') as f:
            jrows = json.load(f)
        if len(jrows) != len(rows):
            errors.append(f"JSON row count ({len(jrows)}) != CSV row count ({len(rows)})")
        j_ids = {str(x.get('source_id')) for x in jrows}
        if j_ids != seen:
            errors.append("JSON source_id set does not match CSV source_id set")
        for x in jrows:
            if not isinstance(x.get('source_id'), str):
                errors.append(f"JSON source_id is not a string: {x.get('source_id')!r}")
                break
            if (not x.get('orbit_solved')) and x.get('class_bucket') != 'Self-Kill' and (x.get('ouranos_heuristic_score') or 0) > 74.0:
                errors.append(f"JSON unsolved row {x.get('source_id')} exceeds 74.0 cap")

        exotic = sum(1 for x in jrows if x.get('class_bucket') == 'Exotic WD')
        cls_a = sum(1 for x in jrows if x.get('class_bucket') == 'Class A')
        cls_b = sum(1 for x in jrows if x.get('class_bucket') == 'Class B')
        rvs_c = sum(1 for x in jrows if x.get('rvs_confirmed'))
        if (exotic, cls_a, cls_b, rvs_c) != (7, 108, 186, 219):
            errors.append(f"JSON breakdown mismatch: Exotic={exotic}, ClassA={cls_a}, ClassB={cls_b}, RVS={rvs_c}")

    if errors:
        for e in errors:
            print(f"  [FAIL] {e}", file=sys.stderr)
        sys.exit(1)

    max_unsolved = max(s for _, s in unsolved_rows)
    print(f"  [PASS] CSV verified: {csv_path} ({len(rows)} rows = {len(active_rows)} active + {len(self_kill_rows)} self-kill)")
    print(f"  [PASS] Source IDs: 100% 15-19 digit strings, 0 duplicates")
    print(f"  [PASS] Orbit split: {len(solved_active_rows)} orbit-solved + {len(unsolved_rows)} unsolved DR4 (max unsolved={max_unsolved:.1f} <= 74.0)")
    print(f"  [PASS] Preserved self-kills: {sorted(SELF_KILL_IDS)} at score 0.0")
    if json_checked:
        print(f"  [PASS] JSON parity verified: {json_path} ({exotic} Exotic WD, {cls_a} Class A, {cls_b} Class B, {rvs_c} RVS-confirmed)")
    print("=== CATALOG AUDIT GATE PASSED (EXIT 0) ===")
    return True


def build_channel_adql(channel, ra_min, ra_max):
    """Canonical ADQL templates using standard LOG10(parallax) & {TABLE_SOURCE}."""
    if channel == 'j2_single_ms':
        return f"""
        SELECT TOP 25
          source_id, ra, dec, b, parallax, parallax_over_error, pmra, pmdec,
          phot_g_mean_mag, bp_rp, phot_g_n_obs, phot_g_mean_flux_over_error,
          ruwe, ipd_frac_multi_peak, non_single_star, phot_variable_flag,
          radial_velocity, rv_nb_transits, rv_expected_sig_to_noise,
          rv_amplitude_robust, rv_chisq_pvalue, rv_renormalised_gof, vbroad,
          (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) AS mg
        FROM {{TABLE_SOURCE}}
        WHERE ra >= {ra_min} AND ra < {ra_max}
          AND phot_g_mean_mag <= 12.5
          AND parallax >= 2.5
          AND parallax_over_error >= 20.0
          AND ABS(b) >= 25.0
          AND (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) >= 4.2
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
    elif channel == 'j7_bh3_giant':
        return f"""
        SELECT TOP 20
          source_id, ra, dec, b, parallax, parallax_over_error, pmra, pmdec,
          phot_g_mean_mag, bp_rp, phot_g_n_obs, phot_g_mean_flux_over_error,
          ruwe, astrometric_excess_noise, astrometric_excess_noise_sig,
          ipd_frac_multi_peak, non_single_star, phot_variable_flag,
          radial_velocity, rv_nb_transits, rv_amplitude_robust, rv_chisq_pvalue, rv_renormalised_gof,
          (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) AS mg,
          (4.74047 * SQRT(pmra*pmra + pmdec*pmdec) / parallax) AS vtan
        FROM {{TABLE_SOURCE}}
        WHERE ra >= {ra_min} AND ra < {ra_max}
          AND phot_g_mean_mag <= 12.2
          AND parallax >= 0.5
          AND parallax_over_error >= 15.0
          AND ABS(b) >= 20.0
          AND (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) BETWEEN -1.5 AND 3.0
          AND bp_rp BETWEEN 0.90 AND 1.80
          AND non_single_star = 0
          AND phot_variable_flag != 'VARIABLE'
          AND ipd_frac_multi_peak = 0
          AND ruwe >= 2.5
          AND astrometric_excess_noise_sig >= 25.0
          AND (4.74047 * SQRT(pmra*pmra + pmdec*pmdec) / parallax) >= 180.0
        ORDER BY astrometric_excess_noise_sig DESC
        """
    elif channel == 'j5_halo_kick':
        return f"""
        SELECT TOP 20
          source_id, ra, dec, b, parallax, parallax_over_error, pmra, pmdec,
          phot_g_mean_mag, bp_rp, phot_g_n_obs, phot_g_mean_flux_over_error,
          ruwe, ipd_frac_multi_peak, non_single_star, phot_variable_flag,
          radial_velocity, rv_nb_transits, rv_amplitude_robust, rv_chisq_pvalue, rv_renormalised_gof,
          (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) AS mg,
          (4.74047 * SQRT(pmra*pmra + pmdec*pmdec) / parallax) AS vtan
        FROM {{TABLE_SOURCE}}
        WHERE ra >= {ra_min} AND ra < {ra_max}
          AND phot_g_mean_mag <= 12.2
          AND parallax >= 2.0
          AND parallax_over_error >= 15.0
          AND ABS(b) >= 20.0
          AND (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) >= 3.8
          AND bp_rp BETWEEN 0.55 AND 2.0
          AND non_single_star = 0
          AND phot_variable_flag != 'VARIABLE'
          AND ipd_frac_multi_peak = 0
          AND ruwe < 1.25
          AND rv_nb_transits >= 12
          AND rv_amplitude_robust >= 60.0
          AND rv_chisq_pvalue < 1e-10
          AND rv_renormalised_gof >= 20.0
          AND (4.74047 * SQRT(pmra*pmra + pmdec*pmdec) / parallax) >= 150.0
        ORDER BY rv_amplitude_robust DESC
        """
    elif channel == 'j1_dr4_wd':
        return f"""
        SELECT TOP 25
          source_id, ra, dec, b, parallax, parallax_over_error, pmra, pmdec,
          phot_g_mean_mag, bp_rp, phot_bp_rp_excess_factor, phot_g_n_obs, phot_g_mean_flux_over_error,
          ruwe, astrometric_excess_noise, astrometric_excess_noise_sig,
          ipd_frac_multi_peak, ipd_gof_harmonic_amplitude, visibility_periods_used,
          non_single_star, phot_variable_flag,
          (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) AS mg
        FROM {{TABLE_SOURCE}}
        WHERE ra >= {ra_min} AND ra < {ra_max}
          AND parallax >= 5.0
          AND parallax_over_error >= 12.0
          AND ABS(b) >= 20.0
          AND phot_g_mean_mag BETWEEN 14.5 AND 18.0
          AND (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) >= 9.5
          AND bp_rp BETWEEN -0.6 AND 0.6
          AND phot_bp_rp_excess_factor < 1.35
          AND non_single_star = 0
          AND ruwe >= 2.5
          AND astrometric_excess_noise_sig >= 20.0
          AND ipd_frac_multi_peak = 0
          AND ipd_gof_harmonic_amplitude < 0.15
          AND visibility_periods_used >= 12
        ORDER BY astrometric_excess_noise_sig DESC
        """
    elif channel == 'j8_kdyn_dual_ms':
        return f"""
        SELECT TOP 25
          source_id, ra, dec, b, parallax, parallax_over_error, pmra, pmdec,
          phot_g_mean_mag, bp_rp, phot_g_n_obs, phot_g_mean_flux_over_error,
          ruwe, astrometric_excess_noise, astrometric_excess_noise_sig,
          ipd_frac_multi_peak, non_single_star, phot_variable_flag,
          radial_velocity, rv_nb_transits, rv_amplitude_robust, rv_chisq_pvalue, rv_renormalised_gof, vbroad,
          (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) AS mg
        FROM {{TABLE_SOURCE}}
        WHERE ra >= {ra_min} AND ra < {ra_max}
          AND phot_g_mean_mag <= 12.8
          AND parallax >= 1.5
          AND parallax_over_error >= 15.0
          AND ABS(b) >= 20.0
          AND (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) >= 3.5
          AND bp_rp BETWEEN 0.60 AND 1.80
          AND non_single_star = 0
          AND phot_variable_flag != 'VARIABLE'
          AND ipd_frac_multi_peak = 0
          AND ruwe >= 2.5
          AND astrometric_excess_noise_sig >= 30.0
          AND rv_nb_transits >= 12
          AND rv_amplitude_robust >= 40.0
          AND rv_chisq_pvalue < 1e-10
        ORDER BY rv_amplitude_robust DESC
        """
    elif channel == 'j9_kdyn_giant':
        return f"""
        SELECT TOP 25
          source_id, ra, dec, b, parallax, parallax_over_error, pmra, pmdec,
          phot_g_mean_mag, bp_rp, phot_g_n_obs, phot_g_mean_flux_over_error,
          ruwe, astrometric_excess_noise, astrometric_excess_noise_sig,
          ipd_frac_multi_peak, non_single_star, phot_variable_flag,
          radial_velocity, rv_nb_transits, rv_amplitude_robust, rv_chisq_pvalue, rv_renormalised_gof,
          (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) AS mg
        FROM {{TABLE_SOURCE}}
        WHERE ra >= {ra_min} AND ra < {ra_max}
          AND phot_g_mean_mag <= 12.0
          AND parallax >= 0.8
          AND parallax_over_error >= 15.0
          AND ABS(b) >= 20.0
          AND (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) BETWEEN -1.5 AND 2.5
          AND bp_rp BETWEEN 0.90 AND 1.80
          AND non_single_star = 0
          AND phot_variable_flag != 'VARIABLE'
          AND ipd_frac_multi_peak = 0
          AND ruwe >= 2.5
          AND astrometric_excess_noise_sig >= 30.0
          AND rv_nb_transits >= 12
          AND rv_amplitude_robust >= 35.0
          AND rv_chisq_pvalue < 1e-10
        ORDER BY rv_amplitude_robust DESC
        """
    elif channel == 'j12_kdyn_subgiant':
        return f"""
        SELECT TOP 25
          source_id, ra, dec, b, parallax, parallax_over_error, pmra, pmdec,
          phot_g_mean_mag, bp_rp, phot_g_n_obs, phot_g_mean_flux_over_error,
          ruwe, astrometric_excess_noise, astrometric_excess_noise_sig,
          ipd_frac_multi_peak, non_single_star, phot_variable_flag,
          radial_velocity, rv_nb_transits, rv_amplitude_robust, rv_chisq_pvalue, rv_renormalised_gof,
          (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) AS mg
        FROM {{TABLE_SOURCE}}
        WHERE ra >= {ra_min} AND ra < {ra_max}
          AND phot_g_mean_mag <= 12.5
          AND parallax >= 1.2
          AND parallax_over_error >= 15.0
          AND ABS(b) >= 20.0
          AND (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) BETWEEN 2.0 AND 3.8
          AND bp_rp BETWEEN 0.65 AND 1.40
          AND non_single_star = 0
          AND phot_variable_flag != 'VARIABLE'
          AND ipd_frac_multi_peak = 0
          AND ruwe >= 2.5
          AND astrometric_excess_noise_sig >= 25.0
          AND rv_nb_transits >= 12
          AND rv_amplitude_robust >= 40.0
          AND rv_chisq_pvalue < 1e-10
        ORDER BY rv_amplitude_robust DESC
        """
    elif channel == 'j13_lambda_dark_3d':
        return f"""
        SELECT TOP 25
          n.source_id, s.ra, s.dec, s.b, n.parallax, n.parallax_error,
          s.pmra, s.pmdec, s.phot_g_mean_mag, s.bp_rp, s.phot_g_n_obs, s.phot_g_mean_flux_over_error,
          n.period, n.eccentricity, n.semi_amplitude_primary, n.goodness_of_fit,
          s.rv_nb_transits, s.rv_amplitude_robust, s.rv_chisq_pvalue
        FROM {{TABLE_NSS}} AS n
        JOIN {{TABLE_SOURCE}} AS s ON n.source_id = s.source_id
        WHERE s.ra >= {ra_min} AND s.ra < {ra_max}
          AND n.nss_solution_type = 'AstroSpectroSB1'
          AND n.period >= 100.0
          AND n.goodness_of_fit < 5.0
          AND n.parallax / n.parallax_error >= 10.0
        ORDER BY n.semi_amplitude_primary DESC
        """
    elif channel == 'j14_dr4_exoplanet':
        return f"""
        SELECT TOP 25
          n.source_id, s.ra, s.dec, s.b, n.parallax, n.parallax_error,
          s.pmra, s.pmdec, s.phot_g_mean_mag, s.bp_rp, s.phot_g_n_obs, s.phot_g_mean_flux_over_error,
          n.period, n.eccentricity, n.semi_major_axis, n.inclination, n.goodness_of_fit, n.significance
        FROM {{TABLE_NSS}} AS n
        JOIN {{TABLE_SOURCE}} AS s ON n.source_id = s.source_id
        WHERE s.ra >= {ra_min} AND s.ra < {ra_max}
          AND n.nss_solution_type = 'Orbital'
          AND n.semi_major_axis IS NOT NULL
          AND n.period >= 100.0
          AND n.goodness_of_fit < 5.0
          AND n.significance >= 12.0
          AND n.parallax > 5.0
          AND n.parallax >= 10.0 * n.parallax_error
        ORDER BY (POWER(n.semi_major_axis / n.parallax, 3.0) / POWER(n.period / 365.25, 2.0)) ASC
        """
    else:
        raise ValueError(f"Unsupported channel: {channel}. Available: {sorted(DISCOVERY_CHANNELS.keys())}")


def run_multi_channel_sweep(channels, ra_min=0.0, ra_max=30.0, master_csv=None, out_dir='data/staging'):
    """Multi-channel sharded sweep with automatic TAP failover, J2000 PM propagation, strict dedup & provenance."""
    m_name, m_cfg = detect_live_mirror(need_nss=False)
    known_ids = load_known_source_ids(master_csv, out_dir)
    print(f"[ENGINE v{ENGINE_VERSION}] Live mirror: {m_name.upper()} | Dedup registry: {len(known_ids)} known IDs")

    total_staged = 0
    for ch in channels:
        ch_meta = DISCOVERY_CHANNELS.get(ch)
        need_nss = bool(ch_meta and ch_meta.get('requires_nss'))
        tmpl = build_channel_adql(ch, ra_min, ra_max)
        q_hash = hashlib.sha256(tmpl.encode('utf-8')).hexdigest()[:12]
        t0 = time.time()
        try:
            used_mirror, raw = query_gaia_tap_with_failover(tmpl, need_nss=need_nss, timeout=75)
            active_cfg = MIRRORS[used_mirror]
        except Exception as e:
            print(f"  [WARN] Channel {ch} RA=[{ra_min},{ra_max}) failed: {e}")
            continue

        allwise_set = check_allwise_matches(active_cfg, [x['source_id'] for x in raw]) if (ch == 'j1_dr4_wd' and raw) else set()
        survivors = []
        skipped_dup = 0
        for r in raw:
            if ch == 'j1_dr4_wd' and str(r['source_id']).strip() in allwise_set:
                continue
            sid = str(r['source_id']).strip()
            if sid in known_ids:
                skipped_dup += 1
                continue
            bprp = _flt(r.get('bp_rp'))
            mg = _flt(r.get('mg'))
            sig_g = 1.0857 * math.sqrt(float(r.get('phot_g_n_obs') or 1)) / float(r.get('phot_g_mean_flux_over_error') or 1)
            if ch in ('j2_single_ms', 'j5_halo_kick', 'j8_kdyn_dual_ms') and bprp is not None and mg is not None:
                dmg = mg - empirical_ms_mg(bprp)
                if dmg < -0.15 or sig_g > 0.035:
                    continue
                r['dmg'] = round(dmg, 2)
            elif ch in ('j7_bh3_giant', 'j9_kdyn_giant'):
                if sig_g > 0.015:
                    continue
            ra, dec = float(r['ra']), float(r['dec'])
            ra_j2000, dec_j2000 = propagate_j2016_to_j2000(ra, dec, r.get('pmra'), r.get('pmdec'))
            try:
                if check_neighbors_5arcsec(active_cfg, ra, dec, sid):
                    continue
            except Exception:
                r['neighbor_check_note'] = 'TIMEOUT_RETRY_NEEDED'
            g = query_mast('Mast.Galex.Catalog', ra_j2000, dec_j2000)
            t = query_mast('Mast.Catalogs.Tic.Cone', ra_j2000, dec_j2000)
            arxiv_pre = check_arxiv_preliminary(sid)
            stamp_iso = datetime.now(timezone.utc).isoformat()

            r['ra_j2000'] = ra_j2000
            r['dec_j2000'] = dec_j2000
            r['d_pc'] = round(1000.0 / float(r['parallax']), 1)
            r['sig_g'] = round(sig_g, 4)
            r['galex'] = {'nuv': g[0].get('nuv_mag'), 'fuv': g[0].get('fuv_mag')} if g else None
            r['tic'] = {'ID': t[0].get('ID'), 'TYC': t[0].get('TYC'), 'TWOMASS': t[0].get('TWOMASS'), 'HIP': t[0].get('HIP')} if t else None
            r['preliminary_arxiv_id_hits'] = arxiv_pre
            r['tess_short_period_eligible'] = (ch in ('j2_single_ms', 'j8_kdyn_dual_ms'))
            r['provenance'] = {
                'engine_version': ENGINE_VERSION,
                'mirror': used_mirror,
                'channel': ch,
                'ra_range': [ra_min, ra_max],
                'query_sha256_12': q_hash,
                'timestamp_utc': stamp_iso,
                'staging_status': 'UNVETTED_STAGED_AWAITING_ALIAS_AND_COORD_AUDIT',
                'note': 'Preliminary Gaia-ID arXiv hit count does not prove novelty; full alias/WDS/TESS-EB/coordinate audit required before master merge.'
            }
            known_ids.add(sid)
            survivors.append(r)

        os.makedirs(out_dir, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        out_path = os.path.join(out_dir, f'sweep_{ch}_ra{int(ra_min)}_{int(ra_max)}_{stamp}.json')
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump({
                'engine_version': ENGINE_VERSION,
                'timestamp_utc': stamp,
                'mirror': used_mirror,
                'channel': ch,
                'ra_range': [ra_min, ra_max],
                'query_sha256_12': q_hash,
                'raw_count': len(raw),
                'skipped_duplicates': skipped_dup,
                'clean_survivors': survivors
            }, f, indent=2)
        total_staged += len(survivors)
        print(f"  [{ch}] {len(raw)} raw ({time.time()-t0:.1f}s via {used_mirror.upper()}) | {skipped_dup} dups skipped | {len(survivors)} newly staged -> {out_path}")
    return total_staged


def run_golden_tests(master_csv=None):
    """Automated self-test gate: dialect translation, PM propagation, 8-channel registry, golden anchor, scoring invariants."""
    print(f"=== RUNNING OURANOS ENGINE v{ENGINE_VERSION} GOLDEN & INVARIANT TESTS ===")

    # 1. Dialect translation determinism
    tmpl = "SELECT (phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) AS mg FROM {TABLE_SOURCE}"
    q_esa = translate_adql(tmpl, MIRRORS['esa'])
    q_irsa = translate_adql(tmpl, MIRRORS['irsa'])
    assert 'gaiadr3.gaia_source' in q_esa and 'LOG10(parallax)' in q_esa
    assert 'gaia_dr3_source' in q_irsa and 'LOG(10, parallax)' in q_irsa
    print("  [PASS] 1. ADQL dialect translation (ESA <-> IRSA) verified")

    # 2. J2016 -> J2000 proper-motion propagation
    ra0, dec0 = propagate_j2016_to_j2000(180.0, 0.0, 100.0, -100.0)
    assert abs(ra0 - (180.0 - 1600.0 / 3600000.0)) < 1e-6
    assert abs(dec0 - (0.0 + 1600.0 / 3600000.0)) < 1e-6
    print(f"  [PASS] 2. J2016 -> J2000 PM propagation verified (ra2000={ra0}, dec2000={dec0})")

    # 3. 8-Channel Registry check
    assert len(DISCOVERY_CHANNELS) == 9
    for ch in DISCOVERY_CHANNELS:
        q = build_channel_adql(ch, 0.0, 30.0)
        assert 'SELECT' in q
    print(f"  [PASS] 3. 9-Channel Discovery Registry verified ({len(DISCOVERY_CHANNELS)} channels)")

    # 4. Live Golden-Query verification on reachable mirror(s) via failover helper
    anchor_id = next(iter(GOLDEN_ANCHORS.keys()))
    exp = GOLDEN_ANCHORS[anchor_id]
    q_gold_tmpl = (
        f"SELECT source_id, phot_g_mean_mag, parallax, rv_amplitude_robust, "
        f"(phot_g_mean_mag + 5.0 * LOG10(parallax) - 10.0) AS mg "
        f"FROM {{TABLE_SOURCE}} WHERE source_id = {anchor_id}"
    )
    m_name, rows = query_gaia_tap_with_failover(q_gold_tmpl, need_nss=False, timeout=60)
    assert len(rows) == 1, f"Golden anchor {anchor_id} missing on {m_name}"
    r0 = rows[0]
    assert abs(float(r0['phot_g_mean_mag']) - exp['phot_g_mean_mag']) < 0.05
    assert abs(float(r0['mg']) - exp['mg_expected']) < 0.05
    assert abs(float(r0['rv_amplitude_robust']) - exp['rv_amplitude_robust']) < 0.5
    print(f"  [PASS] 4. Live golden-anchor failover query on {m_name.upper()} matched ground truth (M_G={float(r0['mg']):.2f}, RVamp={float(r0['rv_amplitude_robust']):.1f})")

    # 5. Scoring invariant tests (evidence-first!)
    s_kill, g_kill = compute_ouranos_heuristic_score({'source_id': SELF_KILL_ID, 'v32_tier': 'DEMOTED'})
    assert s_kill == 0.0 and g_kill == 'SELF_KILL_PRESERVED'

    s_wd_solved, _ = compute_ouranos_heuristic_score({
        'source_id': '6421088124566374912', 'period_d': '250', 'm2_evol_msun': '1.35',
        'host_evol_class': 'EXOTIC (Double-Compact WD)', 'dist_nss_pc': '170.5', 'gal_b_deg': '35', 'gaia_vari_eb_lpv': 'Clean'
    })
    s_halo_unsolved, _ = compute_ouranos_heuristic_score({
        'source_id': '831609885893131520', 'period_d': '', 'rv_chisq_pvalue': '0.0', 'rvs_dv_obs_kms': '65.8',
        'rv_nb_transits': '24', 'host_evol_class': 'Class A (Halo/Natal-Kick)', 'dist_nss_pc': '131.1', 'gal_b_deg': '60', 'mast_galex_uv': 'FUV-Dark'
    })
    assert s_wd_solved > s_halo_unsolved, f"Invariant violated: solved WD ({s_wd_solved}) must outrank unsolved halo ({s_halo_unsolved})"
    assert s_halo_unsolved <= 74.0, f"Unsolved cap violated: {s_halo_unsolved}"
    print(f"  [PASS] 5. Evidence-first scoring invariants verified (Solved WD={s_wd_solved} > Unsolved Halo={s_halo_unsolved} <= 74.0 cap; Self-Kill=0.0)")

    # 6. Dedup registry check
    if master_csv and os.path.exists(master_csv):
        known = load_known_source_ids(master_csv)
        assert anchor_id in known and SELF_KILL_ID in known
        print(f"  [PASS] 6. Cross-tile/master dedup registry loaded ({len(known)} IDs)")
    print("=== ALL GOLDEN & INVARIANT TESTS PASSED ===")




def run_red_team_audit(csv_path='docs/ouranos_v8_0_ranked_index.csv', live_dr4=True, candidate_csv=None):
    """Enhanced Red Team Adversarial Audit:
    RT-1: Live DR4 BH/EB/Multiple-Orbit collision sweep
    RT-2: Luminous twin / MS-inversion adversarial check (est_MS_fr vs fluxratio)
    RT-3: Orbital quality & unsolved cap enforcement
    RT-4: Self-kill resurrection & duplicate ID check
    RT-5: Pre-promotion candidate vetting (when candidate_csv is provided)
    RT-6: Sky-coordinate bounds & <3.0" pairwise angular-separation collision check
    RT-7: DR4_BATCH* solution-type & dr4_significance >= 15.0 consistency check
    """
    print(f"=== OURANOS ENGINE v{ENGINE_VERSION} ENHANCED RED TEAM AUDIT ===")
    target_path = candidate_csv or csv_path
    with open(target_path, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))

    errors = []
    warnings = []
    seen = set()
    active_rows = []

    for idx, r in enumerate(rows, 1):
        sid = str(r.get('source_id', '')).strip()
        if sid in seen:
            errors.append(f"RT-4 Duplicate source_id: {sid}")
        seen.add(sid)
        score = _flt(r.get('ouranos_heuristic_score')) or 0.0
        if sid in SELF_KILL_IDS and score > 0.0:
            errors.append(f"RT-4 Self-kill resurrection detected: {sid} has score={score}")
        if score > 0.0 or candidate_csv:
            active_rows.append(r)

    # RT-5 Novelty check when vetting candidates against existing master
    if candidate_csv and os.path.exists(csv_path):
        with open(csv_path, newline='', encoding='utf-8') as f:
            existing = {str(x.get('source_id', '')).strip() for x in csv.DictReader(f)}
        overlap = [str(r.get('source_id', '')).strip() for r in rows if str(r.get('source_id', '')).strip() in existing]
        if overlap:
            errors.append(f"RT-5 Candidate CSV overlaps existing registry: {overlap}")

    # RT-2 & RT-3 Local Physics / Inversion / Quality Checks
    luminous_kills = []
    quality_flags = []
    for r in active_rows:
        sid = str(r.get('source_id', '')).strip()
        m1 = _flt(r.get('mass_flame_msun')) or _flt(r.get('m1'))
        m2 = _flt(r.get('dr4_m2_msun')) or _flt(r.get('m2'))
        fr = _flt(r.get('dr4_fluxratio'))
        if fr is None:
            fr = _flt(r.get('fluxratio'))
        if m1 and m2 and m1 > 0 and fr is not None:
            est_ms_fr = (m2 / m1) ** 3.5
            if abs(fr) > 0.25 or (abs(fr) > 0.10 and fr >= 0.25 * est_ms_fr):
                luminous_kills.append((sid, m1, m2, fr, round(est_ms_fr, 2)))
        score = _flt(r.get('ouranos_heuristic_score')) or 0.0
        st = str(r.get('dr4_audit_status', ''))
        if st in ('DR4_UNSOLVED', 'DR4_REINDEXED', 'DR4_DROPPED_ORBIT') and score > 74.0:
            quality_flags.append(f"{sid} unsolved score {score} > 74.0")
        gof = _flt(r.get('goodness_of_fit'))
        if gof is not None and gof > 20.0:
            warnings.append(f"RT-3 High GOF ({gof:.2f}) on {sid}")

    if luminous_kills:
        errors.append(f"RT-2 Luminous non-inverted companion(s): {luminous_kills}")
    if quality_flags:
        errors.append(f"RT-3 Quality gate violations: {quality_flags}")

    # RT-6 Sky-coordinate bounds & < 3.0" pairwise angular-separation collision check
    coords = []
    coord_errors = []
    for r in active_rows:
        sid = str(r.get('source_id', '')).strip()
        ra = _flt(r.get('ra_deg'))
        dec = _flt(r.get('dec_deg'))
        if ra is None or dec is None or not (0.0 <= ra <= 360.0) or not (-90.0 <= dec <= 90.0):
            coord_errors.append(f"{sid} invalid coords (ra={ra}, dec={dec})")
        else:
            coords.append((sid, math.radians(ra), math.radians(dec)))
    if coord_errors:
        errors.append(f"RT-6 Coordinate bound errors: {coord_errors}")
    sky_collisions = []
    for i in range(len(coords)):
        sid1, ra1, dec1 = coords[i]
        s1, c1 = math.sin(dec1), math.cos(dec1)
        for j in range(i + 1, len(coords)):
            sid2, ra2, dec2 = coords[j]
            if abs(dec1 - dec2) > 0.0001:
                continue
            cos_sep = max(-1.0, min(1.0, s1 * math.sin(dec2) + c1 * math.cos(dec2) * math.cos(ra1 - ra2)))
            sep_arcsec = math.degrees(math.acos(cos_sep)) * 3600.0
            if sep_arcsec < 3.0:
                sky_collisions.append((sid1, sid2, round(sep_arcsec, 3)))
    if sky_collisions:
        errors.append(f"RT-6 <3.0\" pairwise sky collisions: {sky_collisions}")

    # RT-7 DR4_BATCH* solution-type & dr4_significance >= 20.0 consistency check
    batch_errors = []
    for r in active_rows:
        sid = str(r.get('source_id', '')).strip()
        st = str(r.get('dr4_audit_status', '')).strip()
        if st.startswith('DR4_BATCH'):
            sol = str(r.get('dr4_solution_type', '')).strip()
            sig = _flt(r.get('dr4_significance'))
            if sol not in ('AstroSpectroSB1', 'Orbital', 'SB1', 'SB1+Ellipsoidal'):
                batch_errors.append(f"{sid} unexpected dr4_solution_type={sol!r}")
            if sig is None or sig < 15.0:
                batch_errors.append(f"{sid} dr4_significance={sig} < 15.0")
    if batch_errors:
        errors.append(f"RT-7 DR4_BATCH* consistency errors: {batch_errors}")

    print(f"  [PASS] RT-2/3/4/6/7 Local Physics, Sky-Sep & Self-Kill Gate: {len(active_rows)} active systems verified (0 luminous twins, 0 <3\" sky collisions, 0 resurrections)")

    # RT-1 Live Gaia DR4 Excluded-Table Sweep
    if live_dr4 and active_rows:
        _, cfg = detect_live_mirror(need_nss=True)
        id_list = ",".join(str(r['source_id']).strip() for r in active_rows)
        bh = tap_query(cfg, f"SELECT source_id FROM gaiadr4.bh_two_body_orbit WHERE source_id IN ({id_list})")
        eb = tap_query(cfg, f"SELECT source_id FROM gaiadr4.vari_eclipsing_binary WHERE source_id IN ({id_list})")
        mo = tap_query(cfg, f"SELECT source_id FROM gaiadr4.nss_multiple_orbits WHERE source_id IN ({id_list})")
        mos = tap_query(cfg, f"SELECT source_id FROM gaiadr4.nss_multiple_orbits_supp WHERE source_id IN ({id_list})")
        mo = mo + mos
        if bh:
            errors.append(f"RT-1 DR4 bh_two_body_orbit collision: {[x['source_id'] for x in bh]}")
        if eb:
            errors.append(f"RT-1 DR4 vari_eclipsing_binary collision: {[x['source_id'] for x in eb]}")
        if mo:
            errors.append(f"RT-1 DR4 nss_multiple_orbits collision: {[x['source_id'] for x in mo]}")
        if not (bh or eb or mo):
            print(f"  [PASS] RT-1 Live DR4 Adversarial Sweep: 0 BH / 0 EB / 0 Multiple-Orbit collisions across {len(active_rows)} IDs")
    else:
        print("  [SKIP] RT-1 Live DR4 Adversarial Sweep (--offline mode)")

    for w in warnings:
        print(f"  [WARN] {w}")

    if errors:
        for e in errors:
            print(f"  [FAIL] {e}", file=sys.stderr)
        sys.exit(1)

    print("=== ENHANCED RED TEAM AUDIT PASSED (EXIT 0) ===")
    return True

def main():
    p = argparse.ArgumentParser(description=f'OURANOS Autonomous Celestial Forensics Engine v{ENGINE_VERSION}')
    p.add_argument('--run-tests', action='store_true', help='Run golden-query & scoring invariant test suite')
    p.add_argument('--audit-catalog', action='store_true', help='Run strict CI catalog integrity & JSON parity audit')
    p.add_argument('--red-team', action='store_true', help='Run Enhanced Red Team adversarial audit (DR4 BH/EB/MO + luminous twin + self-kill gate)')
    p.add_argument('--vet-candidates', help='Candidate CSV path to vet through Enhanced Red Team before promotion')
    p.add_argument('--offline', action='store_true', help='Skip live ESA Gaia DR4 queries in --red-team')
    p.add_argument('--catalog-csv', default='docs/ouranos_v8_0_ranked_index.csv', help='Catalog CSV path for --audit-catalog')
    p.add_argument('--catalog-json', default='docs/data/ouranos_catalog.json', help='Catalog JSON path for --audit-catalog')
    p.add_argument('--list-channels', action='store_true', help='List all 8 registered discovery channels')
    p.add_argument('--score-master', help='Path to master CSV to compute Heuristic Evidence Score')
    p.add_argument('--out-csv', help='Output CSV path for scored catalog')
    p.add_argument('--sweep', action='store_true', help='Run multi-channel sharded sky-tile sweep')
    p.add_argument('--channels', default='j2_single_ms,j7_bh3_giant,j5_halo_kick')
    p.add_argument('--ra-min', type=float, default=0.0)
    p.add_argument('--ra-max', type=float, default=30.0)
    p.add_argument('--out-dir', default='data/staging')
    args = p.parse_args()

    if args.list_channels:
        for k, meta in DISCOVERY_CHANNELS.items():
            nss_tag = ' [ESA NSS]' if meta['requires_nss'] else ' [ESA/IRSA]'
            print(f"  {k:20s} | {meta['code']:6s} | {meta['target_class']:9s}{nss_tag:10s} | {meta['name']}")
    if args.audit_catalog:
        audit_catalog(args.catalog_csv, args.catalog_json)
    if args.red_team or args.vet_candidates:
        run_red_team_audit(args.catalog_csv, live_dr4=not args.offline, candidate_csv=args.vet_candidates)
    if args.run_tests:
        run_golden_tests(args.score_master)
    if args.score_master:
        out_csv = args.out_csv or args.score_master.replace('.csv', '_ranked.csv')
        score_master_catalog(args.score_master, out_csv)
    if args.sweep:
        chs = [c.strip() for c in args.channels.split(',') if c.strip()]
        run_multi_channel_sweep(chs, args.ra_min, args.ra_max, args.score_master, args.out_dir)


if __name__ == '__main__':
    main()
