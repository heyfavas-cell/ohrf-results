"""P0g harness: the circuit rule, the score rule and the run loop, without containers or QCEC."""
import json
import tempfile
from collections import Counter
from pathlib import Path

from spikes.qopt_qaoa import p0g


def test_cases_rule():
    cs = p0g.cases()
    assert len(cs) == 24 and len({p0g.name_of(c) for c in cs}) == 24
    for n in p0g.SIZES:
        mine = [c for c in cs if c[0] == n]
        assert len(mine) == 8
        assert Counter(c[2] for c in mine) == {1: 2, 2: 2, 3: 2, 4: 2}
        kinds = p0g.KINDS_BY_SIZE[n]
        if len(kinds) == 2:
            assert {(c[1], c[2]) for c in mine} == {(k, d) for k in kinds for d in p0g.DEPTHS}
    assert "regular4" not in p0g.KINDS_BY_SIZE[6]


def test_seed_rule():
    h = "00000000000000000001a2b3c4d5e6f708192a3b4c5d6e7f8091a2b3c4d5e6f7"
    assert p0g.derive_seed(h) == int("c4d5e6f7", 16)
    for bad in ("", "xyz", h[:-1]):
        try:
            p0g.derive_seed(bad)
            raise AssertionError("accepted a bad hash")
        except ValueError:
            pass


def _rows(counts, passed=None):
    rows = []
    for i, (c, g, p) in enumerate(counts):
        name = f"x{i}"
        for arm, v in zip("CGP", (c, g, p)):
            ok = True if passed is None else passed.get((name, arm), True)
            rows.append({"circuit": name, "arm": arm, "passed": ok, "input_cx": 100,
                         "score_cx": v if ok else 100, "cpu_s": 1.0, "path": ["z-full-reduce"] if arm == "C" else None})
    return rows


def test_score_pass_null_kill_and_not_reached():
    sizes = {f"x{i}": 5 + i % 3 for i in range(24)}
    win = p0g.score(_rows([(90, 100, 95)] * 24), sizes)
    assert win["outcome"] == "pass" and not win["kill_line"] and win["C_vs_G_win_tie_loss"] == [24, 0, 0]
    tie = p0g.score(_rows([(100, 100, 100)] * 24), sizes)
    assert tie["outcome"] == "null"
    kill = p0g.score(_rows([(90, 100, 80)] * 24), sizes)
    assert kill["outcome"] == "pass" and kill["kill_line"] and kill["kill_text"]
    short = p0g.score(_rows([(90, 100, 95)] * 19), sizes)
    assert short["outcome"].startswith("not reached") and "primary_C_over_G" not in short
    capped = p0g.score(_rows([(90, 100, 95)] * 24), sizes, status="stopped: compute cap reached (8.0 core-hours)")
    assert capped["outcome"].startswith("not reached") and "primary_C_over_G" not in capped


def test_failed_check_scores_input_and_is_counted():
    sizes = {f"x{i}": 5 for i in range(24)}
    rows = _rows([(90, 100, 95)] * 24, passed={("x0", "C"): False})
    rep = p0g.score(rows, sizes)
    assert rep["check_failures"] == {"C": 1, "G": 0, "P": 0}
    assert rep["c_failures_ending_in_pyzx"] == 1


def test_run_loop_stops_on_failed_control():
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = Path(tmp)
        (run_dir / "selection.json").write_text(json.dumps({"order": []}), encoding="utf-8")
        try:
            p0g.run(run_dir, True, False, arm_runner=None, check=lambda *a, **k: {}, controls=lambda: (False, []))
            raise AssertionError("no stop")
        except SystemExit as e:
            assert "control" in str(e)


def test_run_loop_records_and_resume():
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = Path(tmp)
        (run_dir / "circuits").mkdir()
        names = ["a", "b"]
        for n in names:
            (run_dir / "circuits" / f"{n}.qasm").write_text("OPENQASM 2.0;\nqreg q[2];\ncx q[0],q[1];\n", encoding="utf-8")
        (run_dir / "selection.json").write_text(json.dumps({"order": names}), encoding="utf-8")
        calls = []

        def arm_runner(arm, name, circ, work, budget):
            calls.append((name, arm))
            if len(calls) == 4:
                raise KeyboardInterrupt  # a crash in the middle of circuit b
            return 0, "EXIT 0\nusage_usec 2000000\nPEAK 1073741824", 2.0, []

        ok_controls = lambda: (True, [])
        try:
            p0g.run(run_dir, True, False, arm_runner=arm_runner, check=lambda *a, **k: {}, controls=ok_controls)
        except KeyboardInterrupt:
            pass
        rows = [json.loads(l) for l in (run_dir / "records.jsonl").read_text(encoding="utf-8").splitlines()]
        assert [(r["circuit"], r["arm"]) for r in rows] == [("a", "C"), ("a", "G"), ("a", "P")]
        assert all(r["cls"] == "no_output" and r["score_cx"] == 1 and r["cpu_s"] == 2.0 for r in rows)
        try:
            p0g.run(run_dir, True, False, arm_runner=arm_runner, check=lambda *a, **k: {}, controls=ok_controls)
            raise AssertionError("restarted over records")
        except SystemExit:
            pass
        calls.clear()
        assert p0g.run(run_dir, True, True, arm_runner=arm_runner, check=lambda *a, **k: {},
                       controls=ok_controls) == "finished"
        assert calls == [("b", "C"), ("b", "G"), ("b", "P")]


def test_gate_dry_without_selection_fails_and_images_checked():
    with tempfile.TemporaryDirectory() as tmp:
        lines = dict((k, ok) for k, ok, _ in p0g.gate(Path(tmp), True, images=lambda img: None))
        assert lines["tag_exists"] and not lines["image_C"] and not lines["selection"]
