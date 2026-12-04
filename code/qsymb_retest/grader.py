"""Grader: checks an optimized circuit against its original and assigns one result class.

Rules (fixed by the plan, not chosen here):
- Checker: mqt.qcec, `verify_with_hard_timeout`, deadline 300 s, one thread.
- A QCEC verdict alone cannot tell exact from approximate, so every call logs its mode and thresholds with the verdict.
- Exact mode: `equivalent` and `equivalent_up_to_global_phase` are proven equivalent (global phase counts as a pass).
- Approximate mode: the same two verdicts are only "equivalent within bound", never "proven".
- `not_equivalent` is not equivalent. Everything else, and every timeout or error, is undecided.
  Undecided is never folded into a pass.
- Circuits under 12 qubits also get a dense unitary distance, as a second measure.
- Circuits above 11 qubits: arm A (exact mode) also gets QCEC's simulation checker alone, with random single-qubit-basis
  stimuli. It never replaces the main verdict: a `not_equivalent` from it against a passing main verdict makes the class
  undecided, and any other second verdict leaves the class as it was. Arm B (approximate mode) has no second check, and
  the row says so.
"""
import importlib.metadata as md
import json
import os
import tempfile
import time

from . import config

PASS_VERDICTS = ("equivalent", "equivalent_up_to_global_phase")


def classify(verdict, mode):
    """Map a QCEC verdict string and the mode it came from to a result class."""
    v = (verdict or "").lower().replace("equivalencecriterion.", "")
    if v in PASS_VERDICTS:
        return config.PROVEN if mode == config.EXACT else config.WITHIN_BOUND
    if v == "not_equivalent":
        return config.NOT_EQUIVALENT
    return config.UNDECIDED


def apply_second_check(cls, second_verdict):
    """Fold the second check into a class. Only a clear `not_equivalent` against a pass changes anything."""
    v = (second_verdict or "").lower().replace("equivalencecriterion.", "")
    if cls in config.PASSES and v == "not_equivalent":
        return config.UNDECIDED
    return cls


def installed_versions():
    return {"mqt.qcec": md.version("mqt.qcec"), "mqt-core": md.version("mqt-core")}


def versions_ok():
    v = installed_versions()
    return v["mqt.qcec"] == config.QCEC_VERSION and v["mqt-core"] == config.MQT_CORE_VERSION, v


def _header_lines(text):
    keep = ("OPENQASM", "include", "qreg", "creg")
    return [ln for ln in text.splitlines() if ln.split()[:1] and ln.split()[0].startswith(keep)]


def with_header(original_text, optimized_text):
    """QSymb writes gate lists without a header. Prepend the original's header lines; the raw file stays untouched."""
    if optimized_text.lstrip().startswith("OPENQASM"):
        return optimized_text, False
    nl = chr(10)
    return nl.join(_header_lines(original_text)) + nl + optimized_text, True


def _load(text):
    from qiskit import qasm2
    return qasm2.loads(text, custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)


def count_two_qubit(text):
    """Number of operations on exactly two qubits."""
    circ = _load(text)
    return sum(1 for inst in circ.data if len(inst.qubits) == 2)


def touched_qubits(circ):
    """Indices of the qubits some operation acts on (declared but idle wires are left out)."""
    return sorted({circ.find_bit(q).index for inst in circ.data for q in inst.qubits})


def restrict(circ, keep):
    """The same circuit on only the qubits in `keep` (renumbered in order). Exact when every other wire is idle."""
    from qiskit import QuantumCircuit
    m = {q: i for i, q in enumerate(keep)}
    out = QuantumCircuit(len(keep))
    for inst in circ.data:
        out.append(inst.operation, [m[circ.find_bit(q).index] for q in inst.qubits])
    return out


def dense_distance(text_a, text_b):
    """Distances of the two unitaries on the wires either circuit touches (wires idle in both are identity factors,
    so dropping them is exact: ||U x I - e^{i phi} V x I|| = ||U - e^{i phi} V||). Reports the spectral-norm distance
    after aligning the global phase, the Hilbert-Schmidt fidelity |tr(U^dag V)|/N, and the projective
    Hilbert-Schmidt distance sqrt(1 - fidelity^2). That distance is computed from the phase-aligned difference
    matrix, d_F = ||U - e^{i phi} V||_F / sqrt(N) and rho = d_F sqrt(1 - d_F^2 / 4), which is the same quantity
    without the cancellation of 1 - fidelity near zero (that form is float noise below about 1e-7). Also reports the
    Hilbert-Schmidt cost 1 - fidelity = d_F^2 / 2, the quantity BQSKit thresholds and so the one GUOQ's -eps bounds."""
    import numpy as np
    from qiskit.quantum_info import Operator
    a, b = _load(text_a), _load(text_b)
    keep = sorted(set(touched_qubits(a)) | set(touched_qubits(b)))
    u = Operator(restrict(a, keep)).data
    v = Operator(restrict(b, keep)).data
    t = np.trace(u.conj().T @ v)
    ph = t / abs(t) if abs(t) > 0 else 1.0
    n = u.shape[0]
    diff = u - v / ph
    d_f = float(np.linalg.norm(diff, "fro") / np.sqrt(n))
    return {"norm_diff_phase_aligned": float(np.linalg.norm(diff, 2)), "hs_fidelity": float(abs(t) / n),
            "projective_distance": d_f * float(np.sqrt(max(0.0, 1.0 - d_f * d_f / 4.0))),
            "hs_cost": d_f * d_f / 2.0, "qubits_used": len(keep)}


def check_texts(orig_text, opt_text, mode=config.EXACT, threshold=None, deadline=config.GRADER_DEADLINE_S):
    """Check one pair given as QASM text. Returns a dict that is safe to write as one JSON line."""
    from mqt import qcec
    row = {"mode": mode, "approximate_checking_threshold": threshold if mode == config.APPROXIMATE else None,
           "deadline_s": deadline, "nthreads": config.GRADER_THREADS, **installed_versions()}
    fixed, prepended = with_header(orig_text, opt_text)
    row["header_prepended_from_original"] = prepended
    try:
        qa, qb = _load(orig_text), _load(fixed)
        row["qubits"] = [qa.num_qubits, qb.num_qubits]
        row["qubits_touched"] = len(set(touched_qubits(qa)) | set(touched_qubits(qb)))
    except Exception as e:  # unreadable output is not a pass
        row.update(verdict="LOAD_ERROR", cls=config.UNDECIDED, error=repr(e)[:300])
        return row
    kw = {"nthreads": config.GRADER_THREADS}
    if mode == config.APPROXIMATE:
        kw.update(check_approximate_equivalence=True, approximate_checking_threshold=threshold)
    t0 = time.time()
    with tempfile.TemporaryDirectory() as d:
        fa, fb = os.path.join(d, "a.qasm"), os.path.join(d, "b.qasm")
        for path, text in ((fa, orig_text), (fb, fixed)):
            with open(path, "w", newline="\n") as f:
                f.write(text)
        try:
            res = qcec.verify_with_hard_timeout(fa, fb, deadline, **kw)
            row["verdict"] = str(res.get("equivalence"))
        except TimeoutError:
            row["verdict"] = "HARD_TIMEOUT"
        except Exception as e:
            row["verdict"] = "ERROR: " + repr(e)[:300]
        row["wall_s"] = round(time.time() - t0, 3)
        row["cls"] = classify(row["verdict"], mode)
        if row["qubits_touched"] <= config.DENSE_MAX_QUBITS:
            # by the wires used, not the declared register: many suite files declare 16 qubits and use 11 or fewer
            try:
                row["dense"] = dense_distance(orig_text, fixed)
            except Exception as e:
                row["dense"] = {"error": repr(e)[:200]}
        if max(row["qubits"]) > config.DENSE_MAX_QUBITS and mode == config.EXACT:
            sim_kw = {"nthreads": config.GRADER_THREADS, "run_simulation_checker": True,
                      "run_construction_checker": False, "run_alternating_checker": False, "run_zx_checker": False,
                      "state_type": config.SECOND_CHECK_STATE_TYPE, "seed": config.SECOND_CHECK_SEED,
                      "max_sims": config.SECOND_CHECK_MAX_SIMS}
            second = {"kind": "qcec_simulation", "state_type": config.SECOND_CHECK_STATE_TYPE,
                      "seed": config.SECOND_CHECK_SEED, "max_sims": config.SECOND_CHECK_MAX_SIMS,
                      "deadline_s": config.SECOND_CHECK_DEADLINE_S}
            try:
                res = qcec.verify_with_hard_timeout(fa, fb, config.SECOND_CHECK_DEADLINE_S, **sim_kw)
                second["verdict"] = str(res.get("equivalence"))
            except TimeoutError:
                second["verdict"] = "HARD_TIMEOUT"
            except Exception as e:
                second["verdict"] = "ERROR: " + repr(e)[:300]
            row["second_check"] = second
            before = row["cls"]
            row["cls"] = apply_second_check(before, second["verdict"])
            if row["cls"] != before:
                row["second_check_conflict"] = True
        elif mode == config.APPROXIMATE:
            row["second_check"] = {"kind": "none", "reason": "approximate mode disables simulation"}
    return row


def check_files(orig_path, opt_path, mode=config.EXACT, threshold=None, deadline=config.GRADER_DEADLINE_S):
    with open(orig_path, encoding="utf-8") as f:
        o = f.read()
    with open(opt_path, encoding="utf-8") as f:
        p = f.read()
    row = check_texts(o, p, mode, threshold, deadline)
    row.update(orig=os.path.basename(orig_path), opt=os.path.basename(opt_path))
    if row.get("cls") in config.PASSES or row.get("cls") == config.NOT_EQUIVALENT:
        try:
            row["two_qubit_gates"] = [count_two_qubit(o), count_two_qubit(with_header(o, p)[0])]
        except Exception as e:
            row["two_qubit_error"] = repr(e)[:200]
    return row


def compare(class_a, twoq_a, class_b, twoq_b):
    """Section 13 rule: a comparison counts only when both outputs are proven or within-bound equivalent.

    Returns "fewer" (A has fewer two-qubit gates than B), "same", "more", or "unchecked".
    """
    if class_a not in config.PASSES or class_b not in config.PASSES or twoq_a is None or twoq_b is None:
        return "unchecked"
    return "fewer" if twoq_a < twoq_b else "same" if twoq_a == twoq_b else "more"


def tally(rows):
    """Counts k (A fewer), m (same), n (more) and the unchecked list from rows with keys circuit, comparison."""
    out = {"fewer": 0, "same": 0, "more": 0, "unchecked": []}
    for r in rows:
        if r["comparison"] == "unchecked":
            out["unchecked"].append(r["circuit"])
        else:
            out[r["comparison"]] += 1
    return out


def dumps(row):
    return json.dumps(row, sort_keys=True)
