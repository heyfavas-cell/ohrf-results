"""Addendum 2, extra step (post-hoc): for the pairs whose mismatch operator is diagonal, list its phases;
for tof_10 (19 qubits) compare computational-basis inputs. Usage: python -I recheck_extra.py <artifact_root> <work_dir> <out_json>"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit, recheck_reorder as rr
from pathlib import Path
work = Path(sys.argv[2]); out = {}
for case, stem in [("mod_mult_55", "fidelity_step12"), ("rd53_131", "total_step9"), ("sf_274", "total_step9")]:
    pid = f"{case}__{stem}"
    _, g1 = rr.gates_flat((work / "pairs" / f"{pid}.in.qasm").read_text()); _, g2 = rr.gates_flat((work / "pairs" / f"{pid}.out.qasm").read_text())
    used = sorted({q for x in g1 + g2 for q in x[2]})
    A, B = rr.unitary_tensor(g1, used), rr.unitary_tensor(g2, used)
    M = A.conj().T @ B
    d = np.diag(M); ph = np.angle(d / d[0]) / np.pi
    vals, counts = np.unique(np.round(ph, 6), return_counts=True)
    off = float(np.abs(M - np.diag(d)).max())
    out[pid] = {"n_qubits": len(used), "max_offdiag_of_Uin_dagger_Uout": off,
                "distinct_relative_phases_over_pi": dict(zip([float(v) for v in vals], [int(c) for c in counts]))}
    print(pid, out[pid], flush=True)
# tof_10: computational-basis inputs
pid = "tof_10__total_step11"
_, g1 = rr.gates_flat((work / "pairs" / f"{pid}.in.qasm").read_text()); _, g2 = rr.gates_flat((work / "pairs" / f"{pid}.out.qasm").read_text())
used = sorted({q for x in g1 + g2 for q in x[2]}); n = len(used); m = {q: k for k, q in enumerate(used)}
sx = 0.5 * np.array([[1 + 1j, 1 - 1j], [1 - 1j, 1 + 1j]])
def run(gates, x):
    st = np.zeros((2,) * n, dtype=complex); st[tuple((x >> (n - 1 - k)) & 1 for k in range(n))] = 1
    st = st[..., None]
    for name, ang, qs in gates:
        q = [m[v] for v in qs]
        if name == "rz":
            sh = [1] * (n + 1); sh[q[0]] = 2; st = st * np.array([np.exp(-.5j * ang[0]), np.exp(.5j * ang[0])]).reshape(sh)
        elif name == "x": st = np.flip(st, axis=q[0]).copy()
        elif name == "sx": st = np.moveaxis(np.tensordot(sx, st, axes=([1], [q[0]])), 0, q[0])
        else:
            c, t = q; idx = [slice(None)] * (n + 1); idx[c] = 1; sub = st[tuple(idx)]; ta = t if t < c else t - 1
            st[tuple(idx)] = np.flip(sub, axis=ta).copy()
    return st.reshape(-1)
rng = np.random.default_rng(1104); res = []
for x in [0] + [int(v) for v in rng.integers(0, 2 ** n, size=4)]:
    a, b = run(g1, x), run(g2, x)
    z = np.vdot(b, a)
    res.append({"basis_input": x, "max_abs_amplitude_diff": float(np.max(np.abs(np.abs(a) - np.abs(b)))),
                "overlap_abs": float(abs(z)), "total_variation": float(0.5 * np.abs(np.abs(a) ** 2 - np.abs(b) ** 2).sum())})
out[pid] = {"basis_inputs": res}; print(pid, res)
Path(sys.argv[3]).write_text(json.dumps(out, indent=1))
