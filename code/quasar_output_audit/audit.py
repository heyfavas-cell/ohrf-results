"""Audit of Quasar's published outputs with QCEC, under the rule in PREREG.md.

Run with the pinned environment's interpreter in isolated mode, for example:
    python -I audit.py control  <artifact_root> <work_dir>
    python -I audit.py timing   <artifact_root> <work_dir>
    python -I audit.py run      <artifact_root> <work_dir>
    python -I audit.py report   <artifact_root> <work_dir> <out_dir>
The artifact is only read as text; nothing in it is executed.

Data: Quasar artifact, Zenodo 19055645, CC-BY-4.0, Yang, Raun, Tao, Gu.
"""
import ast
import csv
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAP_CPU_S = 7200.0
STOP_LAUNCH_AT = 7000.0     # stop starting new pairs a little under the cap (in-flight pairs finish)
WORKERS = 4
HARD = {"A": 150, "B": 150, "S": 90, "C": 150, "M2": 400}
COOP = {"A": 100, "B": 100, "S": 60, "C": 100}
METHOD = {"A": "alternating", "B": "zx", "S": "simulation", "C": "construction"}
EQ_LABELS = {"equivalent", "equivalent_up_to_phase", "equivalent_up_to_global_phase"}
SKIP_TOKENS = {"openqasm", "include", "qreg", "creg", "gate", "opaque", "barrier", "measure", "reset"}
GATE_RE = re.compile(r"^\s*([A-Za-z_]\w*)\s*(?:\((.*)\))?\s+(.+?)\s*;\s*$")
QREG_RE = re.compile(r"^\s*qreg\s+(\w+)\s*\[\s*(\d+)\s*\]\s*;")
OPERAND_RE = re.compile(r"(\w+)\s*\[\s*(\d+)\s*\]")


# ---------------------------------------------------------------- parsing helpers
def eval_angle(expr):
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.Name) and n.id == "pi":
            return math.pi
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            v = ev(n.operand)
            return v if isinstance(n.op, ast.UAdd) else -v
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            a, b = ev(n.left), ev(n.right)
            return a + b if isinstance(n.op, ast.Add) else a - b if isinstance(n.op, ast.Sub) \
                else a * b if isinstance(n.op, ast.Mult) else a / b
        raise ValueError("unsupported angle expression: " + expr)
    return ev(ast.parse(expr.strip(), mode="eval"))


def strip_comment(line):
    return line.split("//")[0]


def parse_circuit(text):
    """Return (regs, gates). regs: ordered list of (name, size); gates: (name, [angles], [operands])."""
    regs, gates = [], []
    for raw in text.splitlines():
        line = strip_comment(raw).strip()
        if not line:
            continue
        m = QREG_RE.match(line)
        if m:
            regs.append((m.group(1), int(m.group(2))))
            continue
        m = GATE_RE.match(line)
        if not m:
            continue
        name = m.group(1)
        if name.lower() in SKIP_TOKENS:
            continue
        angles = [eval_angle(a) for a in split_args(m.group(2))] if m.group(2) else []
        ops = [(o.group(1), int(o.group(2))) for o in OPERAND_RE.finditer(m.group(3))]
        gates.append((name.lower(), angles, ops))
    return regs, gates


def split_args(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur)
    return out


def header_lines(text):
    keep = []
    for raw in text.splitlines():
        t = strip_comment(raw).strip()
        if re.match(r"^(OPENQASM|include|qreg|creg)\b", t):
            keep.append(raw.rstrip())
    return "\n".join(keep) + "\n"


def normalised_output(in_text, out_text):
    """Prepend the input's header when the output file has none; Addendum 1: if the gates use one register
    name that the (own or prepended) header does not declare, and the header declares exactly one register,
    rename that declaration. Returns (text, header_added, repaired)."""
    added = "OPENQASM" not in out_text
    text = (header_lines(in_text) + out_text) if added else out_text
    declared = [m.group(1) for m in (QREG_RE.match(strip_comment(l).strip()) for l in text.splitlines()) if m]
    used = {m.group(1) for g in text.splitlines() if not QREG_RE.match(strip_comment(g).strip())
            for m in OPERAND_RE.finditer(strip_comment(g)) if not g.strip().lower().startswith("creg")}
    repaired = False
    if len(declared) == 1 and len(used) == 1 and next(iter(used)) not in declared:
        text = text.replace(f"qreg {declared[0]}[", f"qreg {next(iter(used))}[", 1)
        repaired = True
    return text, added, repaired


def flat_ops(regs, ops):
    """Addendum 1: qubits are identified by position (register offset + index), not by register name."""
    off, tot = {}, 0
    for n, sz in regs:
        off[n] = tot
        tot += sz
    return [off[o[0]] + o[1] for o in ops]


def circuit_stats(text):
    regs, gates = parse_circuit(text)
    cx = sum(1 for g in gates if g[0] == "cx")
    rz_odd = sum(1 for g in gates if g[0] == "rz" and g[1]
                 and abs(g[1][0] / (math.pi / 4) - round(g[1][0] / (math.pi / 4))) > 1e-9)
    used = {q for g in gates for q in flat_ops(regs, g[2])}
    max_angle = max([abs(a) for g in gates for a in g[1]] or [0.0])
    return {"regs": regs, "gates": len(gates), "cx": cx, "rz_odd": rz_odd, "used": used, "max_angle": max_angle}


# ---------------------------------------------------------------- M2 (own numpy code)
def _import_numpy():
    import numpy as np
    return np


def m2_compare(text1, text2, np_threads_note=""):
    """Dense unitary (<=11 active qubits) or 3 random states (12..20). Returns dict."""
    np = _import_numpy()
    r1, g1 = parse_circuit(text1)
    r2, g2 = parse_circuit(text2)
    g1 = [(g[0], g[1], flat_ops(r1, g[2])) for g in g1]
    g2 = [(g[0], g[1], flat_ops(r2, g[2])) for g in g2]
    used = {op for g in g1 + g2 for op in g[2]}
    order = sorted(used)
    n = len(order)
    if n > 20:
        return {"m2_status": "too_many_qubits", "n_active": n}
    for g in g1 + g2:
        if g[0] not in ("rz", "sx", "x", "cx"):
            return {"m2_status": "unsupported_gate:" + g[0], "n_active": n}
    nn = max(n, 1)
    index = {op: i for i, op in enumerate(order)}
    if n <= 11:
        cols = 2 ** nn
        init = np.eye(cols, dtype=np.complex128).reshape((2,) * nn + (cols,))
        method = "unitary"
    else:
        rng = np.random.default_rng(20261104)
        k = 3
        v = rng.standard_normal((2 ** nn, k)) + 1j * rng.standard_normal((2 ** nn, k))
        v /= np.linalg.norm(v, axis=0)
        init = v.reshape((2,) * nn + (k,))
        method = "random_states"

    sx = 0.5 * np.array([[1 + 1j, 1 - 1j], [1 - 1j, 1 + 1j]])

    def run(gates):
        st = init.copy()
        for name, ang, ops in gates:
            q = [index[o] for o in ops]
            if name == "rz":
                shape = [1] * (nn + 1)
                shape[q[0]] = 2
                ph = np.array([np.exp(-0.5j * ang[0]), np.exp(0.5j * ang[0])]).reshape(shape)
                st = st * ph
            elif name == "x":
                st = np.flip(st, axis=q[0]).copy()
            elif name == "sx":
                st = np.moveaxis(np.tensordot(sx, st, axes=([1], [q[0]])), 0, q[0])
            else:  # cx
                c, t = q
                idx = [slice(None)] * (nn + 1)
                idx[c] = 1
                sub = st[tuple(idx)]
                ta = t if t < c else t - 1
                st[tuple(idx)] = np.flip(sub, axis=ta).copy()
        return st.reshape(2 ** nn, -1)

    a, b = run(g1), run(g2)
    if method == "unitary":
        z = np.vdot(b, a)
        if abs(z) < 0.5 * a.shape[0]:
            return {"m2_status": "ok", "m2_method": method, "m2_equal": False, "m2_measure": float(np.max(np.abs(a - b))), "n_active": n}
        ph = z / abs(z)
        diff = float(np.max(np.abs(a - ph * b)))
        return {"m2_status": "ok", "m2_method": method, "m2_equal": bool(diff <= 1e-9), "m2_measure": diff, "n_active": n}
    ov = [abs(np.vdot(b[:, i], a[:, i])) for i in range(a.shape[1])]
    worst = 1.0 - min(ov)
    return {"m2_status": "ok", "m2_method": method, "m2_equal": bool(worst <= 1e-9), "m2_measure": float(worst), "n_active": n}


# ---------------------------------------------------------------- worker mode
def worker(job):
    t0 = time.perf_counter()
    kind = job["kind"]
    if kind == "qcec":
        from mqt.qcec import verify
        from mqt.qcec.pyqcec import StateType
        stage = job["stage"]
        kw = dict(method=METHOD[stage], timeout=float(COOP[stage]), parallel=False, nthreads=1)
        if stage == "S":
            kw.update(state_type=StateType.stabilizer, max_sims=22, seed=0)
        res = verify(job["p1"], job["p2"], **kw)
        label = str(res.equivalence).split(".")[-1]
        out = {"label": label}
    elif kind == "m2":
        t1 = Path(job["p1"]).read_text(encoding="utf-8", errors="ignore")
        t2 = Path(job["p2"]).read_text(encoding="utf-8", errors="ignore")
        out = m2_compare(t1, t2)
    else:
        raise SystemExit("bad job")
    out["wall"] = time.perf_counter() - t0
    out["cpu"] = time.process_time()
    print("@@RESULT@@" + json.dumps(out))


def run_job(job, hard_s):
    """Run one job in a worker process; returns dict with status, cpu charged."""
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    t0 = time.perf_counter()
    try:
        cp = subprocess.run([sys.executable, "-I", str(HERE / "audit.py"), "worker", json.dumps(job)],
                            capture_output=True, text=True, timeout=hard_s, env=env)
    except subprocess.TimeoutExpired:
        w = time.perf_counter() - t0
        return {"status": "killed", "label": "killed_hard_timeout", "wall": w, "cpu": float(hard_s)}
    w = time.perf_counter() - t0
    for line in cp.stdout.splitlines():
        if line.startswith("@@RESULT@@"):
            d = json.loads(line[len("@@RESULT@@"):])
            d["status"] = "ok"
            d["wall_total"] = w
            return d
    err = (cp.stderr or cp.stdout).strip().splitlines()[-1:] or ["no output"]
    return {"status": "error", "label": "error", "error": err[0][:300], "wall": w, "cpu": w}


# ---------------------------------------------------------------- per-pair processing
def classify(stages):
    labels = {k: v.get("label") for k, v in stages.items()}
    refuted = [k for k, l in labels.items() if l == "not_equivalent"]
    proven = [k for k in ("A", "B") if labels.get(k) in EQ_LABELS]
    if refuted:
        cls = "not_equivalent"
        conflict = bool(proven) or (labels.get("S") in EQ_LABELS)
    elif proven:
        cls, conflict = "proven_equivalent", False
    elif labels.get("S") in ("probably_equivalent",) or labels.get("S") in EQ_LABELS:
        cls, conflict = "probably_equivalent", False
    else:
        cls, conflict = "unresolved", False
    return cls, conflict


def m1_stages(p1, p2, ledger):
    stages = {}
    stages["A"] = run_job({"kind": "qcec", "stage": "A", "p1": str(p1), "p2": str(p2)}, HARD["A"])
    ledger(stages["A"]["cpu"])
    if stages["A"].get("label") not in EQ_LABELS and stages["A"].get("label") != "not_equivalent":
        stages["B"] = run_job({"kind": "qcec", "stage": "B", "p1": str(p1), "p2": str(p2)}, HARD["B"])
        ledger(stages["B"]["cpu"])
    stages["S"] = run_job({"kind": "qcec", "stage": "S", "p1": str(p1), "p2": str(p2)}, HARD["S"])
    ledger(stages["S"]["cpu"])
    return stages


def m2_stage(p1, p2, n_active, stages, ledger):
    """M2 for one pair. For >=21 active qubits it is QCEC zx + construction (not independent)."""
    if n_active <= 20:
        r = run_job({"kind": "m2", "p1": str(p1), "p2": str(p2)}, HARD["M2"])
        ledger(r["cpu"])
        if r.get("status") != "ok":
            return {"m2_status": r.get("status"), "m2_independent": True, "m2_cpu": r["cpu"], "m2_error": r.get("error", "")}
        r["m2_independent"] = True
        r["m2_cpu"] = r["cpu"]
        return r
    cpu = 0.0
    zx = stages.get("B")
    if zx is None:
        zx = run_job({"kind": "qcec", "stage": "B", "p1": str(p1), "p2": str(p2)}, HARD["B"])
        ledger(zx["cpu"]); cpu += zx["cpu"]
    co = run_job({"kind": "qcec", "stage": "C", "p1": str(p1), "p2": str(p2)}, HARD["C"])
    ledger(co["cpu"]); cpu += co["cpu"]
    lab = {"zx": zx.get("label"), "construction": co.get("label")}
    if "not_equivalent" in lab.values():
        eq = False
    elif lab["construction"] in EQ_LABELS or lab["zx"] in EQ_LABELS:
        eq = True
    else:
        eq = None
    return {"m2_status": "ok", "m2_method": "qcec_zx_construction", "m2_equal": eq, "m2_measure": json.dumps(lab),
            "m2_independent": False, "m2_cpu": cpu}


class Budget:
    def __init__(self, ledger_path):
        self.path = Path(ledger_path)
        self.lock = threading.Lock()
        self.total = 0.0
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                self.total += float(line)

    def add(self, cpu):
        with self.lock:
            self.total += cpu
            with self.path.open("a") as f:
                f.write(repr(float(cpu)) + "\n")

    def room(self):
        return self.total < STOP_LAUNCH_AT


# ---------------------------------------------------------------- pair table
def load_pairs(root, work):
    sys.path.insert(0, str(HERE))
    import select_pairs
    sel = Path(work) / "pairs_sel.csv"
    select_pairs.main(root, str(sel))
    rootp = Path(root)
    pairs = []
    pdir = Path(work) / "pairs"
    pdir.mkdir(exist_ok=True)
    for r in csv.DictReader(open(sel, newline="")):
        case, fn = r["case"], r["output_file"]
        in_text = (rootp / "benchmarks" / "circuits" / f"{case}.qasm").read_text(encoding="utf-8", errors="ignore")
        out_raw = (rootp / "results_provided" / "runs" / case / fn).read_text(encoding="utf-8", errors="ignore")
        out_text, added, repaired = normalised_output(in_text, out_raw)
        pid = f"{case}__{fn[:-5]}"
        p1, p2 = pdir / f"{pid}.in.qasm", pdir / f"{pid}.out.qasm"
        p1.write_text(in_text, encoding="utf-8")
        p2.write_text(out_text, encoding="utf-8")
        s1, s2 = circuit_stats(in_text), circuit_stats(out_text)
        used = s1["used"] | s2["used"]
        pairs.append({
            "id": pid, "case": case, "output_file": fn, "roles": r["roles"], "header_added": added, "repaired": repaired,
            "p1": str(p1), "p2": str(p2),
            "reg_in": sum(s for _, s in s1["regs"]), "reg_out": sum(s for _, s in s2["regs"]),
            "active": len(used), "gates_in": s1["gates"], "gates_out": s2["gates"],
            "cx_in": s1["cx"], "cx_out": s2["cx"], "rz_odd_in": s1["rz_odd"], "rz_odd_out": s2["rz_odd"],
            "max_angle": max(s1["max_angle"], s2["max_angle"]),
        })
    pairs.sort(key=lambda p: (p["gates_in"] + p["gates_out"], p["case"], p["output_file"]))
    return pairs


def process_pair(p, budget, do_m1=True, do_m2=True, prior=None):
    rec = dict(prior or {})
    rec.update({k: p[k] for k in ("id", "case", "output_file", "roles", "header_added", "repaired", "reg_in", "reg_out", "active",
                                   "gates_in", "gates_out", "cx_in", "cx_out", "rz_odd_in", "rz_odd_out", "max_angle")})
    cpu = rec.get("cpu_total", 0.0)
    led = lambda c: budget.add(c)
    if do_m1 and "stages" not in rec:
        stages = m1_stages(p["p1"], p["p2"], led)
        rec["stages"] = stages
        rec["m1_class"], rec["stage_conflict"] = classify(stages)
        cpu += sum(s["cpu"] for s in stages.values())
    if do_m2 and rec.get("m2", {}).get("m2_status", "none") != "ok" and "m2_equal" not in rec.get("m2", {}):
        rec["m2"] = m2_stage(p["p1"], p["p2"], p["active"], rec.get("stages", {}), led)
        cpu += rec["m2"].get("m2_cpu", 0.0)
    rec["cpu_total"] = cpu
    return rec


def want_m2_first(p, rec):
    cls = rec.get("m1_class")
    return (cls != "proven_equivalent") or p["active"] >= 12 or (p["gates_in"] >= 1000 or p["gates_out"] >= 1000) \
        or (p["rz_odd_in"] > 50 or p["rz_odd_out"] > 50)


def load_results(path):
    res = {}
    if Path(path).exists():
        for line in Path(path).read_text().splitlines():
            d = json.loads(line)
            res[d["id"]] = d
    return res


def save_result(path, rec, lock):
    with lock:
        with open(path, "a") as f:
            f.write(json.dumps(rec) + "\n")


# ---------------------------------------------------------------- positive control
def make_qasm(nq, body, reg="q"):
    return f'OPENQASM 2.0;\ninclude "qelib1.inc";\nqreg {reg}[{nq}];\n' + "".join(l + ";\n" for l in body)


def control_pairs(pairs, quasar_max_angle):
    c = []
    def add(group, name, nq, b1, b2, expect_flag=True):
        c.append({"group": group, "name": name, "t1": make_qasm(nq, b1), "t2": make_qasm(nq, b2)})
    add("C1", "crz(2.3) 0,1 vs 1,0", 2, ["crz(2.3) q[0],q[1]"], ["crz(2.3) q[1],q[0]"])
    add("C1", "crz(1.0) 0,1 vs 1,0", 2, ["crz(1.0) q[0],q[1]"], ["crz(1.0) q[1],q[0]"])
    add("C1", "swap-crz-swap vs crz (qiskit#16164)", 2, ["swap q[0],q[1]", "crz(1.0) q[0],q[1]", "swap q[0],q[1]"], ["crz(1.0) q[0],q[1]"])
    add("C2", "rz(1e17) rz(pi) rz(-1e17) vs empty", 1, ["rz(1e17) q[0]", "rz(pi) q[0]", "rz(-1e17) q[0]"], [])
    add("C2", "rz(1e16*pi) rz(pi) rz(-1e16*pi) vs empty", 1, ["rz(1e16*pi) q[0]", "rz(pi) q[0]", "rz(-1e16*pi) q[0]"], [])
    add("C2", "rz(pi) rz(-1e16*pi) vs empty", 1, ["rz(pi) q[0]", "rz(-1e16*pi) q[0]"], [])
    add("C2", "quizx rational phases vs empty", 1, ["rz(2147483647*pi/4294967295) q[0]", "rz(2147483648*pi/4294967297) q[0]"], [])
    add("C2", "crz(2*pi) vs cx (qmap)", 2, ["crz(2*pi) q[0],q[1]"], ["cx q[0],q[1]"])
    add("C2", "u3(0,1e17,0) rz(-1e17) vs rz(pi) (qbraid)", 1, ["u3(0,1e17,0) q[0]", "rz(-1e17) q[0]"], ["rz(pi) q[0]"])
    # C3: faults in real Quasar pairs
    cand = [p for p in pairs if p["cx_out"] >= 1 and p["cx_in"] >= 1
            and Path(p["p2"]).read_text().count("\nrz(") >= 2]
    cand = sorted(cand, key=lambda p: (p["gates_in"] + p["gates_out"], p["case"], p["output_file"]))[:10]
    for p in cand:
        in_text = Path(p["p1"]).read_text()
        out_text = Path(p["p2"]).read_text()
        lines = out_text.splitlines()
        def idx_first(pred):
            for i, l in enumerate(lines):
                m = GATE_RE.match(strip_comment(l))
                if m and m.group(1).lower() not in SKIP_TOKENS and pred(m):
                    return i
            return None
        i_cx = idx_first(lambda m: m.group(1).lower() == "cx")
        def rz_nonzero(m):
            if m.group(1).lower() != "rz":
                return False
            a = eval_angle(m.group(2))
            r = a % (2 * math.pi)
            return min(r, 2 * math.pi - r) > 1e-9
        i_rz = idx_first(rz_nonzero)
        i_g = idx_first(lambda m: True)
        first_q = GATE_RE.match(strip_comment(lines[i_g])).group(3).split(",")[0].strip()
        muts = {}
        if i_cx is not None:
            m = GATE_RE.match(strip_comment(lines[i_cx]))
            a, b = [s.strip() for s in m.group(3).split(",")]
            L = list(lines); L[i_cx] = f"cx {b},{a};"; muts["m1_swap_cx"] = "\n".join(L) + "\n"
        if i_rz is not None:
            L = list(lines); del L[i_rz]; muts["m2_delete_rz"] = "\n".join(L) + "\n"
        for tag, eps in (("m3_rz_1e-3", "1e-3"), ("m4_rz_1e-6", "1e-6"), ("m5_rz_1e-9", "1e-9"), ("m6_rz_1e-12", "1e-12")):
            muts[tag] = out_text.rstrip("\n") + f"\nrz({eps}) {first_q};\n"
        for tag, t in muts.items():
            c.append({"group": "C3", "name": f"{p['id']}:{tag}", "t1": in_text, "t2": t, "mutant": tag})
    # in-range flag
    for item in c:
        s = circuit_stats(item["t1"]); s2 = circuit_stats(item["t2"])
        item["max_angle"] = max(s["max_angle"], s2["max_angle"])
        item["in_range"] = item["max_angle"] <= quasar_max_angle
        regs1 = sum(x for _, x in parse_circuit(item["t1"])[0]); item["active"] = len(s["used"] | s2["used"])
    return c


def cmd_control(root, work):
    work = Path(work); work.mkdir(exist_ok=True)
    pairs = load_pairs(root, work)
    qmax = max(p["max_angle"] for p in pairs)
    items = control_pairs(pairs, qmax)
    budget = Budget(work / "cpu_ledger.txt")
    cdir = work / "control"; cdir.mkdir(exist_ok=True)
    results = []
    lock = threading.Lock()
    def one(i_item):
        i, item = i_item
        p1, p2 = cdir / f"c{i:03d}.1.qasm", cdir / f"c{i:03d}.2.qasm"
        p1.write_text(item["t1"]); p2.write_text(item["t2"])
        stages = m1_stages(p1, p2, budget.add)
        cls, conflict = classify(stages)
        s = circuit_stats(item["t1"]); s2 = circuit_stats(item["t2"])
        n_act = len(s["used"] | s2["used"])
        m2 = m2_stage(p1, p2, n_act, stages, budget.add)
        rec = {"group": item["group"], "name": item["name"], "mutant": item.get("mutant", ""), "in_range": item["in_range"],
               "max_angle": item["max_angle"], "m1_class": cls, "stage_conflict": conflict,
               "labels": {k: v.get("label") for k, v in stages.items()}, "m2": m2}
        with lock:
            results.append((i, rec))
    with ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(one, list(enumerate(items))))
    results.sort(key=lambda x: x[0])
    out = [r for _, r in results]
    (work / "control_results.json").write_text(json.dumps({"quasar_max_angle": qmax, "results": out}, indent=1))
    must = lambda r: r["group"] == "C1" or r.get("mutant") in ("m1_swap_cx", "m2_delete_rz", "m3_rz_1e-3", "m4_rz_1e-6") \
        or (r["group"] == "C2" and r["in_range"])
    miss = [r for r in out if must(r) and r["m1_class"] != "not_equivalent"]
    print("quasar max |angle|", qmax)
    for r in out:
        print(f"{r['group']:3s} {r['m1_class']:16s} stages={r['labels']} m2={r['m2'].get('m2_equal')} inrange={r['in_range']} {r['name'][:70]}")
    print("MUST-FLAG MISSES:", len(miss))
    for r in miss:
        print("  MISS", r["group"], r["name"], r["m1_class"], r["labels"])
    print("cpu charged so far:", round(budget.total, 1))


def cmd_timing_or_run(mode, root, work):
    work = Path(work)
    pairs = load_pairs(root, work)
    n = len(pairs)
    res_path = work / "results.jsonl"
    done = load_results(res_path)
    budget = Budget(work / "cpu_ledger.txt")
    lock = threading.Lock()
    idx = [min(n - 1, int(math.floor((k + 0.5) * n / 10))) for k in range(10)]
    timed_ids = [pairs[i]["id"] for i in idx] + [p["id"] for p in pairs[-3:]]
    byid = {p["id"]: p for p in pairs}
    if mode == "timing":
        targets = [byid[i] for i in dict.fromkeys(timed_ids)]
        print("timing pairs:", [t["id"] for t in targets])
    else:
        targets = [p for p in pairs]
    def work_one(p):
        if p["id"] in done and done[p["id"]].get("m2", {}).get("m2_status") == "ok":
            return
        if not budget.room():
            return
        rec = process_pair(p, budget, do_m1=True, do_m2=(mode == "timing"), prior=done.get(p["id"]))
        save_result(res_path, rec, lock)
        done[p["id"]] = rec
    if mode == "timing":
        t0 = time.perf_counter()
        with ThreadPoolExecutor(WORKERS) as ex:
            list(ex.map(work_one, targets))
        dec = [done[pairs[i]["id"]]["cpu_total"] for i in idx]
        top3 = [done[p["id"]]["cpu_total"] for p in pairs[-3:]]
        proj = (n / 10.0) * sum(dec) + sum(top3)
        print(f"decile times {[round(x,2) for x in dec]}, top3 {[round(x,2) for x in top3]}")
        print(f"N={n} projected CPU-s = {proj:.0f} (cap {CAP_CPU_S:.0f}); wall {time.perf_counter()-t0:.0f}s; ledger {budget.total:.0f}")
        (work / "timing.json").write_text(json.dumps({"n": n, "decile_cpu": dec, "top3_cpu": top3, "projected_cpu_s": proj,
                                                      "ledger_cpu_s": budget.total, "pairs": [t["id"] for t in targets]}))
        return
    # run: pass 1 = M1 for every pair in order; pass 2 = M2 in priority order
    with ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(lambda p: (None if (p["id"] in done and "stages" in done[p["id"]]) or not budget.room()
                               else _m1_only(p, budget, done, res_path, lock)), pairs))
    prio = [p for p in pairs if done.get(p["id"], {}).get("m2", {}).get("m2_status") != "ok" and "stages" in done.get(p["id"], {}) and want_m2_first(p, done[p["id"]])]
    rest = [p for p in pairs if done.get(p["id"], {}).get("m2", {}).get("m2_status") != "ok" and "stages" in done.get(p["id"], {}) and p not in prio]
    def m2_only(p):
        if not budget.room():
            return
        rec = process_pair(p, budget, do_m1=False, do_m2=True, prior=done[p["id"]])
        save_result(res_path, rec, lock)
        done[p["id"]] = rec
    with ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(m2_only, prio + rest))
    print("ledger cpu:", round(budget.total, 1), "pairs with M1:", sum(1 for r in done.values() if "stages" in r), "of", n)


def _m1_only(p, budget, done, res_path, lock):
    rec = process_pair(p, budget, do_m1=True, do_m2=False, prior=done.get(p["id"]))
    save_result(res_path, rec, lock)
    done[p["id"]] = rec


# ---------------------------------------------------------------- report
def cmd_report(root, work, out_dir):
    work, out_dir = Path(work), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pairs = load_pairs(root, work)
    # last record per id wins
    done = {}
    for line in (work / "results.jsonl").read_text().splitlines():
        d = json.loads(line); done[d["id"]] = d
    rows, counts, m2c = [], {}, {}
    for p in pairs:
        r = done.get(p["id"])
        row = {"case": p["case"], "output_file": p["output_file"], "roles": p["roles"], "header_added": p["header_added"], "repaired_register": p["repaired"],
               "qreg_in": p["reg_in"], "qreg_out": p["reg_out"], "active_qubits": p["active"],
               "gates_in": p["gates_in"], "gates_out": p["gates_out"], "cx_in": p["cx_in"], "cx_out": p["cx_out"]}
        if r is None or "stages" not in r:
            row.update({"outcome": "not_run"})
        else:
            st = r["stages"]
            row.update({"outcome": r["m1_class"], "stage_conflict": r["stage_conflict"],
                        "A_label": st["A"]["label"], "A_cpu_s": round(st["A"]["cpu"], 2),
                        "B_label": st.get("B", {}).get("label", ""), "B_cpu_s": round(st.get("B", {}).get("cpu", 0), 2),
                        "S_label": st["S"]["label"], "S_cpu_s": round(st["S"]["cpu"], 2),
                        "checker": "alternating" if st["A"]["label"] in EQ_LABELS else ("zx" if st.get("B", {}).get("label") in EQ_LABELS else
                                    ("alternating+simulation" if r["m1_class"] == "not_equivalent" else ("simulation" if r["m1_class"] == "probably_equivalent" else "none"))),
                        "qcec_time_s": round(sum(s["cpu"] for s in st.values()), 2)})
            m2 = r.get("m2")
            if m2:
                row.update({"M2_method": m2.get("m2_method", m2.get("m2_status")), "M2_equal": m2.get("m2_equal", ""),
                            "M2_measure": m2.get("m2_measure", ""), "M2_independent": m2.get("m2_independent", ""),
                            "M2_cpu_s": round(m2.get("m2_cpu", 0), 2)})
                m1eq = r["m1_class"] in ("proven_equivalent", "probably_equivalent")
                if m2.get("m2_equal") in (True, False) and r["m1_class"] in ("proven_equivalent", "not_equivalent"):
                    row["m1_m2_disagree"] = (m2["m2_equal"] != (r["m1_class"] == "proven_equivalent"))
            row["cpu_total_s"] = round(r["cpu_total"], 2)
        rows.append(row)
        counts[row["outcome"]] = counts.get(row["outcome"], 0) + 1
    fields = ["case", "output_file", "roles", "header_added", "repaired_register", "qreg_in", "qreg_out", "active_qubits", "gates_in", "gates_out",
              "cx_in", "cx_out", "outcome", "checker", "stage_conflict", "A_label", "A_cpu_s", "B_label", "B_cpu_s", "S_label", "S_cpu_s",
              "qcec_time_s", "M2_method", "M2_equal", "M2_measure", "M2_independent", "M2_cpu_s", "m1_m2_disagree", "cpu_total_s"]
    with open(out_dir / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
    cases = {}
    for r in rows:
        cases.setdefault(r["case"], []).append(r["outcome"])
    case_counts = {}
    for c, outs in cases.items():
        for k in ("not_equivalent", "unresolved", "probably_equivalent", "not_run", "proven_equivalent"):
            if k in outs:
                case_counts[k] = case_counts.get(k, 0) + 1
                break
    summary = {"pairs": len(rows), "per_pair_outcome": counts, "cases": len(cases), "per_case_worst_outcome": case_counts,
               "disagreements": sum(1 for r in rows if r.get("m1_m2_disagree")),
               "stage_conflicts": sum(1 for r in rows if r.get("stage_conflict")),
               "cpu_total_s": round(sum(r.get("cpu_total_s", 0) or 0 for r in rows), 1)}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "worker":
        worker(json.loads(sys.argv[2]))
    elif cmd == "control":
        cmd_control(sys.argv[2], sys.argv[3])
    elif cmd in ("timing", "run"):
        cmd_timing_or_run(cmd, sys.argv[2], sys.argv[3])
    elif cmd == "report":
        cmd_report(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        raise SystemExit("unknown command " + cmd)
