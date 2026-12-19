#!/usr/bin/env python3
"""
OURANOS Independent Multi-Layer Catalog, Portal & Live-DR4 Auditor (v8.1)
Verifies parity across VERSION.json, unified registry JSON copies, stats.json,
portal HTML/JS (node --check), README.md, and optional live ESA Gaia DR4 TAP.
"""

import argparse
import csv
import io
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

TAP_URL = "https://gea.esac.esa.int/tap-server/tap/sync"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
}


def _run_adql(query):
    data = urllib.parse.urlencode({
        "REQUEST": "doQuery",
        "LANG": "ADQL",
        "FORMAT": "csv",
        "QUERY": query,
    }).encode("utf-8")
    req = urllib.request.Request(TAP_URL, data=data, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=90) as resp:
        text = resp.read().decode("utf-8")
    return list(csv.DictReader(io.StringIO(text)))


def audit_all(live_dr4=False):
    errors = []
    warnings = []

    version_path = "VERSION.json"
    stats_path = "docs/data/ouranos_stats.json"
    reg_data_path = "data/ouranos_v8_1_unified_registry.json"
    reg_docs_path = "docs/data/ouranos_unified_registry.json"
    cat_json_path = "docs/data/ouranos_catalog.json"
    html_path = "docs/index.html"
    readme_path = "README.md"

    for p in (version_path, stats_path, reg_data_path, reg_docs_path, cat_json_path, html_path, readme_path):
        if not os.path.exists(p):
            print(f"[FAIL] Missing required file: {p}", file=sys.stderr)
            sys.exit(1)

    with open(version_path, encoding="utf-8") as f:
        version = json.load(f)
    with open(stats_path, encoding="utf-8") as f:
        stats = json.load(f)
    with open(reg_data_path, encoding="utf-8") as f:
        reg = json.load(f)
    with open(reg_data_path, "rb") as f1, open(reg_docs_path, "rb") as f2:
        reg_identical = f1.read() == f2.read()

    # --- Layer 1: Unified Registry Integrity & Byte Parity ---
    entries = reg.get("entries", [])
    sids = [str(e.get("source_id", "")) for e in entries]
    l1_errs = []
    if not reg_identical:
        l1_errs.append("L1 data/ouranos_v8_1_unified_registry.json != docs/data/ouranos_unified_registry.json")
    if len(sids) != len(set(sids)):
        l1_errs.append(f"L1 Duplicate source_ids in unified registry ({len(sids)} vs {len(set(sids))})")
    for sid in sids:
        if not re.fullmatch(r"\d{15,19}", sid):
            l1_errs.append(f"L1 Invalid source_id format: {sid!r}")
            break
    if "2053893497434322048" in set(sids):
        l1_errs.append("L1 Known literature contamination V2012 Cyg (2053893497434322048) present in unified registry")
    if len(entries) != version.get("unified_registry_count"):
        l1_errs.append(f"L1 Registry len ({len(entries)}) != VERSION.json unified_registry_count ({version.get('unified_registry_count')})")
    if len(entries) != stats.get("active_discoveries"):
        l1_errs.append(f"L1 Registry len ({len(entries)}) != stats.active_discoveries ({stats.get('active_discoveries')})")
    if l1_errs:
        errors.extend(l1_errs)
        print(f"  [FAIL] Layer 1 (Unified Registry): {len(l1_errs)} issue(s)")
    else:
        print(f"  [PASS] Layer 1 (Unified Registry): {len(entries)} unique valid IDs, byte-identical mirror, 0 known lit leaks")

    # --- Layer 2: Stats / Baseline / Fluxratio / Gate Parity ---
    l2_errs = []
    with open(cat_json_path, encoding="utf-8") as f:
        cat_json = json.load(f)
    active_j = [c for c in cat_json if c.get("class_bucket") != "Self-Kill"]
    sk_j = [c for c in cat_json if c.get("class_bucket") == "Self-Kill"]
    if len(active_j) != stats.get("v8_0_baseline_active", 301):
        l2_errs.append(f"L2 Baseline catalog active ({len(active_j)}) != stats.v8_0_baseline_active ({stats.get('v8_0_baseline_active')})")
    if len(sk_j) != stats.get("self_kills", 6):
        l2_errs.append(f"L2 Baseline self-kills ({len(sk_j)}) != stats.self_kills ({stats.get('self_kills')})")

    wv_counts = {}
    dr3_counts = {}
    fr_total = 0
    fr_neg = 0
    for e in entries:
        wv = e.get("web_vet_status") or "MISSING"
        wv_counts[wv] = wv_counts.get(wv, 0) + 1
        dg = e.get("dr3_dr4_gate") or "MISSING"
        dr3_counts[dg] = dr3_counts.get(dg, 0) + 1
        fr = e.get("fluxratio_g")
        if isinstance(fr, (int, float)):
            fr_total += 1
            if fr < 0:
                fr_neg += 1
    if wv_counts != stats.get("web_vet_status_counts"):
        l2_errs.append(f"L2 web_vet_status_counts mismatch: computed={wv_counts} vs stats={stats.get('web_vet_status_counts')}")
    if dr3_counts != stats.get("dr3_dr4_gate_counts"):
        l2_errs.append(f"L2 dr3_dr4_gate_counts mismatch: computed={dr3_counts} vs stats={stats.get('dr3_dr4_gate_counts')}")
    if fr_total != stats.get("fluxratio_total_rows") or fr_neg != stats.get("fluxratio_unconstrained_neg"):
        l2_errs.append(f"L2 fluxratio mismatch: computed={fr_neg}/{fr_total} vs stats={stats.get('fluxratio_unconstrained_neg')}/{stats.get('fluxratio_total_rows')}")
    if l2_errs:
        errors.extend(l2_errs)
        print(f"  [FAIL] Layer 2 (JSON Parity): {len(l2_errs)} issue(s)")
    else:
        print(f"  [PASS] Layer 2 (JSON Parity): {len(entries)} active + {len(sk_j)} self-kills, gates & fluxratio ({fr_neg}/{fr_total}) matched")

    # --- Layer 3: Portal HTML/JS Parity & Syntax ---
    l3_errs = []
    with open(html_path, encoding="utf-8") as f:
        html = f.read()

    m_fb = re.search(r"const FALLBACK_STATS = (\{.*?\});", html, flags=re.S)
    if not m_fb:
        l3_errs.append("L3 FALLBACK_STATS missing in docs/index.html")
    else:
        fb = json.loads(m_fb.group(1))
        for k in ("portal_version", "batches", "active_discoveries", "audited_rows", "self_kills", "blind_recoveries"):
            if fb.get(k) != stats.get(k):
                l3_errs.append(f"L3 FALLBACK_STATS.{k}={fb.get(k)!r} != stats.{k}={stats.get(k)!r}")

    m_pd = re.search(r"const PRIORITY_DATA = (\[.*?\]);", html, flags=re.S)
    pd_rows = []
    if not m_pd:
        l3_errs.append("L3 PRIORITY_DATA missing in docs/index.html")
    else:
        pd_rows = json.loads(m_pd.group(1))
        if len(pd_rows) != len(cat_json):
            l3_errs.append(f"L3 PRIORITY_DATA len ({len(pd_rows)}) != baseline catalog ({len(cat_json)})")

    kpi_checks = [
        ("kpiActive", str(stats["active_discoveries"])),
        ("kpiRvs", f"{stats['rvs_confirmed']} / {stats.get('v8_0_baseline_active', 301)}"),
        ("kpiBlind", str(stats["blind_recoveries"])),
        ("kpiBatches", str(stats["batches"])),
    ]
    for elem_id, expected_val in kpi_checks:
        m_kpi = re.search(rf'id="{elem_id}">([^<]*)<', html)
        if not m_kpi or m_kpi.group(1).strip() != expected_val:
            actual = m_kpi.group(1).strip() if m_kpi else "MISSING"
            l3_errs.append(f"L3 KPI #{elem_id}={actual!r} != expected {expected_val!r}")

    scripts = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", html, flags=re.S)
    tmp_js = "/tmp/ouranos_auditor_check.js"
    with open(tmp_js, "w", encoding="utf-8") as f:
        f.write("\n".join(s for s in scripts if s.strip()))
    node_res = subprocess.run(["node", "--check", tmp_js], capture_output=True, text=True)
    if node_res.returncode != 0:
        l3_errs.append(f"L3 JS syntax error in docs/index.html: {node_res.stderr.strip()}")

    html_visible = re.sub(r"const PRIORITY_DATA = \[.*?\];", "", html, flags=re.S)
    for stale in ("100% Dark", "98.2% Dark", "Triple-Immune", "to the repository", "twitter.com/intent/tweet", "simbad.u-strasbg.fr", "ouid=112878400479637602625"):
        if stale in html_visible:
            l3_errs.append(f"L3 Stale/banned string {stale!r} still present in {html_path}")

    if l3_errs:
        errors.extend(l3_errs)
        print(f"  [FAIL] Layer 3 (Portal HTML/JS): {len(l3_errs)} issue(s)")
    else:
        print(f"  [PASS] Layer 3 (Portal HTML/JS): FALLBACK_STATS + PRIORITY_DATA ({len(pd_rows)} rows) + KPIs + node --check + copy hygiene OK")

    # --- Layer 4: README & CITATION Parity ---
    l4_errs = []
    with open(readme_path, encoding="utf-8") as f:
        readme = f.read()
    expected_n = f"{stats['active_discoveries']:,}"
    if expected_n not in readme or "ouid=" in readme or "1830611754174228096" in readme:
        l4_errs.append("L4 README.md out of sync with v8.1 count, contains ouid, or has corrupted source_id")
    if l4_errs:
        errors.extend(l4_errs)
        print(f"  [FAIL] Layer 4 (Docs Parity): {len(l4_errs)} issue(s)")
    else:
        print(f"  [PASS] Layer 4 (Docs Parity): README.md synchronized to v8.1 ({expected_n} candidates)")

    # --- Layer 5: Optional Live Gaia DR4 Check ---
    if live_dr4:
        sample = sids[:50]
        id_list = ",".join(sample)
        bh_hits = _run_adql(f"SELECT source_id FROM gaiadr4.bh_two_body_orbit WHERE source_id IN ({id_list})")
        if bh_hits:
            errors.append(f"L5 Live DR4 bh_two_body_orbit collision in sample: {[r['source_id'] for r in bh_hits]}")
        else:
            print(f"  [PASS] Layer 5 (Live DR4 Sample): 0 bh_two_body_orbit collisions across {len(sample)} sampled IDs")

    if warnings:
        for w in warnings:
            print(f"  [WARN] {w}")

    if errors:
        for e in errors:
            print(f"  [FAIL] {e}", file=sys.stderr)
        sys.exit(1)

    print("=== OURANOS INDEPENDENT AUDITOR PASSED (ALL LAYERS) ===")
    return True


def main():
    p = argparse.ArgumentParser(description="OURANOS Independent Multi-Layer Auditor")
    p.add_argument("--live", action="store_true", help="Also verify sampled IDs live against ESA Gaia DR4 TAP")
    args = p.parse_args()
    print("=== OURANOS INDEPENDENT MULTI-LAYER AUDITOR ===")
    audit_all(live_dr4=args.live)


if __name__ == "__main__":
    main()
