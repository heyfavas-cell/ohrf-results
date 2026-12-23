"""Dense distance of Result 2's decided pairs at <= MAXQ qubits (read-only; no QCEC call).
For each archived pair, both sides are normalised exactly as the audit's oracle wrote them for QCEC, parsed by Qiskit,
and turned into full unitaries U (input) and V (output). With phi = arg tr(U^dag V):
  fro  = ||U - e^{-i phi} V||_F / sqrt(N)      (normalised Frobenius distance)
  op   = ||U - e^{-i phi} V||_2                 (the audit's phase_distance)
  offd = max |(U^dag V e^{-i phi})_jk|, j != k  (the entries issue 1134 leaves unchecked below about 1e-4)
  diag = max |(U^dag V e^{-i phi})_jj - 1|
Controls run first and stop the run if they fail: a self-pair (float floor), rz(1e-6) appended to the output,
and the output with its first cx deleted.
usage (cwd = export of main's spikes): python -I -B r2_dense.py <audit-recheck dir> <out.jsonl> [MAXQ=10] [WORKERS=3]
"""
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, os.getcwd())


def measure(a_text, b_text):
    import numpy as np
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Operator
    a, b = QuantumCircuit.from_qasm_str(a_text), QuantumCircuit.from_qasm_str(b_text)
    if a.num_qubits != b.num_qubits:
        return {"error": f"width {a.num_qubits} vs {b.num_qubits}"}
    u, v = Operator(a).data, Operator(b).data
    w = u.conj().T @ v
    phase = np.angle(np.trace(w))
    w = w * np.exp(-1j * phase)
    d = u - np.exp(-1j * phase) * v
    n = u.shape[0]
    off = w.copy()
    np.fill_diagonal(off, 0)
    return {"n": a.num_qubits, "gates_in": a.size(), "gates_out": b.size(),
            "fro": float(np.linalg.norm(d) / np.sqrt(n)), "op": float(np.linalg.norm(d, 2)),
            "offd": float(np.abs(off).max()), "diag": float(np.abs(np.diag(w) - 1).max())}


def job(args):
    key, a_path, b_path = args
    from spikes.qopt_p0.normalise import NormaliseError, normalise
    t = time.perf_counter()
    try:
        r = measure(normalise(Path(a_path).read_text(encoding="utf-8")), normalise(Path(b_path).read_text(encoding="utf-8")))
    except NormaliseError as e:
        r = {"error": f"normalise: {e}"}
    except Exception as e:  # noqa: BLE001 - fail closed: logged as an error row, never a pass
        r = {"error": f"{type(e).__name__}: {str(e).splitlines()[-1] if str(e) else ''}"}
    r.update(key=key, seconds=round(time.perf_counter() - t, 3))
    return r


def controls(rc, pairs):
    from spikes.qopt_p0.normalise import normalise
    p = next(x for x in pairs if x["qubits"] == 8 and x["tool"] == "qiskit")
    out = normalise((rc / p["output"]).read_text(encoding="utf-8"))
    same = measure(out, out)
    plus = measure(out, out + "rz(1e-06) q[0];\n")
    lines = out.splitlines(keepends=True)
    i = next(k for k, l in enumerate(lines) if l.startswith("cx "))
    nocx = measure(out, "".join(lines[:i] + lines[i + 1:]))
    print("controls on", p["key"], json.dumps({"self": same, "rz1e-6": plus, "deleted_cx": nocx}), flush=True)
    ok = same["fro"] < 1e-12 and 1e-8 < plus["fro"] < 1e-5 and nocx["fro"] > 1e-2
    if not ok:
        sys.exit("CONTROL FAILED: stop")


def main():
    rc, out = Path(sys.argv[1]), Path(sys.argv[2])
    maxq = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    pairs = [json.loads(l) for l in open(rc / "pairs.jsonl", encoding="utf-8")]
    controls(rc, pairs)
    done = set()
    if out.exists():
        for l in out.read_text(encoding="utf-8").splitlines():
            try:
                done.add(json.loads(l)["key"])
            except (ValueError, KeyError):
                pass
    todo = [(p["key"], str(rc / p["original"]), str(rc / p["output"])) for p in pairs
            if p["qubits"] <= maxq and p["key"] not in done]
    print(f"pairs <= {maxq} qubits to do: {len(todo)} (already done {len(done)})", flush=True)
    t0 = time.time()
    with Pool(workers) as pool, open(out, "a", encoding="utf-8") as f:
        for i, r in enumerate(pool.imap_unordered(job, todo, chunksize=4), 1):
            f.write(json.dumps(r, sort_keys=True) + "\n")
            f.flush()
            if i % 100 == 0:
                print(f"{i}/{len(todo)} in {time.time() - t0:.0f} s", flush=True)
    print(f"done {len(todo)} in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
