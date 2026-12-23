"""Exploratory, post hoc: QCEC 3.12.0 Stage A (alternating, defaults, 1 thread, timeout 100 s) on the 10 Result 4
pairs whose 'proven equivalent' rests on QCEC alone. usage: python -I -B qcec_alone_rerun.py <quasar-artifact dir>"""
import sys, os, time
import mqt.qcec as qcec
ART = sys.argv[1]
PAIRS = [('qcla_com_7', 'full_rule_step10.qasm'), ('qcla_adder_10', 'total_step10.qasm'), ('gf2^7_mult', 'total_step11.qasm'),
         ('gf2^7_mult', 'full_rule_step8.qasm'), ('adder_8', 'full_rule_step5.qasm'), ('gf2^8_mult', 'full_rule_step8.qasm'),
         ('qcla_mod_7', 'total_step7.qasm'), ('qcla_mod_7', 'total_step10.qasm'), ('gf2^9_mult', 'total_step8.qasm'),
         ('gf2^10_mult', 'total_step10.qasm')]
print('qcec', qcec.__version__)
for case, out in PAIRS:
    fin = os.path.join(ART, 'benchmarks', 'circuits', case + '.qasm')
    fout = os.path.join(ART, 'results_provided', 'runs', case, out)
    t0 = time.process_time()
    r = qcec.verify(fin, fout, method='alternating', timeout=100.0, parallel=False, nthreads=1)
    print(f'{case} {out} {r.equivalence.name} {time.process_time() - t0:.2f}s', flush=True)
