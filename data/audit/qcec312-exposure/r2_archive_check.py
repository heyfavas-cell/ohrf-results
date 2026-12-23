"""Read-only check of Result 2's archived re-check pairs (no QCEC call):
1. the pair list, files and 3.11.0 checks are complete and match the record's table;
2. the pair texts, normalised as the oracle writes them, are the same texts the original run checked
   (the run's QCEC work folders name each file by sha256[:16] of the normalised text);
3. the measured 3.11.0 time, by qubit band, as the cost basis for a 3.12.0 re-check.
usage (cwd = an export of main's spikes): python -I -B r2_archive_check.py <audit-recheck dir> <audit-run dir>
"""
import collections
import hashlib
import json
import os
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())
from spikes.qopt_p0.normalise import NormaliseError, normalise  # noqa: E402

RC, RUN = Path(sys.argv[1]), Path(sys.argv[2])
pairs = [json.loads(l) for l in open(RC / "pairs.jsonl", encoding="utf-8")]
checks = [json.loads(l) for f in sorted(RC.glob("checks-*.jsonl")) for l in open(f, encoding="utf-8")]
keys = [p["key"] for p in pairs]
print(f"pairs {len(pairs)}, unique keys {len(set(keys))}; checks {len(checks)}, unique {len({c['key'] for c in checks})}; "
      f"same key set: {set(keys) == {c['key'] for c in checks}}")
missing = [p["key"] for p in pairs if not (RC / p["original"]).exists() or not (RC / p["output"]).exists()]
print(f"pair files missing: {len(missing)}")
print("QCEC versions in checks:", collections.Counter(c["qcec_version"] for c in checks))
print("3.10.2 answers (old):", collections.Counter(p["old"] for p in pairs))

tool_name = {"pyzx": "PyZX", "qiskit": "Qiskit", "tket-noswaps": "tket, no swaps", "tket-swaps": "tket, swaps"}
chk = {c["key"]: c for c in checks}
table = collections.defaultdict(collections.Counter)
for p in pairs:
    a = chk[p["key"]]["answer"]
    cls = "confirmed" if a in ("equivalent", "equivalent_up_to_global_phase") else ("contradicted" if a == "not_equivalent" else "unconfirmed")
    table[tool_name[p["tool"]]][cls] += 1
print("3.11.0 table (record: PyZX 585/0/0, Qiskit 1001/0/7, tket no swaps 1115/0/7, tket swaps 1120/0/4):")
for t in sorted(table):
    print(f"  {t}: confirmed {table[t]['confirmed']}, contradicted {table[t]['contradicted']}, unconfirmed {table[t]['unconfirmed']}")

names = set()
for d in RUN.glob("shard-*/work"):
    names |= {f.stem for f in d.glob("*.qasm")}
print(f"run work files (content-addressed): {len(names)}")
hit = collections.Counter()
for p in pairs:
    for side in ("original", "output"):
        try:
            text = normalise((RC / p[side]).read_text(encoding="utf-8"))
        except NormaliseError:
            hit[(side, "strict_parse")] += 1
            continue
        hit[(side, hashlib.sha256(text.encode()).hexdigest()[:16] in names)] += 1
print("normalised pair texts found among the run's checked files:", dict(hit))

band = lambda q: "6-10" if q <= 10 else "11-14" if q <= 14 else "15-18" if q <= 18 else "19-22"
secs = collections.defaultdict(list)
for p in pairs:
    secs[band(p["qubits"])].append(chk[p["key"]]["seconds"])
allsec = [chk[k]["seconds"] for k in keys]
print(f"3.11.0 QCEC seconds: total {sum(allsec):.0f} s ({sum(allsec) / 3600:.2f} h), median {st.median(allsec):.2f}, "
      f"max {max(allsec):.1f}, calls >= 59 s: {sum(s >= 59 for s in allsec)}")
for b in ("6-10", "11-14", "15-18", "19-22"):
    v = secs[b]
    print(f"  {b} qubits: n {len(v)}, total {sum(v):.0f} s, median {st.median(v):.2f}, max {max(v):.1f}")
manifest = hashlib.sha256("".join(sorted(hashlib.sha256((RC / p[s]).read_bytes()).hexdigest() + "\n"
                                         for p in pairs for s in ("original", "output"))).encode()).hexdigest()
print(f"manifest sha256 of the 7,678 pair files (sorted per-file sha256): {manifest}")
