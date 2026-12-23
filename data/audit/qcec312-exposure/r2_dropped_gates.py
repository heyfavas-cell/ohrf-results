"""Which small controlled rotation does each Qiskit output above 1e-8 drop? (post hoc, read-only, no QCEC call)
For every Qiskit pair whose measured distance (dense 'fro' or state 'est') is above 1e-8, count the controlled
rotations in the input and in the output whose angle is between 5e-13 and 2.5e-4 in absolute value, and list those
the output has fewer of. Angles are read as written in the archived pair files (pi expressions are evaluated).
usage: python -I -B r2_dropped_gates.py <pairs dir of the audit re-check> [folder holding the rows, default: this one]
The pairs dir holds <key with ':' replaced by '_'>.in.qasm and .out.qasm; it is not published (see README.md).
"""
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

PAIRS = Path(sys.argv[1])
HERE = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent
LO, HI = 5e-13, 2.5e-4
GATE = re.compile(r"\s*(cu1|cp|crz|crx|cry|cu|cphase|mcphase)\s*\(\s*([^)]*)\)")
NUM = re.compile(r"^[\s0-9eE.+\-*/()pi]+$")


def small_rotations(path):
    found = Counter()
    for line in path.read_text(encoding="utf-8").splitlines():
        m = GATE.match(line)
        if not m:
            continue
        for arg in m.group(2).split(","):
            if not NUM.match(arg):
                continue
            value = abs(eval(arg, {"__builtins__": {}}, {"pi": math.pi}))  # digits, pi and arithmetic only
            if LO < value < HI:
                found[(m.group(1), float(f"{value:.3g}"))] += 1
    return found


rows = [json.loads(l) for f in ("r2_dense.jsonl", "r2_states_11_18.jsonl") for l in open(HERE / f, encoding="utf-8") if l.strip()]
above = sorted((r["key"], r.get("fro", r.get("est"))) for r in rows
               if r["key"].endswith(":qiskit") and r.get("fro", r.get("est")) > 1e-8)
print("| key | distance | dropped from the input (gate angle x count) |")
print("|---|---|---|")
for key, dist in above:
    stem = key.replace(":", "_")
    a, b = small_rotations(PAIRS / f"{stem}.in.qasm"), small_rotations(PAIRS / f"{stem}.out.qasm")
    dropped = {g: n - b.get(g, 0) for g, n in a.items() if n > b.get(g, 0)}
    text = ", ".join(f"{g} {v:g} x{n}" for (g, v), n in sorted(dropped.items(), key=lambda x: -x[0][1])) or "none"
    print(f"| {key} | {dist:.3g} | {text} |")
