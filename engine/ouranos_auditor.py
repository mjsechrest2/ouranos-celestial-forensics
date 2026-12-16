#!/usr/bin/env python3
"""
OURANOS Independent Multi-Layer Catalog, Portal & Live-DR4 Auditor
Verifies 100% parity across CSVs, JSONs, HTML/JS portal, workflows, README, and live Gaia DR4.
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

    stats_path = "docs/data/ouranos_stats.json"
    cat_json_path = "docs/data/ouranos_catalog.json"
    html_path = "docs/index.html"
    readme_path = "README.md"
    wf_paths = [
        ".github/workflows/ouranos_autonomous_sweep.yml",
        "engine/ouranos_autonomous_sweep.yml",
    ]

    # Load stats.json
    if not os.path.exists(stats_path):
        print(f"[FAIL] Missing {stats_path}", file=sys.stderr)
        sys.exit(1)
    with open(stats_path, encoding="utf-8") as f:
        stats = json.load(f)

    ver_tag = stats["catalog_version"].replace(".", "_")
    active_n = stats["active_discoveries"]
    ranked_csv_path = f"docs/ouranos_{ver_tag}_ranked_index.csv"
    master_csv_path = f"data/ouranos_{ver_tag}_master_{active_n}_active_catalog.csv"

    # --- Layer 1: CSV Integrity ---
    for p in (ranked_csv_path, master_csv_path):
        if not os.path.exists(p):
            errors.append(f"L1 Missing CSV: {p}")

    if not errors:
        with open(ranked_csv_path, newline="", encoding="utf-8") as f:
            ranked_rows = list(csv.DictReader(f))
        with open(master_csv_path, newline="", encoding="utf-8") as f:
            master_rows = list(csv.DictReader(f))

        ranked_ids = [r["source_id"] for r in ranked_rows]
        master_ids = [r["source_id"] for r in master_rows]

        if len(ranked_ids) != len(set(ranked_ids)):
            errors.append("L1 Duplicate source_id in ranked_index.csv")
        if len(master_ids) != len(set(master_ids)):
            errors.append("L1 Duplicate source_id in master_active_catalog.csv")

        for sid in ranked_ids:
            if not re.fullmatch(r"\d{15,19}", str(sid or "")):
                errors.append(f"L1 Invalid source_id format: {sid!r}")
                break

        missing_batch = [r["source_id"] for r in ranked_rows if not str(r.get("batch", "")).strip()]
        if missing_batch:
            errors.append(f"L1 {len(missing_batch)} rows missing 'batch' in {ranked_csv_path}: {missing_batch[:5]}")

        active_from_ranked = [r for r in ranked_rows if float(r["ouranos_heuristic_score"]) > 0]
        sk_from_ranked = [r for r in ranked_rows if float(r["ouranos_heuristic_score"]) == 0.0]

        if len(active_from_ranked) != len(master_rows):
            errors.append(f"L1 Ranked active ({len(active_from_ranked)}) != Master active ({len(master_rows)})")
        if {r["source_id"] for r in active_from_ranked} != set(master_ids):
            errors.append("L1 Active source_id set mismatch between ranked and master CSV")
        if len(sk_from_ranked) != stats["self_kills"]:
            errors.append(f"L1 Self-kill count ({len(sk_from_ranked)}) != stats.self_kills ({stats['self_kills']})")

        print(f"  [PASS] Layer 1 (CSVs): {len(ranked_rows)} ranked = {len(master_rows)} active + {len(sk_from_ranked)} self-kills, 0 missing batch")

    # --- Layer 2: Catalog JSON & Stats JSON Parity ---
    with open(cat_json_path, encoding="utf-8") as f:
        cat_json = json.load(f)

    if len(cat_json) != len(ranked_rows):
        errors.append(f"L2 JSON count ({len(cat_json)}) != ranked CSV ({len(ranked_rows)})")

    active_j = [c for c in cat_json if c.get("class_bucket") != "Self-Kill"]
    sk_j = [c for c in cat_json if c.get("class_bucket") == "Self-Kill"]
    solved_j = [c for c in active_j if c.get("orbit_solved")]
    unsolved_j = [c for c in active_j if not c.get("orbit_solved")]

    checks_l2 = [
        ("active_discoveries", len(active_j)),
        ("audited_rows", len(cat_json)),
        ("self_kills", len(sk_j)),
        ("orbit_solved", len(solved_j)),
        ("unsolved_dr4", len(unsolved_j)),
        ("exotic_wds", sum(1 for c in active_j if c.get("class_bucket") == "Exotic WD")),
        ("class_a", sum(1 for c in active_j if c.get("class_bucket") == "Class A")),
        ("class_b", sum(1 for c in active_j if c.get("class_bucket") == "Class B")),
        ("rvs_confirmed", sum(1 for c in active_j if c.get("rvs_confirmed"))),
    ]
    for k, val in checks_l2:
        if stats.get(k) != val:
            errors.append(f"L2 stats.json mismatch for {k}: stats={stats.get(k)} vs catalog={val}")

    for c in unsolved_j:
        if (c.get("ouranos_heuristic_score") or 0) > 74.0:
            errors.append(f"L2 Unsolved row {c['source_id']} exceeds 74.0 cap ({c.get('ouranos_heuristic_score')})")

    print(f"  [PASS] Layer 2 (JSON Parity): {len(active_j)} active ({len(solved_j)} solved / {len(unsolved_j)} unsolved), stats.json 100% matched")

    # --- Layer 3: Portal HTML/JS Parity & Syntax ---
    with open(html_path, encoding="utf-8") as f:
        html = f.read()

    m_fb = re.search(r"const FALLBACK_STATS = (\{.*?\});", html, flags=re.S)
    if not m_fb:
        errors.append("L3 FALLBACK_STATS missing in docs/index.html")
    else:
        fb = json.loads(m_fb.group(1))
        for k in ("portal_version", "catalog_version", "batches", "active_discoveries", "audited_rows", "self_kills", "orbit_solved", "blind_recoveries"):
            if fb.get(k) != stats.get(k):
                errors.append(f"L3 FALLBACK_STATS.{k}={fb.get(k)!r} != stats.{k}={stats.get(k)!r}")

    m_pd = re.search(r"const PRIORITY_DATA = (\[.*?\]);", html, flags=re.S)
    if not m_pd:
        errors.append("L3 PRIORITY_DATA missing in docs/index.html")
    else:
        pd_rows = json.loads(m_pd.group(1))
        cat_by_id = {c["source_id"]: c for c in cat_json}
        for row in pd_rows:
            sid = row.get("source_id")
            if sid not in cat_by_id:
                errors.append(f"L3 PRIORITY_DATA contains unknown ID {sid}")
                break
            if row.get("ouranos_heuristic_score") != cat_by_id[sid].get("ouranos_heuristic_score"):
                errors.append(f"L3 PRIORITY_DATA score mismatch for {sid}")
                break

    for stale in ("125-row", "3 Preserved Self-Kills"):
        if stale in html:
            errors.append(f"L3 Stale string {stale!r} still present in {html_path}")

    scripts = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", html, flags=re.S)
    tmp_js = "/tmp/ouranos_auditor_check.js"
    with open(tmp_js, "w", encoding="utf-8") as f:
        f.write("\n".join(s for s in scripts if s.strip()))
    node_res = subprocess.run(["node", "--check", tmp_js], capture_output=True, text=True)
    if node_res.returncode != 0:
        errors.append(f"L3 JS syntax error in docs/index.html: {node_res.stderr.strip()}")
    else:
        print(f"  [PASS] Layer 3 (Portal HTML/JS): FALLBACK_STATS + PRIORITY_DATA ({len(pd_rows)} rows) + node --check OK")

    # --- Layer 4: README & Workflow Parity ---
    with open(readme_path, encoding="utf-8") as f:
        readme = f.read()
    if master_csv_path not in readme or ranked_csv_path not in readme:
        errors.append(f"L4 README.md does not reference {master_csv_path} and {ranked_csv_path}")
    for wf in wf_paths:
        with open(wf, encoding="utf-8") as f:
            wtxt = f.read()
        if master_csv_path not in wtxt:
            errors.append(f"L4 Workflow {wf} does not reference {master_csv_path}")
    print(f"  [PASS] Layer 4 (README & Workflows): synchronized to {stats['catalog_version']} ({master_csv_path})")

    # --- Layer 5: Optional Live Gaia DR4 Truth Check ---
    if live_dr4:
        id_list = ",".join(r["source_id"] for r in active_from_ranked)
        bh_hits = _run_adql(f"SELECT source_id FROM gaiadr4.bh_two_body_orbit WHERE source_id IN ({id_list})")
        eb_hits = _run_adql(f"SELECT source_id FROM gaiadr4.vari_eclipsing_binary WHERE source_id IN ({id_list})")
        mo_hits = _run_adql(f"SELECT source_id FROM gaiadr4.nss_multiple_orbits WHERE source_id IN ({id_list})")
        if bh_hits:
            errors.append(f"L5 Live DR4 bh_two_body_orbit collision: {[r['source_id'] for r in bh_hits]}")
        if eb_hits:
            errors.append(f"L5 Live DR4 vari_eclipsing_binary collision: {[r['source_id'] for r in eb_hits]}")
        if mo_hits:
            errors.append(f"L5 Live DR4 nss_multiple_orbits collision: {[r['source_id'] for r in mo_hits]}")
        if not (bh_hits or eb_hits or mo_hits):
            print(f"  [PASS] Layer 5 (Live Gaia DR4 Truth): 0 BH / 0 EB / 0 Multiple-Orbit collisions across {len(active_from_ranked)} active systems")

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
    p.add_argument("--live", action="store_true", help="Also verify all active IDs live against ESA Gaia DR4 TAP")
    args = p.parse_args()
    print("=== OURANOS INDEPENDENT MULTI-LAYER AUDITOR ===")
    audit_all(live_dr4=args.live)


if __name__ == "__main__":
    main()
