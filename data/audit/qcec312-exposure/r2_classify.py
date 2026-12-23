"""Merge Result 2's dense and random-state distances with the pair list and classify each decided pair.
3.12.0 line: fro > 1e-8 would be rejected (pyqcec.pyi 318-329; PR 1135). Dense rows also get the audit's own rule
(oracle.py 91-93): D <= 1e-9 noise; 1e-9 < D <= gate_count(original) * TOLERANCE[tool] within tolerance; above that,
outside tolerance (a wrong-output candidate under the rule). State rows have only est (~ fro, a lower bound on D).
usage (cwd = export of main's spikes): python -I -B r2_classify.py <audit-recheck dir> <out.json> <rows.jsonl>...
"""
import collections
import json
import math
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())
from spikes.qopt_audit import frozen  # noqa: E402
from spikes.qopt_audit.reduce import gate_count  # noqa: E402

rc, out = Path(sys.argv[1]), Path(sys.argv[2])
pairs = {json.loads(l)["key"]: json.loads(l) for l in open(rc / "pairs.jsonl", encoding="utf-8")}
rows = {}
for f in sys.argv[3:]:
    for l in open(f, encoding="utf-8"):
        r = json.loads(l)
        if r["key"] in rows:
            sys.exit(f"duplicate key {r['key']} in {f}")
        rows[r["key"]] = r
band = lambda q: "6-10" if q <= 10 else "11-14" if q <= 14 else "15-18" if q <= 18 else "19-22"
NUM = re.compile(r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?")


def tiny_angles(text):
    """Distinct rotation arguments in (0, 1e-3), and offsets in (0, 1e-6) from a quarter turn (the boundary values)."""
    tiny, off = set(), set()
    for args in re.findall(r"^[a-z0-9_]+\(([^)]*)\)", text, flags=re.M):
        for a in args.split(","):
            a = a.strip()
            if not re.fullmatch(r"[-+*/0-9.eEpi() ]+", a):
                continue
            try:
                v = abs(eval(a.replace("pi", repr(math.pi)), {"__builtins__": {}}))
            except Exception:  # noqa: BLE001
                continue
            r = min(v % (math.pi / 2), math.pi / 2 - v % (math.pi / 2))
            if 0 < v < 1e-3:
                tiny.add(float(f"{v:.3g}"))
            elif 0 < r < 1e-6:
                off.add(float(f"{r:.3g}"))
    return sorted(tiny), sorted(off)


table = collections.defaultdict(collections.Counter)
listed = []
missing = [k for k, p in pairs.items() if k not in rows]
for k, r in rows.items():
    p = pairs[k]
    b, tool = band(p["qubits"]), p["tool"]
    if "error" in r:
        table[(b, tool)]["error"] += 1
        listed.append({"key": k, "error": r["error"]})
        continue
    val = r.get("fro", r.get("est"))
    table[(b, tool)]["n"] += 1
    table[(b, tool)]["above_1e-12"] += val > 1e-12
    table[(b, tool)]["above_1e-9"] += val > 1e-9
    flip = val > 1e-8
    table[(b, tool)]["flip_312"] += flip
    if val > 1e-9:
        text = (rc / p["original"]).read_text(encoding="utf-8")
        item = {"key": k, "tool": tool, "qubits": p["qubits"], "kind": k.split(":")[0], "family": k.split(":")[1],
                "value": val, "method": "dense" if "fro" in r else "states", "flip_312": flip,
                "tiny": tiny_angles(text)[0], "offsets": tiny_angles(text)[1]}
        if "op" in r:
            line = gate_count(text) * frozen.TOLERANCE[tool]
            item.update(op=r["op"], offd=r["offd"], diag=r["diag"], tol_line=line,
                        rule="noise" if r["op"] <= 1e-9 else "within_tolerance" if r["op"] <= line else "OUTSIDE_tolerance")
            table[(b, tool)]["rule_" + item["rule"]] += 1
        listed.append(item)
summary = {"pairs": len(pairs), "measured": len(rows), "missing": len(missing),
           "table": {f"{b} {t}": dict(c) for (b, t), c in sorted(table.items())}}
out.write_text(json.dumps({"summary": summary, "above_1e-9": sorted(listed, key=lambda x: -x.get("value", 1))}, indent=1))
print(json.dumps(summary, indent=1))
print("above 1e-9:", len([x for x in listed if "value" in x]), "| flips at 3.12.0:", sum(x.get("flip_312", False) for x in listed),
      "| errors:", sum("error" in x for x in listed))
for x in sorted(listed, key=lambda x: -x.get("value", 1))[:25]:
    print({k: (f"{v:.3g}" if isinstance(v, float) else v) for k, v in x.items()})
