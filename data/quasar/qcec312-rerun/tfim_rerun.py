"""Exploratory, post hoc (not pre-registered): re-run Stage A of the Quasar output audit on QCEC 3.12.0
for the 9 TFIM pairs it reported as a QCEC/dense disagreement, plus 2 TFIM pairs where both methods agreed.
Question: is the disagreement QCEC issue #1134 (fixed in 3.12.0)?
Also re-runs the issue's own reproducer. Reads files only; prints a table. Seconds of compute.
usage: python -I -B tfim_rerun.py <quasar-artifact dir>
"""
import sys, os, time, json
import numpy as np
import mqt.qcec as qcec
import qiskit
from qiskit import qasm2, QuantumCircuit
from qiskit.quantum_info import Operator

ART = sys.argv[1]
PAIRS = [('TFIM_step_10_4', 'total_step10.qasm'), ('TFIM_step_20_4', 'total_step10.qasm'),
         ('TFIM_step_30_4', 'total_step10.qasm'), ('TFIM_step_40_4', 'total_step10.qasm'),
         ('TFIM_step_50_4', 'total_step10.qasm'), ('TFIM_step_60_4', 'total_step7.qasm'),
         ('TFIM_step_70_4', 'total_step7.qasm'), ('TFIM_step_80_4', 'total_step9.qasm'),
         ('TFIM_step_100_8', 'total_step7.qasm'),
         # controls: both methods agreed in the audit
         ('TFIM_step_90_4', 'total_step5.qasm'), ('TFIM_step_100_4', 'total_step5.qasm')]
print('qcec', qcec.__version__, 'qiskit', qiskit.__version__, 'numpy', np.__version__)
load = lambda p: qasm2.load(p, custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)


def dense(a, b):
    u, v = Operator(a).data, Operator(b).data
    t = np.trace(u.conj().T @ v); ph = t / abs(t)
    e = u - v / ph
    n = u.shape[0]
    rel = v @ u.conj().T / ph  # relative unitary, phase aligned
    off = rel - np.diag(np.diag(rel))
    return (np.abs(e).max(), np.linalg.norm(e, 2), np.linalg.norm(e, 'fro') / np.sqrt(n),
            np.abs(off).max(), np.abs(np.angle(np.diag(rel))).max())


print('| case | output | QCEC 3.12.0 alternating | s | max elt | op norm | Frob/sqrt(N) | max off-diag of rel | max diag phase |')
print('|---|---|---|---|---|---|---|---|---|')
for case, out in PAIRS:
    fin = os.path.join(ART, 'benchmarks', 'circuits', case + '.qasm')
    fout = os.path.join(ART, 'results_provided', 'runs', case, out)
    t0 = time.process_time()
    r = qcec.verify(fin, fout, method='alternating', timeout=100.0, parallel=False, nthreads=1)
    dt = time.process_time() - t0
    d = dense(load(fin), load(fout))
    print(f'| {case} | {out} | {r.equivalence.name} | {dt:.2f} | ' + ' | '.join(f'{x:.2e}' for x in d) + ' |', flush=True)

# issue #1134 reproducer (alternating only)
ALT = dict(run_alternating_checker=True, run_construction_checker=False, run_simulation_checker=False, run_zx_checker=False)
ref = QuantumCircuit(1); ref.h(0); ref.h(0)
for gate, theta in (('rx', 1.9e-4), ('rx', 2.1e-4), ('rz', 1e-7), ('rx', 1e-7), ('rx', 3e-8), ('rx', 1e-8)):
    cand = ref.copy(); getattr(cand, gate)(theta, 0)
    print('#1134 reproducer on 3.12.0:', gate, theta, qcec.verify(ref, cand, **ALT).equivalence.name)
