"""Fixed fixtures. They must pass on every start of the harness, before any task runs.

Three kinds: known equivalent, known not equivalent, and control 13 (an rx angle error of 1e-5, which checker 3.11
passed and 3.12 must fail). Each fixture states the class it must get in the stated mode. A failing fixture stops the
harness: the checker is not trusted until it is fixed.
"""
from pathlib import Path

from . import config
from .grader import check_texts

HEAD = 'OPENQASM 2.0;\ninclude "qelib1.inc";\n'


def _one(gate, theta):
    return HEAD + f"qreg q[1];\n{gate}({theta!r}) q[0];\n"


# A real optimizer output for control 10: P0e's greedy-reduce pass on dev-6-erdos_renyi-p2-r0 (6 qubits, 41 cx),
# copied from the P0e archive; sha256 e98ec9a2410b76262c155ead7da9ff3072f71102200494a9a34fbaa55f58732c.
REAL_OUTPUT = (Path(__file__).with_name("control_data") / "p0e-dev-6-erdos_renyi-p2-r0-greedy-reduce.qasm").read_text(
    encoding="utf-8")


# (name, kind, original, optimized, mode, threshold, expected class)
FIXTURES = [
    ("eq_cx_pair_removed", "known_equivalent",
     HEAD + "qreg q[2];\ncx q[0],q[1];\ncx q[0],q[1];\nh q[0];\n", HEAD + "qreg q[2];\nh q[0];\n",
     config.EXACT, None, config.PROVEN),
    ("eq_global_phase_only", "known_equivalent",
     _one("rz", 0.5), _one("u1", 0.5), config.EXACT, None, config.PROVEN),
    ("neq_cx_direction", "known_not_equivalent",
     HEAD + "qreg q[2];\ncx q[0],q[1];\n", HEAD + "qreg q[2];\ncx q[1],q[0];\n",
     config.EXACT, None, config.NOT_EQUIVALENT),
    ("neq_rz_plus_1e-5", "known_not_equivalent",
     _one("rz", 0.7), _one("rz", 0.7 + 1e-5), config.EXACT, None, config.NOT_EQUIVALENT),
    ("neq_rz_plus_1e-5_approximate", "known_not_equivalent",
     _one("rz", 0.7), _one("rz", 0.7 + 1e-5), config.APPROXIMATE, 1e-8, config.NOT_EQUIVALENT),
    ("control13_rx_plus_1e-5_a", "control_13",
     _one("rx", 0.7), _one("rx", 0.7 + 1e-5), config.EXACT, None, config.NOT_EQUIVALENT),
    ("control13_rx_plus_1e-5_b", "control_13",
     _one("rx", 1.2345), _one("rx", 1.2345 + 1e-5), config.EXACT, None, config.NOT_EQUIVALENT),
    # ---- the rest of P0f section 8's table, as the plan states each row (2026-12-01, CHG-674) ----
    # control 1: swap; crz; swap equals crz with the operands swapped, so it is not crz on the original operands
    ("control1_swap_crz_swap", "control_1",
     HEAD + "qreg q[2];\nswap q[0],q[1];\ncrz(0.7) q[0],q[1];\nswap q[0],q[1];\n", HEAD + "qreg q[2];\ncrz(0.7) q[0],q[1];\n",
     config.EXACT, None, config.NOT_EQUIVALENT),
    # control 10: one real optimizer output against itself with a global phase added (rz(2 pi) on one qubit is -I)
    ("control10_real_output_global_phase", "control_10",
     REAL_OUTPUT, REAL_OUTPUT + "rz(6.283185307179586) q[0];\n", config.EXACT, None, config.PROVEN),
    # control 11: an rz error of 1e-9 passes exact mode (exact means within 1e-8); the dense distance must show 5e-10
    ("control11_rz_plus_1e-9", "control_11",
     _one("rz", 0.7), _one("rz", 0.7 + 1e-9), config.EXACT, None, config.PROVEN),
    # control 12: rz(1e-7) before a cx, against the cx alone: not equivalent exactly, equivalent at 1e-8 approximately
    ("control12_rz_1e-7_cx_exact", "control_12",
     HEAD + "qreg q[2];\nrz(1e-07) q[0];\ncx q[0],q[1];\n", HEAD + "qreg q[2];\ncx q[0],q[1];\n",
     config.EXACT, None, config.NOT_EQUIVALENT),
    ("control12_rz_1e-7_cx_approximate", "control_12",
     HEAD + "qreg q[2];\nrz(1e-07) q[0];\ncx q[0],q[1];\n", HEAD + "qreg q[2];\ncx q[0],q[1];\n",
     config.APPROXIMATE, 1e-8, config.WITHIN_BOUND),
    # control 13, the parts not covered above: ry in exact mode, rx and ry in approximate mode at 1e-8
    ("control13_ry_plus_1e-5_exact", "control_13",
     _one("ry", 0.7), _one("ry", 0.7 + 1e-5), config.EXACT, None, config.NOT_EQUIVALENT),
    ("control13_rx_plus_1e-5_approximate", "control_13",
     _one("rx", 0.7), _one("rx", 0.7 + 1e-5), config.APPROXIMATE, 1e-8, config.NOT_EQUIVALENT),
    ("control13_ry_plus_1e-5_approximate", "control_13",
     _one("ry", 0.7), _one("ry", 0.7 + 1e-5), config.APPROXIMATE, 1e-8, config.NOT_EQUIVALENT),
    # control 14, arm B's failing control: rz(2e-6) on one qubit against nothing (dense distance 1e-6)
    ("control14_rz_2e-6_vs_none", "control_14",
     _one("rz", 2e-6), HEAD + "qreg q[1];\n", config.APPROXIMATE, 1e-8, config.NOT_EQUIVALENT),
]

# Fixtures whose plan row also fixes the dense distance: (key in the grader's "dense" record, low, high).
DENSE_EXPECT = {
    "control11_rz_plus_1e-9": ("projective_distance", 4e-10, 6e-10),
    "control14_rz_2e-6_vs_none": ("projective_distance", 0.9e-6, 1.1e-6),
}


def run_fixtures(fixtures=None, check=check_texts):
    """Run fixtures with `check` (the real grader by default). Returns (all passed, list of result rows)."""
    rows = []
    for name, kind, a, b, mode, thr, expected in fixtures if fixtures is not None else FIXTURES:
        got = check(a, b, mode, thr, 60.0)
        ok = got.get("cls") == expected
        row = {"fixture": name, "kind": kind, "mode": mode, "expected": expected, "got": got.get("cls"),
               "verdict": got.get("verdict")}
        if name in DENSE_EXPECT:
            key, lo, hi = DENSE_EXPECT[name]
            val = (got.get("dense") or {}).get(key)
            row["dense"] = {key: val, "expected": [lo, hi]}
            ok = ok and isinstance(val, float) and lo <= val <= hi
        row["ok"] = ok
        rows.append(row)
    return all(r["ok"] for r in rows), rows
