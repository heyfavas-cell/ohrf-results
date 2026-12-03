"""Select the published input/output pairs from the unpacked Quasar artifact.

Selection mirrors the artifact's own scripts/benchmark_select_best.py (CC-BY-4.0,
Yang, Raun, Tao, Gu): for every case, among all .qasm files in
results_provided/runs/<case>/, the output with the fewest cx gates, the output
with the fewest total gates and the output with the highest modelled fidelity are
the ones behind the headline numbers. Ties break on file size, then file name.
The input is benchmarks/circuits/<case>.qasm.

Usage: python -I select_pairs.py <artifact_root> <out_csv>
Reads files only; runs nothing from the artifact.
"""
import csv, math, re, sys
from pathlib import Path

ERROR_RATES = {"cx": 7.571e-3, "x": 2.411e-4, "sx": 2.411e-4, "z": 0.0, "rz": 0.0}
LEAD = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\b")
CXT = re.compile(r"\bcx\b", re.IGNORECASE)
SKIP = {"openqasm", "include", "qreg", "creg", "gate", "opaque", "barrier", "measure", "reset"}


def strip_comments(path):
    out, in_block = [], False
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines(True):
        i, buf = 0, []
        while i < len(line):
            if in_block:
                j = line.find("*/", i)
                if j == -1:
                    i = len(line); continue
                in_block = False; i = j + 2; continue
            if line.startswith("//", i):
                break
            if line.startswith("/*", i):
                in_block = True; i += 2; continue
            buf.append(line[i]); i += 1
        out.append("".join(buf))
    return out


def analyze(path):
    lines = strip_comments(path)
    cx = len(CXT.findall("\n".join(lines).lower()))
    total, logf = 0, 0.0
    for line in lines:
        s = line.strip()
        if not s:
            continue
        m = LEAD.match(s)
        if not m:
            continue
        tok = m.group(1).lower()
        if tok in SKIP:
            continue
        total += 1
        e = ERROR_RATES.get(tok, 0.0)
        if e:
            logf += math.log1p(-e)
    return cx, total, logf


def best(items, key_val):
    # items: list of (val, path); key mirrors the artifact: (val, size, name), smaller wins
    return min(items, key=lambda it: (key_val(it[0]), it[1].stat().st_size, it[1].name))[1]


def main(root, out_csv):
    root = Path(root)
    runs = root / "results_provided" / "runs"
    inputs = root / "benchmarks" / "circuits"
    allowed = []
    with (root / "results_provided" / "compare.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            allowed.append(Path(row["file"].strip()).stem)
    rows = []
    for case in sorted(p.stem for p in inputs.glob("*.qasm")):
        d = runs / case
        files = sorted(d.glob("*.qasm")) if d.is_dir() else []
        if not files:
            rows.append([case, "", "", "", "", "no_run_dir_or_files", case in allowed]); continue
        met = {p: analyze(p) for p in files}
        b_cx = best([(met[p][0], p) for p in files], lambda v: v)
        b_tot = best([(met[p][1], p) for p in files], lambda v: v)
        b_fid = best([(met[p][2], p) for p in files], lambda v: -v)
        sel = {}
        for role, p in (("best_cx", b_cx), ("best_total", b_tot), ("best_fidelity", b_fid)):
            sel.setdefault(p.name, []).append(role)
        for name, roles in sel.items():
            rows.append([case, name, "+".join(roles), met[d / name][0], met[d / name][1], "ok", case in allowed])
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["case", "output_file", "roles", "out_cx", "out_total", "status", "in_compare_csv"])
        w.writerows(rows)
    print(len(rows), "rows")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
