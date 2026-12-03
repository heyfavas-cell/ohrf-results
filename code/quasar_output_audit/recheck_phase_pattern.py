"""Addendum 2, extra step (post-hoc): is the diagonal mismatch a phase on one qubit, a parity, or something else? Usage: python -I recheck_phase_pattern.py <work_dir>"""
import sys, os, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recheck_reorder as rr
from pathlib import Path
work = Path(sys.argv[1])
for case, stem in [("mod_mult_55", "fidelity_step12"), ("rd53_131", "total_step9"), ("sf_274", "total_step9")]:
    pid = f"{case}__{stem}"
    _, g1 = rr.gates_flat((work / "pairs" / f"{pid}.in.qasm").read_text()); _, g2 = rr.gates_flat((work / "pairs" / f"{pid}.out.qasm").read_text())
    used = sorted({q for x in g1 + g2 for q in x[2]}); n = len(used)
    A, B = rr.unitary_tensor(g1, used), rr.unitary_tensor(g2, used)
    d = np.diag(A.conj().T @ B); r = np.angle(d / d[0]) / np.pi
    f = (np.abs(r) > 0.25).astype(int)
    a = [f[1 << (n-1-k)] ^ f[0] for k in range(n)]
    ok = all(f[x] == (f[0] ^ (sum(a[k] & ((x >> (n-1-k)) & 1) for k in range(n)) & 1)) for x in range(2**n))
    print(pid, "phase flag is affine in the input bits:", ok, "support qubits (active-set positions):", [k for k in range(n) if a[k]], "used qubits", used, "phase on flagged half (x pi):", sorted(set(np.round(r[f==1],4)))[:2], "unflagged", sorted(set(np.round(r[f==0],4)))[:2])
