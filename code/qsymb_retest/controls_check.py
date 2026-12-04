"""Gate G1: every positive control the plan names must run as a harness fixture before the main runs.

The plan's controls table (the section whose heading contains "Positive controls") lists numbered controls; a row may
cover a range ("2 to 4"). Each fixture declares which controls it covers in full (FIXTURE_CONTROLS) and which only in
part (FIXTURE_PARTIAL). The check passes only when every plan control is covered in full. Partial cover never counts:
a control is either run as the plan states it, or it is missing.

    python -m spikes.qsymb_retest.controls_check docs/plans/<plan>.md
"""
import re
import sys
from pathlib import Path

# Which plan controls each fixture in fixtures.FIXTURES covers as the plan states them (full) or only in part.
# A new fixture that covers a control must be added here, or the check reports that control as missing.
FIXTURE_CONTROLS = {
    "neq_rz_plus_1e-5": (5,),
    "neq_rz_plus_1e-5_approximate": (6,),
    "control1_swap_crz_swap": (1,),
    "control10_real_output_global_phase": (10,),
    "control11_rz_plus_1e-9": (11,),  # class and the dense distance (fixtures.DENSE_EXPECT)
    "control14_rz_2e-6_vs_none": (14,),
}
# Controls the plan states as several cases: covered in full only when every named fixture is present.
FIXTURE_GROUPS = {
    12: ("control12_rz_1e-7_cx_exact", "control12_rz_1e-7_cx_approximate"),
    13: ("control13_rx_plus_1e-5_a", "control13_ry_plus_1e-5_exact",
         "control13_rx_plus_1e-5_approximate", "control13_ry_plus_1e-5_approximate"),
}
FIXTURE_PARTIAL = {
    # rz against u1 checks global phase on one gate only; control 10 itself is control10_real_output_global_phase
    "eq_global_phase_only": (10,),
    "control13_rx_plus_1e-5_b": (13,),
    **{n: (c,) for c, names in FIXTURE_GROUPS.items() for n in names},
}

_LISTED = re.compile(r"\bcontrols\s+(\d+(?:\s*(?:,|and)\s*\d+)*)")
_ROW = re.compile(r"^\|\s*\**\s*(\d+)(?:\s*(?:to|-|–)\s*(\d+))?\s*\**\s*\|")


def plan_control_ids(plan_text):
    """The control numbers in the plan's positive-controls table, in order. Raises ValueError when there is none."""
    lines = plan_text.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("## ") and "positive controls" in ln.lower()), None)
    if start is None:
        # a plan that borrows another plan's table names its controls in one line, e.g. P0g section 4:
        # "**Positive controls before any arm runs** ...: plan P0f section 8, controls 1, 5, 6, 10, 11, 12, 13 and 14."
        for ln in lines:
            if "positive controls" in ln.lower():
                m = _LISTED.search(ln)
                if m:
                    return [int(x) for x in re.findall(r"\d+", m.group(1))]
        raise ValueError("the plan has no 'Positive controls' section")
    ids = []
    for ln in lines[start + 1:]:
        if ln.startswith("## "):
            break
        m = _ROW.match(ln.strip())
        if m:
            a, b = int(m.group(1)), int(m.group(2) or m.group(1))
            ids.extend(range(a, b + 1))
    if not ids:
        raise ValueError("the plan's positive-controls section has no numbered rows")
    return ids


def coverage(plan_ids, fixture_names, full=None, partial=None):
    """Split the plan's controls into covered in full, covered only in part, and missing."""
    groups = FIXTURE_GROUPS if full is None else {}
    full = FIXTURE_CONTROLS if full is None else full
    partial = FIXTURE_PARTIAL if partial is None else partial
    have_full = {c for n in fixture_names for c in full.get(n, ())}
    have_full |= {c for c, names in groups.items() if set(names) <= set(fixture_names)}
    have_part = {c for n in fixture_names for c in partial.get(n, ())} - have_full
    want = list(dict.fromkeys(plan_ids))
    return {"full": [c for c in want if c in have_full],
            "partial": [c for c in want if c in have_part],
            "missing": [c for c in want if c not in have_full and c not in have_part],
            "unmapped_fixtures": [n for n in fixture_names if n not in full and n not in partial]}


def check(plan_text, fixture_names=None, full=None, partial=None):
    """Return (ok, detail) for the pre-tag line `controls_complete`."""
    if fixture_names is None:
        from .fixtures import FIXTURES
        fixture_names = [f[0] for f in FIXTURES]
    try:
        ids = plan_control_ids(plan_text)
    except ValueError as e:
        return False, str(e)
    cov = coverage(ids, fixture_names, full, partial)
    ok = not cov["partial"] and not cov["missing"]
    n = len(dict.fromkeys(ids))
    detail = f"{len(cov['full'])} of {n} plan controls run in full before the main runs"
    if cov["partial"]:
        detail += f"; only in part: {', '.join(map(str, cov['partial']))}"
    if cov["missing"]:
        detail += f"; missing: {', '.join(map(str, cov['missing']))}"
    return ok, detail


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    ok, detail = check(Path(argv[0]).read_text(encoding="utf-8"))
    print(f"{'PASS' if ok else 'FAIL'}  controls_complete: {detail}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
