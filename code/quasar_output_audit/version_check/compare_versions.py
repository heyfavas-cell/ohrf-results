"""Compare two unpacked versions of the Quasar artifact (Zenodo 19055645 vs 19571754). Reads files only; runs nothing from them.

Usage: python -I compare_versions.py <old_root> <new_root> <pairs_sel_csv> <out_json>
<pairs_sel_csv> is the output of select_pairs.py on the old version (the 201 audited pairs).
"""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tree(root):
    return {str(p.relative_to(root)).replace("\\", "/"): p for p in root.rglob("*") if p.is_file()}


def main(old_root, new_root, sel_csv, out_json):
    old_root, new_root = Path(old_root), Path(new_root)
    old, new = tree(old_root), tree(new_root)
    out = {}

    # a. the 201 audited pairs
    pairs = []
    with open(sel_csv, newline="") as f:
        for r in csv.DictReader(f):
            if r["status"] == "ok":
                pairs.append((r["case"], r["output_file"]))
    status = {}
    for case, fn in pairs:
        for kind, rel in (("in", f"benchmarks/circuits/{case}.qasm"), ("out", f"results_provided/runs/{case}/{fn}")):
            if rel not in new:
                st = "missing"
            elif sha(old[rel]) == sha(new[rel]):
                st = "identical"
            else:
                st = "changed"
            status[(case, fn, kind)] = (rel, st)
    files = {v[0]: v[1] for v in status.values()}
    out["pair_rows"] = len(pairs)
    out["pair_files_unique"] = len(files)
    out["pair_file_status"] = dict(Counter(files.values()))
    out["pair_status"] = dict(Counter(
        "identical" if status[(c, f, "in")][1] == status[(c, f, "out")][1] == "identical"
        else ("missing" if "missing" in (status[(c, f, "in")][1], status[(c, f, "out")][1]) else "changed")
        for c, f in pairs))
    out["changed_or_missing_pairs"] = [
        {"case": c, "output_file": f, "input": status[(c, f, "in")][1], "output": status[(c, f, "out")][1]}
        for c, f in pairs if not (status[(c, f, "in")][1] == status[(c, f, "out")][1] == "identical")]

    # whole-tree comparison
    only_old = sorted(set(old) - set(new))
    only_new = sorted(set(new) - set(old))
    both = sorted(set(old) & set(new))
    changed = [p for p in both if sha(old[p]) != sha(new[p])]
    out["tree"] = {"files_old": len(old), "files_new": len(new), "only_in_old": len(only_old),
                   "only_in_new": len(only_new), "changed": len(changed)}

    # run files: the other (not selected) outputs
    def area(p):
        parts = p.split("/")
        if parts[0] == "results_provided" and len(parts) > 2:
            return "/".join(parts[:2])
        return parts[0] if len(parts) > 1 else "(top level)"
    by_area = defaultdict(lambda: {"changed": 0, "only_old": 0, "only_new": 0})
    for p in changed: by_area[area(p)]["changed"] += 1
    for p in only_old: by_area[area(p)]["only_old"] += 1
    for p in only_new: by_area[area(p)]["only_new"] += 1
    out["by_area"] = dict(sorted(by_area.items()))
    out["changed_files_outside_runs"] = [p for p in changed if not p.startswith("results_provided/runs/")]
    out["only_old_outside_runs"] = [p for p in only_old if not p.startswith("results_provided/runs/")]
    out["only_new_outside_runs"] = [p for p in only_new if not p.startswith("results_provided/runs/")]
    runs_changed = [p for p in changed if p.startswith("results_provided/runs/")]
    out["run_files"] = {"changed": len(runs_changed), "only_old": len([p for p in only_old if p.startswith("results_provided/runs/")]),
                        "only_new": len([p for p in only_new if p.startswith("results_provided/runs/")]),
                        "cases_with_changed_run_files": sorted({p.split("/")[2] for p in runs_changed})[:40]}

    # b. rule files
    rules = {}
    for rel in sorted(p for p in set(old) | set(new) if p.startswith("seq-eg/rules")):
        if rel in old and rel in new:
            a = old[rel].read_text(encoding="utf-8", errors="ignore").splitlines()
            b = new[rel].read_text(encoding="utf-8", errors="ignore").splitlines()
            sa, sb = Counter(a), Counter(b)
            rules[rel] = {"identical": sha(old[rel]) == sha(new[rel]), "lines_old": len(a), "lines_new": len(b),
                          "lines_only_old": sum((sa - sb).values()), "lines_only_new": sum((sb - sa).values()),
                          "examples_only_old": [x[:140] for x in list((sa - sb).elements())[:3]],
                          "examples_only_new": [x[:140] for x in list((sb - sa).elements())[:3]]}
        else:
            rules[rel] = {"present_in": "old" if rel in old else "new"}
    out["rule_files"] = rules
    Path(out_json).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("pair_rows", "pair_files_unique", "pair_file_status", "pair_status", "tree",
                                          "run_files", "changed_files_outside_runs", "only_old_outside_runs",
                                          "only_new_outside_runs")}, indent=1))
    print("rule files:", json.dumps({k: {x: v[x] for x in v if not x.startswith("examples")} for k, v in rules.items()}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
