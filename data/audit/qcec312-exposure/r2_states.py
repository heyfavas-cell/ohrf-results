"""Random-state estimate of the normalised Frobenius distance for Result 2's decided pairs (read-only; no QCEC call).
For a Haar-random state psi, E ||(U - e^{-i phi} V) psi||^2 = ||U - e^{-i phi} V||_F^2 / N, so K seeded Haar states give
an estimate of the same quantity the dense run measures ('fro'), without building N x N matrices.
Per state: a = U psi, b = V psi, phi_k = arg <b|a>... distance d_k = ||a - e^{i phi_k} b|| computed from the vectors
(never from 1 - |<a|b>|^2, whose float floor is near 1e-8 in amplitude). est = sqrt(mean d_k^2).
Controls first (stop on failure): self-pair, rz(1e-6) appended, first cx deleted.
usage (cwd = export of main's spikes):
  python -I -B r2_states.py <audit-recheck dir> <out.jsonl> MINQ MAXQ [WORKERS=3] [K=2] [KEYS_FILE]
"""
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, os.getcwd())
K = 2


def haar(n, seed):
    import numpy as np
    rng = np.random.default_rng(seed)
    v = rng.normal(size=2 ** n) + 1j * rng.normal(size=2 ** n)
    return v / np.linalg.norm(v)


def estimate(a_text, b_text, k=None):
    import numpy as np
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Statevector
    k = k or K
    a, b = QuantumCircuit.from_qasm_str(a_text), QuantumCircuit.from_qasm_str(b_text)
    if a.num_qubits != b.num_qubits:
        return {"error": f"width {a.num_qubits} vs {b.num_qubits}"}
    ds = []
    for s in range(k):
        psi = Statevector(haar(a.num_qubits, 1000 + s))
        x, y = psi.evolve(a).data, psi.evolve(b).data
        phase = np.angle(np.vdot(y, x))
        ds.append(float(np.linalg.norm(x - np.exp(1j * phase) * y)))
    return {"n": a.num_qubits, "gates_in": a.size(), "gates_out": b.size(), "d": ds,
            "est": float(np.sqrt(np.mean(np.square(ds))))}


def job(args):
    key, a_path, b_path = args
    from spikes.qopt_p0.normalise import NormaliseError, normalise
    t = time.perf_counter()
    try:
        r = estimate(normalise(Path(a_path).read_text(encoding="utf-8")), normalise(Path(b_path).read_text(encoding="utf-8")))
    except NormaliseError as e:
        r = {"error": f"normalise: {e}"}
    except Exception as e:  # noqa: BLE001 - fail closed: an error row, never a pass
        r = {"error": f"{type(e).__name__}: {str(e).splitlines()[-1] if str(e) else ''}"}
    r.update(key=key, seconds=round(time.perf_counter() - t, 3))
    return r


def controls(rc, pairs, q):
    from spikes.qopt_p0.normalise import normalise
    p = next(x for x in pairs if x["qubits"] == q and x["tool"] == "qiskit")
    out = normalise((rc / p["output"]).read_text(encoding="utf-8"))
    same = estimate(out, out)
    plus = estimate(out, out + "rz(1e-06) q[0];\n")
    lines = out.splitlines(keepends=True)
    i = next(j for j, l in enumerate(lines) if l.startswith("cx "))
    nocx = estimate(out, "".join(lines[:i] + lines[i + 1:]))
    print("controls on", p["key"], json.dumps({"self": same["est"], "rz1e-6": plus["est"], "deleted_cx": nocx["est"]}),
          flush=True)
    if not (same["est"] < 1e-12 and 1e-8 < plus["est"] < 1e-5 and nocx["est"] > 1e-2):
        sys.exit("CONTROL FAILED: stop")


def main():
    rc, out = Path(sys.argv[1]), Path(sys.argv[2])
    minq, maxq = int(sys.argv[3]), int(sys.argv[4])
    workers = int(sys.argv[5]) if len(sys.argv) > 5 else 3
    global K
    K = int(sys.argv[6]) if len(sys.argv) > 6 else 2
    only = set(Path(sys.argv[7]).read_text().split()) if len(sys.argv) > 7 else None
    pairs = [json.loads(l) for l in open(rc / "pairs.jsonl", encoding="utf-8")]
    controls(rc, pairs, max(q for q in range(minq, maxq + 1) if any(x["qubits"] == q and x["tool"] == "qiskit" for x in pairs)))
    done = set()
    if out.exists():
        for l in out.read_text(encoding="utf-8").splitlines():
            try:
                done.add(json.loads(l)["key"])
            except (ValueError, KeyError):
                pass
    todo = [(p["key"], str(rc / p["original"]), str(rc / p["output"])) for p in pairs
            if minq <= p["qubits"] <= maxq and p["key"] not in done and (only is None or p["key"] in only)]
    print(f"pairs {minq}-{maxq} qubits to do: {len(todo)} (already done {len(done)}), K={K}", flush=True)
    t0 = time.time()
    with Pool(workers) as pool, open(out, "a", encoding="utf-8") as f:
        for i, r in enumerate(pool.imap_unordered(job, todo, chunksize=2), 1):
            f.write(json.dumps(r, sort_keys=True) + "\n")
            f.flush()
            if i % 50 == 0:
                print(f"{i}/{len(todo)} in {time.time() - t0:.0f} s", flush=True)
    print(f"done {len(todo)} in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
