"""P0g counted run (docs/plans/P0g-small-qaoa-confirm.md): fresh QAOA circuits at 5 to 7 qubits, arms C, G and P.

    python -m spikes.qopt_qaoa.p0g select --block-hash <64 hex> --out <run dir>    circuits from the seed (arm C image)
    python -m spikes.qopt_qaoa.p0g check  --run <run dir> [--dry] [--regen]        the pre-tag gate, PASS or FAIL per line
    python -m spikes.qopt_qaoa.p0g run    --run <run dir> [--dry] [--resume]       controls, then the arms, one job at a time
    python -m spikes.qopt_qaoa.p0g score  --run <run dir>                          the rule of plan section 5

`select` runs the generator inside the arm C image (Qiskit 2.5.2, networkx 3.7, as P0e made its circuits), so the
circuits do not depend on the host's packages. `run` refuses to start unless the gate passes (a dry run skips the tag
lines and marks every record DRY) and the positive controls pass. Every arm runs in its own container, 1 CPU and 4 GB,
no network, inputs read-only. Every output is checked on the host with the QSymb re-test grader (QCEC 3.12.0): C and P
in exact mode, G in approximate mode at 1e-8. An output that does not pass scores its input's CNOT count. Records are
appended one line per circuit and arm; `--resume` skips the pairs already recorded and changes nothing else. Nothing
here reads a result to choose anything.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PLAN = "docs/plans/P0g-small-qaoa-confirm.md"
TAG = "p0g-prereg"
SIZES = (5, 6, 7)
PER_SIZE = 8
KINDS_BY_SIZE = {5: ("erdos_renyi",), 6: ("regular3", "erdos_renyi"), 7: ("regular4", "erdos_renyi")}
DEPTHS = (1, 2, 3, 4)
BUDGET_S = 300
CPUS, MEM_GB = 1, 4
KILL_GRACE_S = 120
STOP_CORE_HOURS = 8.0
MIN_COMPLETE = 20
G_THRESHOLD = 1e-8
IMAGES = {
    "C": ("ohrf-p0g-armc:p0e-pins", "sha256:9ea55f8b45b0ac5d6eff3f923cfb4fb6225c1a69b799a2fcebf533f6c7445395"),
    "G": ("ohrf-wisq:97c12a5", "sha256:d1fc9713d1fe6d872cdb0682028a4a92c9c0ed51a0a7dce72e4ca725ec0ac81b"),
    "P": ("ohrf-phasepoly:03c278f", "sha256:21515ec9d5facdc29ea51647db43cb7a925a961d8011873c27bb91ed930130a5"),
}
P_ROUNDS = ('[{"method":"row_heap","rotation_merging_mode":"advanced_rotation_merging","heap_size":1000,'
            '"ends_checked":1000,"group_size":1}]')
ARMS = ("C", "G", "P")
# Files whose content the tag fixes: a change after the tag stops the run (gate line `tagged_files_unchanged`).
TAGGED = (PLAN, "spikes/qopt_qaoa/p0g.py", "spikes/qopt_qaoa/search_config.json", "spikes/qopt_qaoa/search_config.sha256",
          "spikes/qopt_qaoa/worker.py", "spikes/qopt_qaoa/search.py", "spikes/qopt_qaoa/passes.py",
          "spikes/qopt_qaoa/make_qaoa.py", "spikes/qopt_qaoa/frozen.py", "spikes/qopt_p0/guoq_inputs.py",
          "spikes/qsymb_retest/grader.py", "spikes/qsymb_retest/config.py", "spikes/qsymb_retest/fixtures.py",
          "spikes/qsymb_retest/controls_check.py", "spikes/qopt_qaoa/container/p0e-candidate.Dockerfile",
          "spikes/qopt_qaoa/container/phasepoly.Dockerfile")
CGROUP = "grep usage_usec /sys/fs/cgroup/cpu.stat; echo PEAK $(cat /sys/fs/cgroup/memory.peak 2>/dev/null)"
THREADS = " ".join(f"{k}=1" for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                                      "NUMEXPR_NUM_THREADS", "RAYON_NUM_THREADS"))


# ---------------------------------------------------------------- circuits (plan section 3)

def derive_seed(block_hash: str) -> int:
    """The QSymb re-test rule: the last 8 hex digits of the block hash (the leading digits are always zero)."""
    h = block_hash.strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", h):
        raise ValueError("block hash must be 64 hex digits")
    return int(h[-8:], 16)


def cases() -> list[tuple[int, str, int, int]]:
    """(size, kind, depth, replicate) for the 24 circuits. Slot i (0 to 7) of a size gets depth DEPTHS[i % 4], kind
    kinds[(i + i // 4) % K] and replicate i // 4: every depth twice per size, the kinds as even as 8 allows.
    Size 5: erdos_renyi at depths 1 to 4, twice. Size 6: regular3 and erdos_renyi at every depth. Size 7: regular4 and
    erdos_renyi at every depth. (No regular4 at size 6: the 4-regular graph on 6 nodes is one graph up to relabelling,
    with 15 labellings, and P0e used 14 of them, so the freshness rule cannot fill it.)"""
    out = []
    for n in SIZES:
        kinds = KINDS_BY_SIZE[n]
        for i in range(PER_SIZE):
            out.append((n, kinds[(i + i // 4) % len(kinds)], DEPTHS[i % 4], i // 4))
    return out


def name_of(case) -> str:
    n, kind, depth, rep = case
    return f"p0g-{n}-{kind}-p{depth}-r{rep}"


def case_seed(case, seed: int) -> int:
    n, kind, depth, rep = case
    return int(hashlib.sha256(f"p0g:{n}:{kind}:{depth}:{rep}:{seed}".encode()).hexdigest()[:8], 16)


def _edges(g) -> tuple:
    return tuple(sorted(tuple(sorted(e)) for e in g.edges()))


def p0e_graphs() -> set:
    """Every (size, edge set) P0e used, held-out and development, for the freshness rule."""
    from spikes.qopt_qaoa import make_qaoa
    return {(c.size, make_qaoa.graph_of(c)) for s in make_qaoa.SETS for c in make_qaoa.cases(s)}


def draw_graphs(seed: int, taken: set) -> dict:
    """Graphs in case order; a draw that misses a node, or repeats a P0e graph or an earlier P0g graph of the same
    size, is redrawn from the next sub-seed."""
    import networkx as nx
    from spikes.qopt_qaoa import frozen
    used, out = set(taken), {}
    for case in cases():
        n, kind, _, _ = case
        for sub in range(100000):
            s = case_seed(case, seed) + sub
            g = (nx.random_regular_graph(int(kind[-1]), n, seed=s) if kind.startswith("regular")
                 else nx.gnp_random_graph(n, frozen.ER_MEAN_DEGREE / (n - 1), seed=s))
            e = _edges(g)
            if {q for x in e for q in x} == set(range(n)) and (n, e) not in used:
                used.add((n, e))
                out[case] = (e, sub)
                break
        else:
            raise RuntimeError(f"no free graph for {name_of(case)}")
    return out


def circuit_text(case, seed: int, edges) -> str:
    """P0e's QAOA layer structure (make_qaoa.generate) with this case's seed."""
    from qiskit import QuantumCircuit, qasm2, transpile
    from spikes.qopt_p0.make_circuits import QELIB1
    from spikes.qopt_qaoa import frozen
    n, _, depth, _ = case
    rng = random.Random(case_seed(case, seed))
    lo, hi = frozen.ANGLE_RANGE
    layers = [(rng.uniform(lo, hi), rng.uniform(lo, hi)) for _ in range(depth)]
    qc = QuantumCircuit(n)
    qc.h(range(n))
    for gamma, beta in layers:
        for a, b in edges:
            qc.cx(a, b)
            qc.rz(2 * gamma, b)
            qc.cx(a, b)
        for q in range(n):
            qc.rx(2 * beta, q)
    return qasm2.dumps(transpile(qc, basis_gates=QELIB1, optimization_level=0))


def run_order(names: list[str], seed: int) -> list[str]:
    return sorted(names, key=lambda x: hashlib.sha256(f"{seed}:{x}".encode()).hexdigest())


def write_selection(block_hash: str, out: str) -> dict:
    """Inside the arm C image: the 24 circuits, G's rebased inputs and selection.json with every hash."""
    import qiskit
    from spikes.qopt_p0.guoq_inputs import rebase
    from spikes.qopt_qaoa.make_qaoa import text_hash
    seed = derive_seed(block_hash)
    root = Path(out)
    (root / "circuits").mkdir(parents=True, exist_ok=True)
    graphs = draw_graphs(seed, p0e_graphs())
    circuits = {}
    for case in cases():
        edges, sub = graphs[case]
        text = circuit_text(case, seed, edges)
        rebased = rebase(text)
        name = name_of(case)
        (root / "circuits" / f"{name}.qasm").write_text(text, encoding="utf-8", newline="\n")
        (root / "circuits" / f"{name}.rebased.qasm").write_text(rebased, encoding="utf-8", newline="\n")
        circuits[name] = {"size": case[0], "kind": case[1], "depth": case[2], "replicate": case[3],
                          "case_seed": case_seed(case, seed), "sub_seed": sub, "edges": [list(e) for e in edges],
                          "input_cx": cx(text), "sha": text_hash(text),
                          "rebased_sha": hashlib.sha256(rebased.encode()).hexdigest()}
    sel = {"block_hash": block_hash.strip().lower(), "seed": seed, "qiskit": qiskit.__version__,
           "order": run_order(list(circuits), seed), "circuits": circuits}
    (root / "selection.json").write_text(json.dumps(sel, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return sel


# ---------------------------------------------------------------- containers

def cx(text: str) -> int:
    return sum(1 for l in text.splitlines() if l.strip().startswith("cx "))


def _posix(p: Path) -> str:
    return Path(p).resolve().as_posix()


def docker(name: str, mounts: list, image: str, inner: str, kill_s: float, cpus: int = CPUS, mem_gb: int = MEM_GB):
    cmd = ["docker", "run", "--rm", "--name", name, "--label", "ohrf-p0g", "--network", "none", "--cpus", str(cpus),
           "--memory", f"{mem_gb}g"]
    for host, cont, mode in mounts:
        cmd += ["-v", f"{_posix(host)}:{cont}:{mode}"]
    cmd += [image, "sh", "-c", f"{inner}; {CGROUP}"]
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=kill_s)
        code, out = p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired as e:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        raw = e.stdout or b""
        code, out = "killed", raw.decode(errors="replace") if isinstance(raw, bytes) else raw
    return code, out, round(time.monotonic() - t0, 1)


def cgroup_numbers(out: str):
    usec = re.search(r"usage_usec (\d+)", out)
    peak = re.search(r"PEAK (\d+)", out)
    return (int(usec.group(1)) / 1e6 if usec else None), (int(peak.group(1)) / 2**30 if peak else None)


def search_spec(case_name: str, budget_s: int = BUDGET_S) -> dict:
    """P0e's frozen candidate: the `search` block of search_config.json, unchanged."""
    cfg = json.loads((REPO / "spikes/qopt_qaoa/search_config.json").read_text(encoding="utf-8"))["search"]
    return {"job": "search", "set": "p0g", "case": case_name, "budget": budget_s, "out_dir": "/out/props",
            "seed": cfg["seed"], "beam": cfg["beam"], "max_steps": cfg["max_steps"], "proposals": cfg["proposals"],
            "order": cfg["order"]}


def c_worker(qasm_path: str, spec_path: str, result_path: str) -> None:
    """Inside the arm C image: P0e's worker search on a P0g circuit (worker.run_search with the circuit as text)."""
    from spikes.qopt_p0.harness import strip_measurements
    from spikes.qopt_qaoa import passes, worker
    original = strip_measurements(Path(qasm_path).read_text(encoding="utf-8"))
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    result = worker.run_search(spec, start_text=(original, passes.to_basis(original)))
    Path(result_path).write_text(json.dumps(result), encoding="utf-8")


def run_arm(arm: str, name: str, circ: Path, work: Path, budget_s: int = BUDGET_S) -> tuple:
    """One arm on one circuit. Returns (exit, container output, wall seconds, output files best first)."""
    work.mkdir(parents=True, exist_ok=True)
    image = IMAGES[arm][0]
    cname = f"p0g-{arm.lower()}-{name}"[:60]
    if arm == "C":
        (work / "spec.json").write_text(json.dumps(search_spec(name, budget_s)), encoding="utf-8", newline="\n")
        inner = (f"cd /tmp && env PYTHONPATH=/repo PYTHONDONTWRITEBYTECODE=1 {THREADS} python -c "
                 f"\"from spikes.qopt_qaoa.p0g import c_worker; c_worker('/in/{name}.qasm', '/out/spec.json', "
                 f"'/out/result.json')\"; echo EXIT $?")
        mounts = [(REPO, "/repo", "ro"), (circ, "/in", "ro"), (work, "/out", "rw")]
    elif arm == "G":
        inner = (f"cd /tmp && wisq /in/{name}.rebased.qasm --mode opt --target_gateset IBMN --optimization_objective "
                 f"TWO_Q --opt_timeout {budget_s} --output_path /out/{name}.qasm; echo EXIT $?")
        mounts = [(circ, "/in", "ro"), (work, "/out", "rw")]
    else:
        inner = (f"cd /opt/phasepoly && timeout -s KILL {budget_s} python scripts/run_phasepoly_one.py --circuit-name "
                 f"{name} --input-qasm /in/{name}.qasm --output-dir /tmp/out --tag p0g --log-path /tmp/log.txt "
                 f"--rounds-json '{P_ROUNDS}' --timeout {budget_s} --hard-timeout {budget_s}; echo EXIT $?; "
                 # only a .qasm that P wrote under /tmp/out; with none, `ls -t` alone would list the working folder
                 f"fs=$(find /tmp/out -name '*.qasm' 2>/dev/null); f=''; "
                 f"if [ -n \"$fs\" ]; then f=$(ls -t $fs | grep -i best | head -1); "
                 f"[ -z \"$f\" ] && f=$(ls -t $fs | head -1); fi; "
                 f"[ -n \"$f\" ] && case \"$f\" in /tmp/out/*.qasm) cp \"$f\" /out/{name}.qasm;; esac; true")
        mounts = [(circ, "/in", "ro"), (work, "/out", "rw")]
    code, out, wall = docker(cname, mounts, image, inner, budget_s + KILL_GRACE_S)
    (work / "container.log").write_text(out[-20000:], encoding="utf-8")
    if arm == "C":
        res = work / "result.json"
        props = json.loads(res.read_text(encoding="utf-8"))["proposals"] if res.exists() else []
        files = [(work / "props" / Path(p["file"]).name, p) for p in props]
    else:
        f = work / f"{name}.qasm"
        files = [(f, None)] if f.exists() else []
    return code, out, wall, files


# ---------------------------------------------------------------- one record

def record(arm: str, name: str, original: str, code, out: str, wall: float, files: list, check, dry: bool) -> dict:
    """Grade an arm's output(s) and build its record. C: proposals best first, the first that passes is the output."""
    from spikes.qsymb_retest import config
    mode, thr = (config.APPROXIMATE, G_THRESHOLD) if arm == "G" else (config.EXACT, None)
    cpu_s, peak = cgroup_numbers(out)
    m = re.search(r"EXIT (\d+)", out)
    row = {"circuit": name, "arm": arm, "dry": dry, "exit": code, "inner_exit": int(m.group(1)) if m else None,
           "wall_s": wall, "cpu_s": round(cpu_s, 1) if cpu_s is not None else None,
           "peak_gb": round(peak, 3) if peak is not None else None, "input_cx": cx(original), "mode": mode,
           "tried": 0, "out_cx": None, "cls": config.NO_OUTPUT, "verdict": None, "dense": None, "path": None}
    if arm == "P":
        row["stopped_by"] = "hard kill" if row["inner_exit"] in (124, 137) or code == "killed" else "search bounds"
    t0 = time.monotonic()
    for path, meta in files:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        g = check(original, text, mode=mode, threshold=thr)
        row["tried"] += 1
        row.update(cls=g.get("cls"), verdict=g.get("verdict"), dense=(g.get("dense") or {}).get("projective_distance"),
                   out_cx=cx(text), path=meta["path"] if meta else None)
        if g.get("cls") in config.PASSES:
            break
    row["check_s"] = round(time.monotonic() - t0, 1)
    row["passed"] = row["cls"] in config.PASSES
    row["score_cx"] = row["out_cx"] if row["passed"] else row["input_cx"]
    return row


# ---------------------------------------------------------------- gate (plan section 8, step 5)

def git(*args):
    p = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
    return p.returncode, p.stdout.strip()


def image_id(image: str) -> str | None:
    p = subprocess.run(["docker", "image", "inspect", image, "--format", "{{.Id}}"], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def gate(run_dir: Path, dry: bool, *, images=image_id, regen=None) -> list[tuple[str, bool, str]]:
    from spikes.qsymb_retest import controls_check
    lines = []
    if dry:
        for key in ("tag_exists", "tagged_files_unchanged", "tag_is_ancestor_of_head"):
            lines.append((key, True, "skipped (dry)"))
    else:
        code, _ = git("rev-parse", "-q", "--verify", f"refs/tags/{TAG}")
        lines.append(("tag_exists", code == 0, TAG))
        bad = []
        for f in TAGGED:
            c1, tagged = git("rev-parse", f"{TAG}:{f}")
            c2, now = git("hash-object", f)
            if c1 or c2 or tagged != now:
                bad.append(f)
        lines.append(("tagged_files_unchanged", code == 0 and not bad,
                      "changed or missing: " + ", ".join(bad) if bad else f"{len(TAGGED)} files as tagged"))
        c3, _ = git("merge-base", "--is-ancestor", TAG, "HEAD")
        lines.append(("tag_is_ancestor_of_head", code == 0 and c3 == 0, ""))
    sha = hashlib.sha256((REPO / "spikes/qopt_qaoa/search_config.json").read_bytes()).hexdigest()
    rec = (REPO / "spikes/qopt_qaoa/search_config.sha256").read_text(encoding="utf-8").split()[0]
    lines.append(("candidate_config_frozen", sha == rec, f"search_config.json sha256 {sha[:16]}"))
    for arm, (img, want) in IMAGES.items():
        got = images(img)
        lines.append((f"image_{arm}", got == want, f"{img} {got[:19] if got else 'missing'}"))
    ok, detail = controls_check.check((REPO / PLAN).read_text(encoding="utf-8"))
    lines.append(("controls_complete", ok, detail))
    selp = Path(run_dir) / "selection.json"
    if not selp.exists():
        lines.append(("selection", False, "no selection.json (run `select` first)"))
        return lines
    sel = json.loads(selp.read_text(encoding="utf-8"))
    try:
        seed_ok = derive_seed(sel["block_hash"]) == sel["seed"]
    except (KeyError, ValueError):
        seed_ok = False
    lines.append(("seed_from_block_hash", seed_ok, f"seed {sel.get('seed')}"))
    names = [name_of(c) for c in cases()]
    lines.append(("selection_cases", sorted(sel.get("circuits", {})) == sorted(names) and
                  sel.get("order") == run_order(names, sel.get("seed", -1)), f"{len(sel.get('circuits', {}))} circuits"))
    from spikes.qopt_qaoa.make_qaoa import text_hash
    circ = Path(run_dir) / "circuits"
    files_ok = all((circ / f"{n}.qasm").exists() and (circ / f"{n}.rebased.qasm").exists()
                   and text_hash((circ / f"{n}.qasm").read_text(encoding="utf-8")) == v["sha"]
                   and hashlib.sha256((circ / f"{n}.rebased.qasm").read_bytes()).hexdigest() == v["rebased_sha"]
                   for n, v in sel.get("circuits", {}).items())
    lines.append(("selection_files_match", files_ok, "every circuit and rebased input matches its hash"))
    if regen is not None:
        again = regen(sel["block_hash"])
        lines.append(("selection_reproduces", again == sel["circuits"], "regenerated in the arm C image"))
    return lines


def select_in_image(block_hash: str, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    inner = (f"cd /tmp && env PYTHONPATH=/repo PYTHONDONTWRITEBYTECODE=1 python -c \"from spikes.qopt_qaoa.p0g import "
             f"write_selection; write_selection('{block_hash.strip().lower()}', '/out')\"; echo EXIT $?")
    _, text, _ = docker(f"p0g-select-{int(time.time())}", [(REPO, "/repo", "ro"), (out, "/out", "rw")],
                        IMAGES["C"][0], inner, 900)
    if "EXIT 0" not in text:
        raise RuntimeError(f"selection failed: {text[-1500:]}")


def regen_in_image(block_hash: str) -> dict:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        select_in_image(block_hash, Path(tmp))
        return json.loads((Path(tmp) / "selection.json").read_text(encoding="utf-8"))["circuits"]


# ---------------------------------------------------------------- the run

def _rows(records: Path) -> list[dict]:
    if not records.exists():
        return []
    return [json.loads(l) for l in records.read_text(encoding="utf-8").splitlines() if l.strip()]


def core_hours(records: Path) -> float:
    return sum((r.get("cpu_s") or r.get("wall_s") or 0) + (r.get("check_s") or 0) for r in _rows(records)) / 3600


def run(run_dir: Path, dry: bool, resume: bool, *, arm_runner=run_arm, check=None, controls=None, budget_s=BUDGET_S,
        only: list | None = None) -> str:
    if check is None:
        from spikes.qsymb_retest.grader import check_texts as check
    run_dir = Path(run_dir)
    records = run_dir / "records.jsonl"
    if records.exists() and not resume:
        raise SystemExit("records.jsonl exists: use --resume to continue; a started run is never started again")
    if controls is None:
        from spikes.qsymb_retest.fixtures import run_fixtures as controls
    ok, rows = controls()
    (run_dir / "controls.json").write_text(json.dumps({"ok": ok, "rows": rows}, indent=1), encoding="utf-8", newline="\n")
    if not ok:
        raise SystemExit("STOP: a positive control failed; no arm was started (controls.json)")
    sel = json.loads((run_dir / "selection.json").read_text(encoding="utf-8"))
    done = {(r["circuit"], r["arm"]) for r in _rows(records)}
    for name in sel["order"]:
        if only and name not in only:
            continue
        original = (run_dir / "circuits" / f"{name}.qasm").read_text(encoding="utf-8")
        for arm in ARMS:
            if (name, arm) in done:
                continue
            if core_hours(records) >= STOP_CORE_HOURS:
                return _status(run_dir, f"stopped: compute cap reached ({STOP_CORE_HOURS} core-hours)")
            code, out, wall, files = arm_runner(arm, name, run_dir / "circuits", run_dir / "work" / name / arm.lower(),
                                                budget_s)
            row = record(arm, name, original, code, out, wall, files, check, dry)
            with open(records, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(row) + "\n")
            print(json.dumps(row), flush=True)
    return _status(run_dir, "finished")


def _status(run_dir: Path, text: str) -> str:
    (Path(run_dir) / "status.txt").write_text(text + "\n", encoding="utf-8", newline="\n")
    return text


# ---------------------------------------------------------------- the rule (plan section 5)

def score(records: list[dict], sizes: dict, status: str = "") -> dict:
    from spikes.qopt_p0.portfolio import bootstrap_ci, geomean_ratio
    from spikes.qopt_qaoa import frozen
    by = {}
    for r in records:
        by.setdefault(r["circuit"], {})[r["arm"]] = r
    complete = sorted(n for n, a in by.items() if all(x in a for x in ARMS))

    def stats(first, second, names):
        pr = [(by[n][first]["score_cx"], by[n][second]["score_cx"]) for n in names]
        if not pr:
            return None
        lo, hi = bootstrap_ci(pr, seed=frozen.BOOTSTRAP_SEED, n=frozen.BOOTSTRAP_N)
        return {"ratio": round(geomean_ratio(pr), 6), "ci95": [lo, hi], "n": len(pr)}

    out = {"circuits_complete": len(complete), "dry": any(r.get("dry") for r in records),
           "core_seconds": {a: round(sum((r.get("cpu_s") or 0) for r in records if r["arm"] == a), 1) for a in ARMS},
           "check_failures": {a: sum(1 for r in records if r["arm"] == a and not r["passed"]) for a in ARMS},
           "c_failures_ending_in_pyzx": sum(1 for r in records if r["arm"] == "C" and not r["passed"] and r.get("path")
                                            and r["path"][-1].startswith("z-")),
           "p_hard_kills": sum(1 for r in records if r["arm"] == "P" and r.get("stopped_by") == "hard kill")}
    if status.startswith("stopped"):
        out["outcome"] = f"not reached: {status}; {len(complete)} of 24 circuits finished all three arms"
        return out
    if len(complete) < MIN_COMPLETE:
        out["outcome"] = f"not reached: {len(complete)} of 24 circuits finished all three arms (need {MIN_COMPLETE})"
        return out
    out["primary_C_over_G"] = stats("G", "C", complete)
    out["P_over_C"] = stats("C", "P", complete)
    out["P_over_G"] = stats("G", "P", complete)
    out["outcome"] = "pass" if out["primary_C_over_G"]["ci95"][1] < 1.0 else "null"
    out["kill_line"] = out["P_over_C"]["ci95"][1] < 1.0 and out["P_over_G"]["ci95"][1] < 1.0
    if out["kill_line"]:
        out["kill_text"] = "a specialist optimizer beats both at this size"
    out["secondary_per_size"] = {str(n): stats("G", "C", [c for c in complete if sizes[c] == n]) for n in SIZES}
    sign = [(by[n]["C"]["score_cx"] > by[n]["G"]["score_cx"]) - (by[n]["C"]["score_cx"] < by[n]["G"]["score_cx"])
            for n in complete]
    out["C_vs_G_win_tie_loss"] = [sign.count(-1), sign.count(0), sign.count(1)]
    return out


# ---------------------------------------------------------------- command line

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="p0g")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("--block-hash", required=True)
    s.add_argument("--out", required=True)
    for c in ("check", "run", "score"):
        p = sub.add_parser(c)
        p.add_argument("--run", required=True)
        if c in ("check", "run"):
            p.add_argument("--dry", action="store_true")
        if c == "check":
            p.add_argument("--regen", action="store_true", help="also regenerate the selection and compare")
        if c == "run":
            p.add_argument("--resume", action="store_true")
            p.add_argument("--budget", type=int, default=BUDGET_S, help="dry runs only")
            p.add_argument("--only", default="", help="dry runs only: comma-separated circuit names")
    a = ap.parse_args(argv)
    if a.cmd == "select":
        out = Path(a.out)
        if (out / "selection.json").exists():
            print("selection.json exists; a selection is made once")
            return 1
        select_in_image(a.block_hash, out)
        print(json.dumps(json.loads((out / "selection.json").read_text(encoding="utf-8"))["order"]))
        return 0
    run_dir = Path(a.run)
    if a.cmd == "score":
        sel = json.loads((run_dir / "selection.json").read_text(encoding="utf-8"))
        st = run_dir / "status.txt"
        rep = score(_rows(run_dir / "records.jsonl"), {n: v["size"] for n, v in sel["circuits"].items()},
                    st.read_text(encoding="utf-8").strip() if st.exists() else "")
        (run_dir / "report.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps(rep, indent=1))
        return 0
    if a.cmd == "run" and not a.dry and (a.budget != BUDGET_S or a.only):
        print("--budget and --only are for dry runs only")
        return 1
    lines = gate(run_dir, a.dry, regen=regen_in_image if (a.cmd == "check" and a.regen) else None)
    for key, ok, detail in lines:
        print(f"{'PASS' if ok else 'FAIL'}  {key}: {detail}")
    if not all(ok for _, ok, _ in lines):
        return 1
    if a.cmd == "check":
        return 0
    print(run(run_dir, a.dry, a.resume, budget_s=a.budget, only=[x for x in a.only.split(",") if x] or None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
