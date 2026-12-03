"""Addendum 2 (post-hoc, exploratory): reordering- and assembly-aware recheck of the 8 not-equivalent pairs,
and tolerance of the 9 TFIM disagreements. Not part of the registered rule.

Usage (pinned environment, isolated mode):
    python -I recheck_reorder.py <artifact_root> <work_dir> <out_dir>
<work_dir> is the work folder of audit.py (it holds results.jsonl and pairs/). Reads files only.
"""
import itertools
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit  # noqa: E402

PAIRS8 = [("mod_mult_55", "fidelity_step12"), ("vqe_uccsd_n4", "total_step8"), ("vqe_nativegates_ibm_tket_8", "total_step5"),
          ("vqe_4", "total_step11"), ("tof_10", "total_step11"), ("csum_mux_9", "2q_step8"), ("rd53_131", "total_step9"),
          ("sf_274", "total_step9")]
TFIM = [("TFIM_step_10_4", "total_step10"), ("TFIM_step_20_4", "total_step10"), ("TFIM_step_30_4", "total_step10"),
        ("TFIM_step_40_4", "total_step10"), ("TFIM_step_50_4", "total_step10"), ("TFIM_step_60_4", "total_step7"),
        ("TFIM_step_70_4", "total_step7"), ("TFIM_step_80_4", "total_step9"), ("TFIM_step_100_8", "total_step7")]
QCEC_VARIANTS = {
    "V1_backpropagate_output_permutation": dict(method="alternating", backpropagate_output_permutation=True),
    "V2_partial_equivalence_all_ancillae_garbage": dict(method="alternating", check_partial_equivalence=True,
                                                         set_all_ancillae_garbage=True),
    "V3_no_optimizations": dict(method="alternating", fuse_single_qubit_gates=False, reconstruct_swaps=False,
                                 reorder_operations=False, elide_permutations=False),
}
CPU = {"total": 0.0}


def worker(job):
    from mqt.qcec import verify
    t = time.perf_counter()
    try:
        res = verify(job["p1"], job["p2"], timeout=100.0, parallel=False, nthreads=1, **job["kw"])
        out = {"label": str(res.equivalence).split(".")[-1]}
    except Exception as e:  # noqa: BLE001
        out = {"label": "error", "error": str(e)[:200]}
    out["cpu"] = time.process_time()
    out["wall"] = time.perf_counter() - t
    print("@@R@@" + json.dumps(out))


def qcec(p1, p2, kw):
    env = dict(os.environ, OMP_NUM_THREADS="1")
    t0 = time.perf_counter()
    try:
        cp = subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "worker", json.dumps({"p1": str(p1), "p2": str(p2), "kw": kw})],
                            capture_output=True, text=True, timeout=150, env=env)
    except subprocess.TimeoutExpired:
        CPU["total"] += 150
        return {"label": "killed_hard_timeout"}
    for line in cp.stdout.splitlines():
        if line.startswith("@@R@@"):
            d = json.loads(line[5:])
            CPU["total"] += d["cpu"]
            return d
    CPU["total"] += time.perf_counter() - t0
    return {"label": "error", "error": (cp.stderr or "")[-200:]}


def gates_flat(text):
    regs, g = audit.parse_circuit(text)
    return regs, [(n, a, audit.flat_ops(regs, o)) for n, a, o in g]


def structure(raw_in, raw_out, norm_out):
    """Qubit counts, registers, measurements, resets, ancillas (text-level)."""
    def lines(t):
        return [audit.strip_comment(l).strip() for l in t.splitlines()]
    info = {}
    for tag, t in (("in", raw_in), ("out", raw_out)):
        ls = lines(t)
        regs, g = gates_flat(t)
        info[tag] = {
            "qregs": regs, "cregs": [l for l in ls if l.startswith("creg")],
            "has_openqasm_header": "OPENQASM" in t,
            "measure": sum(1 for l in ls if l.startswith("measure")), "reset": sum(1 for l in ls if l.startswith("reset")),
            "barrier": sum(1 for l in ls if l.startswith("barrier")), "if": sum(1 for l in ls if l.startswith("if")),
            "gates": len(g), "gate_names": sorted({x[0] for x in g}),
            "active": sorted({q for x in g for q in x[2]}),
            "comments_with_layout": [l for l in t.splitlines() if l.strip().startswith("//") and (" i " in l or " o " in l)][:2],
        }
    info["same_active_set"] = info["in"]["active"] == info["out"]["active"]
    info["only_in_input"] = sorted(set(info["in"]["active"]) - set(info["out"]["active"]))
    info["only_in_output"] = sorted(set(info["out"]["active"]) - set(info["in"]["active"]))
    return info


def unitary_tensor(gates, used):
    import numpy as np
    n = len(used)
    D = 2 ** n
    m = {q: k for k, q in enumerate(used)}
    st = np.eye(D, dtype=np.complex128).reshape((2,) * n + (D,))
    sx = 0.5 * np.array([[1 + 1j, 1 - 1j], [1 - 1j, 1 + 1j]])
    for name, ang, qs in gates:
        q = [m[x] for x in qs]
        if name == "rz":
            sh = [1] * (n + 1)
            sh[q[0]] = 2
            st = st * np.array([np.exp(-0.5j * ang[0]), np.exp(0.5j * ang[0])]).reshape(sh)
        elif name == "x":
            st = np.flip(st, axis=q[0]).copy()
        elif name == "sx":
            st = np.moveaxis(np.tensordot(sx, st, axes=([1], [q[0]])), 0, q[0])
        else:
            c, t = q
            idx = [slice(None)] * (n + 1)
            idx[c] = 1
            sub = st[tuple(idx)]
            ta = t if t < c else t - 1
            st[tuple(idx)] = np.flip(sub, axis=ta).copy()
    return st.reshape(D, D)


def monomial_test(M, n):
    """Is M (up to tolerance) a monomial matrix whose index map is a qubit permutation with optional bit flips?"""
    import numpy as np
    D = M.shape[0]
    rows = np.argmax(np.abs(M), axis=0)
    mag = np.abs(M[rows, np.arange(D)])
    out = {"min_column_peak": float(mag.min()), "monomial": bool(mag.min() > 1 - 1e-6 and len(set(rows.tolist())) == D)}
    if not out["monomial"]:
        return out
    ph = np.angle(M[rows, np.arange(D)])
    out["phases_constant"] = bool(np.ptp(np.angle(np.exp(1j * (ph - ph[0])))) < 1e-6)
    c = int(rows[0])
    perm = {}
    ok = True
    for k in range(n):
        j = 1 << (n - 1 - k)
        img = int(rows[j]) ^ c
        if img == 0 or img & (img - 1):
            ok = False
            break
        perm[k] = n - 1 - (img.bit_length() - 1)
    if ok:
        for j in range(D):
            exp = c
            for k in range(n):
                if (j >> (n - 1 - k)) & 1:
                    exp ^= 1 << (n - 1 - perm[k])
            if int(rows[j]) != exp:
                ok = False
                break
    out["qubit_permutation_with_flips"] = ok
    out["is_identity_index_map"] = bool(ok and c == 0 and all(perm[k] == k for k in perm))
    if ok:
        out["perm"] = perm
        out["flip_mask"] = c
    return out


def conj_search(Ua, Ub, n):
    """Is Ub = P Ua P^T for some qubit permutation P (same relabelling at both ends)? n <= 8."""
    import numpy as np
    D = 2 ** n
    A = Ua.reshape((2,) * (2 * n))
    best = (0.0, None)
    for p in itertools.permutations(range(n)):
        ax = list(p) + [n + x for x in p]
        Ap = np.transpose(A, ax).reshape(D, D)
        ov = abs(np.vdot(Ub, Ap)) / D
        if ov > best[0]:
            best = (ov, p)
        if ov > 1 - 1e-6:
            return {"found": True, "perm": list(p), "overlap": float(ov)}
    return {"found": False, "best_overlap": float(best[0]), "best_perm": list(best[1]) if best[1] else None}


def main(root, work, out_dir):
    import numpy as np
    root, work, out_dir = Path(root), Path(work), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    t_start = time.process_time()
    report = {"pairs": {}, "tfim": {}}
    # which pairs had header added / register repaired
    meta = {}
    for l in (work / "results.jsonl").read_text().splitlines():
        r = json.loads(l)
        meta[r["id"]] = r
    for case, stem in PAIRS8:
        pid = f"{case}__{stem}"
        raw_in = (root / "benchmarks/circuits" / f"{case}.qasm").read_text(encoding="utf-8", errors="ignore")
        raw_out = (root / "results_provided/runs" / case / f"{stem}.qasm").read_text(encoding="utf-8", errors="ignore")
        p1, p2 = work / "pairs" / f"{pid}.in.qasm", work / "pairs" / f"{pid}.out.qasm"
        norm_out = p2.read_text()
        entry = {"structure": structure(raw_in, raw_out, norm_out),
                 "header_added": meta[pid]["header_added"], "repaired": meta[pid].get("repaired", False)}
        # QCEC variants
        entry["qcec"] = {k: qcec(p1, p2, kw) for k, kw in QCEC_VARIANTS.items()}
        # dense reordering tests
        s_in, s_out = entry["structure"]["in"], entry["structure"]["out"]
        used = sorted(set(s_in["active"]) | set(s_out["active"]))
        n = len(used)
        entry["n_active_union"] = n
        if n <= 11:
            _, g1 = gates_flat(norm_out if False else (p1.read_text()))
            _, g2 = gates_flat(norm_out)
            A, B = unitary_tensor(g1, used), unitary_tensor(g2, used)
            entry["equal_up_to_phase_diff"] = None
            M_in = A.conj().T @ B       # B = A * P_in  -> input-side permutation / basis change
            M_out = B @ A.conj().T      # B = P_out * A -> output-side permutation / basis change
            entry["input_side_monomial"] = monomial_test(M_in, n)
            entry["output_side_monomial"] = monomial_test(M_out, n)
            if n <= 8:
                entry["conjugation_search"] = conj_search(A, B, n)
            else:
                entry["conjugation_search"] = "not searched (n > 8)"
            # how far from identity is the mismatch operator, for the record
            z = np.vdot(B, A)
            ph = z / abs(z) if abs(z) > 0 else 1
            entry["max_elem_diff_up_to_phase"] = float(np.max(np.abs(A - ph * B)))
        else:
            entry["dense_tests"] = f"skipped, {n} active qubits"
        report["pairs"][pid] = entry
        print(pid, "n", n, {k: v.get("label") for k, v in entry["qcec"].items()},
              entry.get("input_side_monomial", {}).get("monomial"), entry.get("output_side_monomial", {}).get("monomial"),
              entry.get("conjugation_search", {}) if isinstance(entry.get("conjugation_search"), dict) else entry.get("conjugation_search"),
              flush=True)
    # TFIM tolerance
    for case, stem in TFIM:
        pid = f"{case}__{stem}"
        p1, p2 = work / "pairs" / f"{pid}.in.qasm", work / "pairs" / f"{pid}.out.qasm"
        t1, t2 = p1.read_text(), p2.read_text()
        _, g1 = gates_flat(t1)
        _, g2 = gates_flat(t2)
        used = sorted({q for x in g1 + g2 for q in x[2]})
        A, B = unitary_tensor(g1, used), unitary_tensor(g2, used)

        def diff(a, b):
            z = np.vdot(b, a)
            ph = z / abs(z)
            return float(np.max(np.abs(a - ph * b)))
        d = diff(A, B)
        tiny = [abs(x[1][0]) for x in g1 if x[0] == "rz" and 0 < abs(x[1][0]) < 1e-5]
        tiny_out = [abs(x[1][0]) for x in g2 if x[0] == "rz" and 0 < abs(x[1][0]) < 1e-5]
        g1_pruned = [x for x in g1 if not (x[0] == "rz" and abs(x[1][0]) < 1e-5)]
        d_pruned = diff(unitary_tensor(g1_pruned, used), B)
        # operator-norm distance (spectral) of the mismatch
        M = A.conj().T @ B
        ph = np.vdot(B, A)
        ph = ph / abs(ph)
        sv = np.linalg.svd(M - np.eye(M.shape[0]) * (1 / ph if False else np.conj(ph)), compute_uv=False)
        report["tfim"][pid] = {"max_elem_diff": d, "agree_at_tolerance": d, "operator_norm_diff": float(sv.max()),
                               "input_tiny_rz_count_lt_1e-5": len(tiny), "input_tiny_rz_values": sorted(tiny)[:6],
                               "output_tiny_rz_count": len(tiny_out), "max_elem_diff_after_dropping_input_rz_lt_1e-5": d_pruned}
        print(pid, report["tfim"][pid], flush=True)
    report["cpu_seconds_workers"] = CPU["total"]
    report["cpu_seconds_this_process"] = time.process_time() - t_start
    (out_dir / "recheck_reorder.json").write_text(json.dumps(report, indent=1, default=str))
    print("CPU workers", round(CPU["total"], 1), "this process", round(time.process_time() - t_start, 1))


if __name__ == "__main__":
    if sys.argv[1] == "worker":
        worker(json.loads(sys.argv[2]))
    else:
        main(*sys.argv[1:4])
