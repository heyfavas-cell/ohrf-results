"""Exploratory (not part of the registered rule): check every run file of the 7 cases that have a not-equivalent pair against the case input with the second method.
Usage: python -I explore_case_files.py <artifact_root>"""
import sys, re
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit
from pathlib import Path
root=Path(sys.argv[1])
cases={"mod_mult_55":"fidelity_step12.qasm","vqe_uccsd_n4":"total_step8.qasm","vqe_nativegates_ibm_tket_8":"total_step5.qasm","vqe_4":"total_step11.qasm","tof_10":"total_step11.qasm","rd53_131":"total_step9.qasm","sf_274":"total_step9.qasm"}
def key(n):
    m=re.search(r'(\d+)',n); return (re.sub(r'\d+','',n), int(m.group(1)) if m else 0)
for case,sel in cases.items():
    i=(root/"benchmarks/circuits"/f"{case}.qasm").read_text()
    print("==",case,"selected",sel,"in gates",len(audit.parse_circuit(i)[1]))
    for f in sorted((root/"results_provided/runs"/case).glob("*.qasm"), key=lambda p:key(p.name)):
        t,_,rep=audit.normalised_output(i,f.read_text())
        r=audit.m2_compare(i,t)
        print("  ",f.name.ljust(22),len(audit.parse_circuit(t)[1]),r.get("m2_equal"),(round(r["m2_measure"],4) if "m2_measure" in r else r), "<-- selected" if f.name==sel else "")
