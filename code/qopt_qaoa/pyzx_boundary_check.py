"""P0g threat 11 check by run (step 0; not counted). PyZX 0.10.7, arm C's pin, inside the arm C image, no network.

PR #594 (fixes #593, released in 0.10.9) reports 11 of 400 random CNOT_HAD_PHASE_circuit circuits extracted wrong when
a simplification is followed by to_graph_like and extract_circuit. Arm C's pyzx passes (spikes/qopt_qaoa/passes.py,
_pyzx_direct) never call to_graph_like: to_graph, full_reduce or clifford_simp, then extract_circuit.

Two paths per circuit and simplification, each output compared with its input by tensor (global phase ignored):
  lab:     simp, extract_circuit                 (arm C's path; expected 0 wrong)
  control: simp, to_graph_like, extract_circuit  (the PR's path; should catch the bug if 0.10.7 carries it)
Plus the PR's own unit case (H on q0, T on q1, full_reduce), on both paths.
The PR does not give its circuit sizes, so these are ours: seed s, 2 + s % 4 qubits, depth 10 + (7 s) % 31.

    docker run --rm --network none -v <repo>:/repo:ro ohrf-p0g-armc:p0e-pins python -I /repo/spikes/qopt_qaoa/pyzx_boundary_check.py <out.jsonl>
"""
import json, random, sys
import pyzx as zx
from pyzx.simplify import to_graph_like

SIMPS = {"full_reduce": zx.full_reduce, "clifford_simp": zx.clifford_simp, "id_simp": zx.id_simp}


def run(c, simp, control):
    try:
        g = c.to_graph()
        SIMPS[simp](g)
        if control:
            to_graph_like(g)
        out = zx.extract_circuit(g.copy())
        return "equal" if zx.compare_tensors(c, out, preserve_scalar=False) else "WRONG"
    except Exception as e:
        return f"error: {type(e).__name__}: {str(e)[:120]}"


def main(path):
    rows, tally = [], {}
    unit = zx.Circuit(2)
    unit.add_gate("HAD", 0)
    unit.add_gate("T", 1)
    cases = [("unit-H-q0-T-q1", unit)]
    for s in range(400):
        random.seed(s)
        q, d = 2 + s % 4, 10 + (7 * s) % 31
        cases.append((f"seed-{s}-q{q}-d{d}", zx.generate.CNOT_HAD_PHASE_circuit(qubits=q, depth=d, p_had=0.2, p_t=0.2)))
    for name, c in cases:
        for simp in (["full_reduce"] if name.startswith("unit") else SIMPS):
            for control in (False, True):
                r = run(c.copy(), simp, control)
                key = ("control" if control else "lab", simp, "unit" if name.startswith("unit") else "random")
                tally.setdefault(key, {}).setdefault(r.split(":")[0], 0)
                tally[key][r.split(":")[0]] += 1
                rows.append({"case": name, "simp": simp, "path": key[0], "result": r})
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))
    print("pyzx", zx.__version__)
    for k in sorted(tally):
        print(k, tally[k])


if __name__ == "__main__":
    main(sys.argv[1])
