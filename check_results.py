#!/usr/bin/env python3
"""Recompute the published figures from data/, with the standard library only. Run from the repo root:

    python check_results.py

Result 1: applies the pre-registered rule to data/qaoa/results.csv, checks every number against the reported figures,
the circuits against the manifest and the frozen search configuration against its timestamped hash.
Result 1 also: the timed runs in data/qaoa/runs.csv against the record's 27.032 hours, the 3,221 PC-guard refusals
(by phase, and block 6 by attempt) and the exploratory passes' counts.
Result 2: applies the audit's rule to its ledger, recomputing each tolerance flag from the distance, the reproducer's
gate count and the frozen tolerance; checks the 40 base circuits against bases.json; recomputes the addendum (the
PyZX positive control) from its data.
Result 4: re-applies the pre-registered outcome classes to the Quasar rows, recomputes the counts and the re-check.
Result 5: recounts the survey's Table 2 and its separate group from data/survey/papers.csv.
Result 6: checks the P0g circuits against the seed and their hashes, recounts every graded output, re-applies the rule
(C over G, P over C, P over G, per size) and recomputes the non-scoring GUOQ repeat.
Post hoc (v3.3): recounts Result 4's QCEC 3.12.0 re-run of 21 pairs, Result 2's QCEC issue 1134 exposure check, and
Result 5's post-freeze rows with their two-list estimates.
Every file is checked against SHA256SUMS, and every file must be listed there.
"""
import csv
import hashlib
import json
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path

SEED, N = 20261028, 10000  # frozen in the pre-registered parameters
GAIN_MIN, TIME_RATIO_MAX, TIME_UPPER_MAX = 0.01, 1.00, 1.01
EXPECTED = {"Q": (1.032364, 1.021317, 1.042799), "T": (1.050212, 1.04025, 1.059597),
            "S long": (0.948082, 0.932678, 0.962612), "S short": (0.964473, 0.950914, 0.977162),
            "S* vs GUOQ@300": (1.088897, 1.078958, 1.099336)}


def geomean(pairs):
    logs = [math.log(max(after, 1) / before) for before, after in pairs if before > 0]
    return math.exp(sum(logs) / len(logs))


def interval(pairs):
    rng = random.Random(SEED)
    stats = sorted(geomean([rng.choice(pairs) for _ in pairs]) for _ in range(N))
    return round(stats[int(0.025 * N)], 6), round(stats[int(0.975 * N) - 1], 6)


def stats(rows, first, second):
    pairs = [(int(r[first] or r["input_cx"]), int(r[second] or r["input_cx"])) for r in rows]  # unverified scores the input
    return (round(geomean(pairs), 6), *interval(pairs))


def text_hash(text):
    keep = [line for line in text.splitlines() if not re.match(r"\s*(measure|barrier|creg)\b", line)]
    return hashlib.sha256(("\n".join(keep) + "\n").encode()).hexdigest()


EQUIVALENT = {"equivalent", "equivalent_up_to_phase", "equivalent_up_to_global_phase"}


def jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def rows_of(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


def verdict(same, text):
    print(f"{text}  {'matches' if same else 'DIFFERS FROM THE REPORT'}")
    return bool(same)


def pyzx_kind(row):
    """The audit's rule (code/qopt_audit/oracle.py, observe) applied to the fields of one row.

    The rule's within-tolerance step (a not-equivalent output whose distance is above 1e-9 and at most its gate
    count times PyZX's 1e-9 per gate) is left out: the rows do not record gate counts, and check_pyzx confirms
    that every flagged distance is above 1.69, which that step could reach only above 1.69 billion gates."""
    if row["kind"] == "crash":
        return "crash"
    if row["qcec"] in EQUIVALENT:
        return "verified"
    if row["qcec"] != "not_equivalent":
        return "unverified"
    distance = row["distance"]
    if row["confirmations"] < 2 or row["second_opinion"] != "not_equivalent" or (distance is not None and distance <= 1e-9):
        return "oracle_disagreement"
    return "wrong_output"


def check_pyzx():
    """Result 2, addendum: the PyZX positive control, 100 cases, `basic_optimization` at 0.10.7 and 0.10.8."""
    ok = True
    base = "data/audit/positive_control/"
    basic = {}
    for version, expect in (("0.10.7", {"verified": 47, "unverified": 7, "wrong_output": 32, "oracle_disagreement": 14}),
                            ("0.10.8", {"verified": 69, "unverified": 31})):
        rows = jsonl(f"{base}pyzx-{version}.jsonl")
        mine = [r for r in rows if r["config"] == "pyzx-basic-optimization"]
        full = Counter(r["kind"] for r in rows if r["config"] == "pyzx-full-optimize")
        derived = [pyzx_kind(r) for r in mine]
        same = (all(d == r["kind"] for d, r in zip(derived, mine)) and Counter(derived) == Counter(expect)
                and len(mine) == 100 and {r["pyzx"] for r in rows} == {version}
                and full == Counter({"crash": 89, "verified": 11}))
        ok &= verdict(same, f"PyZX {version}, basic_optimization, 100 cases: {dict(Counter(derived))}; full_optimize {dict(full)}")
        basic[version] = {r["index"]: (r, d) for r, d in zip(mine, derived)}
        dense = json.load(open(f"{base}dense-{version}.json", encoding="utf-8"))["checked"]
        unverified = {i for i, (_r, d) in basic[version].items() if d == "unverified"}
        round_ok = all(c["equivalent_to_rounding"] and c["distance"] <= c["limit"] for c in dense)
        ok &= verdict(round_ok and {c["index"] for c in dense} == unverified,
                      f"  dense check: {len(dense)} undecided outputs, each within the tolerance of its gate count")
    old, new = basic["0.10.7"], basic["0.10.8"]
    flagged = [i for i, (r, _d) in old.items() if r["qcec"] == "not_equivalent"]
    counted = [i for i in flagged if old[i][1] == "wrong_output"]
    missed = Counter(old[i][0]["second_opinion"] for i in flagged if old[i][1] != "wrong_output")
    again = Counter(new[i][1] for i in flagged)
    same = (len(flagged) == 46 and len(counted) == 32 and missed == Counter({"no_information": 12, "hard_timeout": 2})
            and again == Counter({"verified": 22, "unverified": 24})
            and not [i for i, (r, _d) in new.items() if r["qcec"] == "not_equivalent"]
            and all(old[i][0]["distance"] > 1.69 for i in flagged))
    ok &= verdict(same, f"PyZX 0.10.7: QCEC flagged {len(flagged)} of 46 known-bad outputs; the counted rule caught {len(counted)} of 46 "
                        f"({round(100 * len(counted) / len(flagged))}%); on 0.10.8 the same cases give {dict(again)}, none flagged; "
                        f"every flagged distance is above 1.69, so the within-tolerance step cannot apply")
    return ok


def quasar_outcome(row):
    """The pre-registered outcome classes (preregistrations/quasar-output-audit.md, section 4) from the stage labels."""
    labels = [row["A_label"], row["B_label"], row["S_label"]]
    if "not_equivalent" in labels:
        return "not_equivalent"
    if row["A_label"] in EQUIVALENT or row["B_label"] in EQUIVALENT:
        return "proven_equivalent"
    if row["S_label"] == "probably_equivalent":
        return "probably_equivalent"
    return "unresolved"


def check_quasar():
    """Result 4: the Quasar output audit, 201 pairs checked with QCEC 3.11.0."""
    base = "data/quasar/"
    rows = rows_of(f"{base}results.csv")
    first = rows_of(f"{base}results_firstpass.csv")
    derived = [quasar_outcome(r) for r in rows]
    counts = Counter(derived)
    want = Counter({"proven_equivalent": 193, "not_equivalent": 8})
    ok = verdict(counts == want and derived == [r["outcome"] for r in rows] and len({(r["case"], r["output_file"]) for r in rows}) == 201,
                 f"Quasar audit, {len(rows)} pairs: proven equivalent {counts['proven_equivalent']}, probably equivalent "
                 f"{counts['probably_equivalent']}, not equivalent {counts['not_equivalent']}, unresolved {counts['unresolved']}")
    conflict = [r for r in rows if "not_equivalent" in (r["A_label"], r["B_label"], r["S_label"])
                and (r["A_label"] in EQUIVALENT or r["B_label"] in EQUIVALENT)]
    worst = {}
    rank = ["proven_equivalent", "probably_equivalent", "unresolved", "not_equivalent"]
    for r, d in zip(rows, derived):
        worst[r["case"]] = max(worst.get(r["case"], d), d, key=rank.index)
    per_case = Counter(worst.values())
    ok &= verdict(not conflict and per_case == Counter({"proven_equivalent": 168, "not_equivalent": 8}),
                  f"  per case (worst pair): {dict(per_case)}; stage conflicts {len(conflict)}")
    bad = [r for r, d in zip(rows, derived) if d == "not_equivalent"]
    disagree = [r for r in rows if (r["outcome"] != "not_equivalent") == (r["M2_equal"] == "False")]
    independent = sum(r["M2_independent"] == "True" for r in bad)
    ok &= verdict(len(bad) == 8 and all(r["M2_equal"] == "False" for r in bad) and independent == 7
                  and len(disagree) == 9 and all(r["case"].startswith("TFIM_step_") for r in disagree)
                  and {r["case"] for r in disagree} == {r["case"] for r in rows if r["m1_m2_disagree"] == "True"},
                  f"  second method: agrees on {len(bad)} not-equivalent pairs (independent of QCEC on {independent}), "
                  f"disagrees with QCEC on {len(disagree)} pairs (all TFIM)")
    repaired = {(r["case"], r["output_file"]) for r in rows if r["repaired_register"] == "True"}
    unresolved = {(r["case"], r["output_file"]) for r in first if quasar_outcome(r) == "unresolved"}
    ok &= verdict(len(first) == 201 and Counter(quasar_outcome(r) for r in first) == Counter({"proven_equivalent": 188, "not_equivalent": 8, "unresolved": 5})
                  and repaired == unresolved and len(repaired) == 5,
                  "  first pass: 5 pairs unresolved on a register name, all proven equivalent after the registered repair")
    summary = json.load(open(f"{base}summary.json", encoding="utf-8"))
    ok &= verdict(summary["pairs"] == 201 and summary["cases"] == 176 and summary["disagreements"] == 9
                  and summary["per_pair_outcome"] == dict(counts) and summary["per_case_worst_outcome"] == dict(per_case),
                  "  summary.json against the rows")
    control = json.load(open(f"{base}control_results.json", encoding="utf-8"))["results"]
    below = [c for c in control if c["mutant"] in ("m5_rz_1e-9", "m6_rz_1e-12")]
    must = [c for c in control if c["in_range"] and c not in below]
    ok &= verdict(len(control) == 69 and len(must) == 45 and all(c["m1_class"] == "not_equivalent" for c in must)
                  and len(below) == 20 and all(c["m1_class"] == "proven_equivalent" for c in below),
                  f"  positive control: {len(control)} cases, {sum(c['m1_class'] == 'not_equivalent' for c in must)} of {len(must)} "
                  f"that must be flagged are flagged; {len(below)} faults of 1e-9 or 1e-12 not flagged")
    # Addendum 2 (post hoc): the re-check of the 8 pairs
    pairs = json.load(open(f"{base}recheck_reorder.json", encoding="utf-8"))
    extra = json.load(open(f"{base}recheck_extra.json", encoding="utf-8"))
    structure = [p["structure"] for p in pairs["pairs"].values()]
    plain = all(s["in"]["qregs"] == s["out"]["qregs"] and s["same_active_set"]
                and all(s[w][k] == 0 for w in ("in", "out") for k in ("measure", "reset", "barrier", "if")) for s in structure)
    diagonal = [n for n, e in extra.items() if "max_offdiag_of_Uin_dagger_Uout" in e and e["max_offdiag_of_Uin_dagger_Uout"] < 1e-14
                and len(e["distinct_relative_phases_over_pi"]) == 2]
    not_diag = [n for n, p in pairs["pairs"].items() if p.get("input_side_monomial") and not p["input_side_monomial"]["monomial"]]
    basis = [n for n, e in extra.items() if "basis_inputs" in e and all(abs(b["overlap_abs"] - 1) < 1e-9 for b in e["basis_inputs"])]
    tfim = [t["max_elem_diff"] for t in pairs["tfim"].values()]
    ok &= verdict(len(structure) == 8 and plain and len(diagonal) == 3 and len(not_diag) == 3 and basis == ["tof_10__total_step11"]
                  and len(tfim) == 9 and 2.4e-8 <= min(tfim) and max(tfim) <= 2.5e-7,
                  f"  re-check of the 8: registers, qubits touched and measurements equal in all {len(structure)}; {len(diagonal)} differ by a diagonal phase only, "
                  f"{len(not_diag)} are not of that kind, 1 is consistent with it, 1 not tested; the 9 TFIM pairs agree at {max(tfim):.1e}")
    # Later records (2026-11-05, not part of the registered rule): the rewrite-rule check and the version check
    rules = json.load(open(f"{base}rule_check/rule_check.json", encoding="utf-8"))
    want = {"rules.txt": (33, 5, 1), "rules_pairwise.txt": (2408, 520, 110), "rules_full.txt": (9011, 0, 1)}
    kinds = ("exact", "global_phase_only", "unparsed")
    got = {n: tuple(rules[n]["counts"].get(k, 0) for k in kinds) for n in want}
    other = sum(v for n in want for k, v in rules[n]["counts"].items() if k not in kinds)  # relative phase or any mismatch
    ok &= verdict(got == want and other == 0,
                  f"  rule check: exact / global phase only: {got['rules.txt'][0]} / {got['rules.txt'][1]} in rules.txt, "
                  f"{got['rules_pairwise.txt'][0]:,} / {got['rules_pairwise.txt'][1]} pairwise, {got['rules_full.txt'][0]:,} / {got['rules_full.txt'][1]} full; "
                  f"relative phase or other mismatch: {other}")
    version = json.load(open(f"{base}version_check/compare_versions.json", encoding="utf-8"))
    files = len({r["case"] for r in rows}) + len({(r["case"], r["output_file"]) for r in rows})
    same = (version["pair_rows"] == len(rows) == 201 and version["pair_status"] == {"identical": 201}
            and version["changed_or_missing_pairs"] == [] and version["pair_file_status"] == {"identical": files} and files == 377
            and all(v["identical"] for v in version["rule_files"].values()) and len(version["rule_files"]) == 4
            and version["run_files"]["changed"] == 0)
    ok &= verdict(same, f"  version check (Zenodo 19571754, the version the paper cites): {version['pair_status']['identical']} of {version['pair_rows']} pairs identical, "
                        f"{version['pair_file_status']['identical']} files, {len(version['rule_files'])} rule files identical")
    source = json.load(open(f"{base}source.json", encoding="utf-8"))
    readme = Path("code/quasar_output_audit/README.md").read_text(encoding="utf-8")
    table = Path("code/quasar_output_audit/FOR_AUTHORS.md").read_text(encoding="utf-8")
    cited = source["paper_cited_version"]
    good = (re.fullmatch(r"[0-9a-f]{64}", source["sha256"]) and re.fullmatch(r"[0-9a-f]{32}", cited["md5"])
            and cited["md5"] in Path("code/quasar_output_audit/version_check/README.md").read_text(encoding="utf-8")
            and source["md5"] in readme and f"{source['bytes']:,}" in readme
            and all(r["case"] in table for r in bad))
    ok &= verdict(good, f"  Quasar artifact (Zenodo {source['zenodo_record']}): size and md5 as in the audit's notes, sha256 recorded "
                        f"(the archive is not published here, so its hash is not re-computed)")
    return bool(ok)


NO_CHECK = ("per-step only", "by construction", "not stated")


def chapman(a, b, both):
    return round((a + 1) * (b + 1) / (both + 1) - 1)


def check_posthoc():
    """The checks run after a release (v3.3): Result 4's QCEC 3.12.0 re-run, Result 2's exposure check and Result 5's
    post-freeze rows. Recorded answers only; nothing is re-run."""
    ok = True
    # Result 4: QCEC 3.12.0 on the 9 TFIM pairs, 2 TFIM controls and the 10 pairs that rest on QCEC alone.
    base = "data/quasar/qcec312-rerun/"
    lines = Path(base + "tfim_rerun.out").read_text(encoding="utf-8").splitlines()
    table = [[c.strip() for c in l.strip("|").split("|")] for l in lines if l.startswith("| TFIM")]
    repro = [l.split(": ", 1)[1].split() for l in lines if l.startswith("#1134 reproducer")]
    alone = [l.split() for l in Path(base + "qcec_alone_rerun.out").read_text(encoding="utf-8").splitlines()[1:] if l.strip()]
    same = (lines[0].startswith("qcec 3.12.0") and len(table) == 11
            and [r[2] for r in table] == ["not_equivalent"] * 9 + ["equivalent"] * 2
            and max(float(r[8]) for r in table[:9]) < 1e-8 and min(float(r[7]) for r in table[:9]) > 1e-8
            and [r[2] for r in repro] == ["not_equivalent"] * 5 + ["equivalent"]
            and len(alone) == 10 and len({(a[0], a[1]) for a in alone}) == 10 and all(a[2] in EQUIVALENT for a in alone))
    ok &= verdict(same, f"Result 4, QCEC 3.12.0 re-run (post hoc): TFIM {sum(r[2] == 'not_equivalent' for r in table[:9])} of 9 not equivalent, "
                        f"controls {sum(r[2] == 'equivalent' for r in table[9:])} of 2 equivalent, QCEC-alone pairs "
                        f"{sum(a[2] in EQUIVALENT for a in alone)} of 10 equivalent; issue 1134 reproducer as fixed")

    # Result 2: dense (6 to 10 qubits) and random-state (11 to 18) distances of the decided outputs, against 1e-8.
    base = "data/audit/qcec312-exposure/"
    dense, states = jsonl(base + "r2_dense.jsonl"), jsonl(base + "r2_states_11_18.jsonl")
    calib, summary = jsonl(base + "r2_states_calib.jsonl"), json.load(open(base + "r2_classify.json", encoding="utf-8"))["summary"]
    rows = [(r["key"], r["fro"]) for r in dense] + [(r["key"], r["est"]) for r in states]
    keys = {k for k, _ in rows}
    above = [(k, v) for k, v in rows if v > 1e-8]
    tools = Counter(k.rsplit(":", 1)[1] for k, _ in above)
    qiskit = sorted(v for k, v in above if k.endswith(":qiskit"))
    other = max(v for k, v in above if not k.endswith(":qiskit"))
    tol = {"qiskit": 1e-05, "tket-swaps": 1e-04, "tket-noswaps": 1e-04, "pyzx": 1e-09}
    outside = [r["key"] for r in dense if r["op"] > 1e-9 and r["op"] > r["gates_in"] * tol[r["key"].rsplit(":", 1)[1]]]
    by_key = {r["key"]: r["fro"] for r in dense}
    calib_ok = all(r["key"] in by_key and (r["est"] > 1e-8) == (by_key[r["key"]] > 1e-8) for r in calib)
    table = [[c.strip() for c in l.strip().strip("|").split("|")] for l in
             Path(base + "r2_dropped_gates.out").read_text(encoding="utf-8").splitlines() if l.startswith("| boundary") or l.startswith("| random")]
    drops = {t[0]: [float(a) for a in re.findall(r"cu1 ([0-9.e+-]+) x", t[2])] for t in table}
    gates = {t[0]: re.findall(r"(\w+) [0-9.e+-]+ x\d+", t[2]) for t in table}
    shape = sum(1 for t in table if drops[t[0]] and set(gates[t[0]]) == {"cu1"} and 1e-5 <= max(drops[t[0]]) <= 1e-4)
    nodrop = [t[0] for t in table if t[2] == "none"]
    near = sum(0.862e-8 < r["est"] <= 1.063e-8 for r in states)  # inside the calibrated est/fro range 0.862 to 1.063
    same = (len(dense) == 1835 and len(states) == 1474 and len(keys) == len(rows) == 3309
            and {r["n"] for r in dense} <= set(range(6, 11)) and {r["n"] for r in states} <= set(range(11, 19))
            and summary["pairs"] - summary["measured"] == 530 and summary["measured"] == 3309
            and len(above) == 84 and tools == {"qiskit": 77, "tket-swaps": 3, "tket-noswaps": 2, "pyzx": 2}
            and round(max(v for _, v in above), 6) == 7.0e-05 and sum(v < 2e-6 for v in qiskit) == 1
            and other <= 5e-6 and not outside and len(calib) == 218 and calib_ok
            and sorted(t[0] for t in table) == sorted(k for k, v in above if k.endswith(":qiskit"))
            and shape == 76 and nodrop == ["random:random:569:qiskit"] and near == 3)
    ok &= verdict(same, f"Result 2, QCEC issue 1134 exposure (post hoc): {len(keys):,} measured, {len(above)} above 1e-8 "
                        f"(Qiskit {tools['qiskit']}, tket {tools['tket-swaps'] + tools['tket-noswaps']}, PyZX {tools['pyzx']}), "
                        f"largest {max(v for _, v in above):.1e}; outside the audit's rule up to 10 qubits: {len(outside)}; "
                        f"calibration {sum(1 for _ in calib)} pairs on the same side; {shape} Qiskit outputs drop a cu1 of 1e-5 to 1e-4 "
                        f"(r2_dropped_gates.out), 1 drops none; {near} state estimates within the calibrated error of 1e-8")

    # Result 5: the post-freeze rows. Main corpus papers found in the citation frame by id, plus row 11 by title.
    with open("data/survey/papers.csv", encoding="utf-8", newline="") as f:
        papers = list(csv.DictReader(f))
    with open("data/survey/post-freeze/rows.csv", encoding="utf-8", newline="") as f:
        late = list(csv.DictReader(f))
    frame = json.load(open("data/survey/post-freeze/frame-quartz-voqc.json", encoding="utf-8"))
    blob = [json.dumps([w.get("doi"), w.get("ids"), [(l or {}).get("landing_page_url") for l in w.get("locations") or []]]).lower()
            for w in frame]
    main = [r for r in papers if r["stratum"] == "main"]
    found = {r["row"] for r in main if any(re.sub(r"v\d+$", "", r["id"].lower().split(":", 1)[-1]) in b for b in blob)}
    found |= {"11"} if any("lazy resynthesis" in (w["display_name"] or "").lower() for w in frame) else set()
    ids = {w["id"].rsplit("/", 1)[-1] for w in frame}
    framed = [r for r in late if r["list"].startswith("frame")]
    missed = [r for r in late if r["list"].endswith("missed three")]
    corpus_no = sum(r["label"] in NO_CHECK for r in main)
    no43 = corpus_no + sum(r["label"] in NO_CHECK for r in missed)
    quarl = [r for r in missed if r["id"] == "arXiv:2307.10120"]
    no42 = no43 - sum(r["label"] in NO_CHECK for r in quarl)
    read = [r for r in framed if r["status"] == "read"]
    no8 = sum(r["label"] in NO_CHECK for r in read)
    exact8 = sum(r["label"] == "all (exact)" for r in read)
    high = no8 + sum(r["borderline_reading"] in NO_CHECK and r["label"] not in NO_CHECK for r in read)
    low = no8 - sum(r["borderline_reading"].startswith("all") and r["label"] in NO_CHECK for r in read)
    early = sum(re.fullmatch(r"arXiv:(\d{2})\d{2}\.\d+", r["id"]) is not None and int(r["id"][6:8]) < 24 for r in framed)
    both = len(found)
    clear = len(framed) + both
    with open("data/survey/post-freeze/screened.csv", encoding="utf-8", newline="") as f:
        screened = list(csv.DictReader(f))
    borderline = sum(r["screen"] == "borderline" for r in screened)
    by_id = {i for i, b in enumerate(blob) if any(k and k in b for k in
             (re.sub(r"v\d+$", "", r["id"].lower().split(":", 1)[-1]) for r in papers))}
    order_ = sorted((i for i in range(len(frame)) if i not in by_id), key=lambda i: frame[i]["publication_date"])
    index = {frame[i]["id"].rsplit("/", 1)[-1]: j for j, i in enumerate(order_)}
    index_ok = (len(order_) == 200 and all(index.get(r["openalex"]) == int(r["frame_index"]) for r in framed + screened)
                and len({r["openalex"] for r in framed + screened}) == len(framed) + len(screened))
    est = (chapman(len(main), clear, both), chapman(len(main), clear - early, both), chapman(len(main), clear + borderline, both))
    order = sorted((int(r["draw_position"]), r["status"]) for r in framed if r["draw_position"])
    # The reading order: random.Random(20261207).sample over the pool at the draw, the clear works other than Quarl
    # plus frame index 30, which screening later moved to borderline (data/survey/post-freeze/draw.py).
    pool = sorted([int(r["frame_index"]) for r in framed if r["id"] != "arXiv:2307.10120"] + [30])
    drawn = [int(r["frame_index"]) for r in sorted((r for r in framed if r["draw_position"]), key=lambda r: int(r["draw_position"]))]
    redraw = random.Random(20261207).sample(pool, len(pool))
    draw_ok = (len(pool) == 20 and redraw[:len(drawn)] == drawn and redraw.index(30) >= len(drawn)
               and any(r["frame_index"] == "30" and r["screen"] == "borderline" for r in screened))
    same = (len(frame) == 219 and all(2024 <= int(w["publication_date"][:4]) <= 2026 for w in frame)
            and sorted(found, key=int) == ["1", "2", "4", "5", "6", "7", "8", "9", "11", "15", "16", "20", "24", "35", "36", "40"]
            and len(late) == 22 and len(framed) == 20 and len(missed) == 3 and all(r["openalex"] in ids for r in framed)
            and (no43, len(main) + len(missed), no42) == (29, 43, 28)
            and len(read) == 8 and (no8, exact8, low, high) == (4, 0, 3, 5)
            and [p for p, _ in order] == list(range(1, 13)) and sum(s != "read" for _, s in order) == 4
            and early == 4 and est == (88, 79, 120) and borderline == 13 and index_ok and draw_ok)
    ok &= verdict(same, f"Result 5, post-freeze rows: with the three misses {no43} of {len(main) + len(missed)} state no check "
                        f"({no42} of 42 without Quarl); frame of {len(frame)} holds {both} corpus papers and {len(framed)} more; "
                        f"{len(read)} read, {no8} no check ({low} to {high}), {exact8} exact; {borderline} borderline in screened.csv; "
                        f"two-list estimates {est[0]}, {est[1]}, {est[2]}; frame_index reproduced for {len(framed) + len(screened)} works: {index_ok}; "
                        f"draw order regenerated from seed 20261207 ({len(drawn)} drawn, index 30 at {redraw.index(30) + 1}): {draw_ok}")

    # Result 5: the Wilson score interval for the cross-family reader's 9 of 10 (data/survey/second-reading/comparison.txt).
    line = next(l for l in Path("data/survey/second-reading/comparison.txt").read_text(encoding="utf-8").splitlines() if l.startswith("reader-4:"))
    k, n = (int(x) for x in re.match(r"reader-4: (\d+) of (\d+) agree", line).groups())
    z = 1.959963984540054
    centre, half = (k / n + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(k / n * (1 - k / n) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    ok &= verdict((k, n, round(centre - half, 2), round(centre + half, 2)) == (9, 10, 0.60, 0.98),
                  f"Result 5, random second reading: reader 4 agreed on {k} of {n}, 95% Wilson score interval {centre - half:.1%} to {centre + half:.1%}")
    return bool(ok)


P0G_EXPECTED = {"C over G": (0.944474, 0.91121, 0.977776), "P over C": (1.086734, 1.036455, 1.141897),
                "P over G": (1.026392, 1.002787, 1.054187), "size 5": (0.883927, 0.831417, 0.93949),
                "size 6": (0.961902, 0.917779, 1.004289), "size 7": (0.990882, 0.955361, 1.034333),
                "C over G repeat": (0.935529, 0.904613, 0.967493)}
P0G_PASSES = {"proven_equivalent", "equivalent_within_bound"}


def cx_count(text):
    return sum(1 for line in text.splitlines() if line.strip().startswith("cx "))


def check_p0g():
    """Result 6: the P0g rule (C over G, upper bound below 1.00; kill line if both P ratios are below 1.00)."""
    ok = True
    sel = json.load(open("data/p0g/selection.json", encoding="utf-8"))
    seed_ok = int(sel["block_hash"][-8:], 16) == sel["seed"] and sel["block_hash"].startswith("0" * 8)
    bad = [n for n, v in sel["circuits"].items()
           if text_hash(Path(f"data/p0g/circuits/{n}.qasm").read_text(encoding="utf-8")) != v["sha"]
           or cx_count(Path(f"data/p0g/circuits/{n}.qasm").read_text(encoding="utf-8")) != v["input_cx"]]
    verdict(seed_ok and not bad and len(sel["circuits"]) == 24,
            f"Result 6 circuits: seed {sel['seed']} from the block hash's last 8 hex digits; "
            f"{24 - len(bad)} of {len(sel['circuits'])} circuits match their hashes and input counts")
    ok &= seed_ok and not bad and len(sel["circuits"]) == 24
    rows = jsonl("data/p0g/records.jsonl")
    score, wrong = {}, []
    for r in rows:
        out = Path(f"data/p0g/outputs/{r['arm']}/{r['circuit']}.qasm")
        passed = r["cls"] in P0G_PASSES
        if passed != r["passed"] or (passed and (not out.is_file() or cx_count(out.read_text(encoding="utf-8")) != r["out_cx"])):
            wrong.append((r["circuit"], r["arm"]))
        score[(r["circuit"], r["arm"])] = r["out_cx"] if passed else r["input_cx"]  # a failed check scores the input
    names = sorted(sel["circuits"])
    complete = [n for n in names if all((n, a) in score for a in "CGP")]
    classes = Counter(r["cls"] for r in rows)
    verdict(not wrong and len(rows) == 72, f"Result 6 records: {len(rows)}, {len(complete)} circuits with all three arms, "
            f"classes {dict(sorted(classes.items()))}; outputs recounted, {len(wrong)} disagree")
    ok &= not wrong and len(rows) == 72

    def ratio(first, second, subset):
        pairs = [(score[(n, first)], score[(n, second)]) for n in subset]
        return (round(geomean(pairs), 6), *interval(pairs))

    got = {"C over G": ratio("G", "C", complete), "P over C": ratio("C", "P", complete),
           "P over G": ratio("G", "P", complete)}
    for size in (5, 6, 7):
        got[f"size {size}"] = ratio("G", "C", [n for n in complete if sel["circuits"][n]["size"] == size])
    repeat = {r["circuit"]: (r["out_cx"] if r["cls"] in P0G_PASSES else r["input_cx"]) for r in jsonl("data/p0g/g-repeat/records.jsonl")}
    pairs = [(repeat[n], score[(n, "C")]) for n in names]
    got["C over G repeat"] = (round(geomean(pairs), 6), *interval(pairs))
    for name, value in got.items():
        same = value == P0G_EXPECTED[name]
        ok &= same
        verdict(same, f"Result 6 {name}: ratio {value[0]}, 95% interval {value[1]} to {value[2]}")

    # Added in v3.2: the controls run, the repeat's outputs, report.json and the report's two repeat readings.
    controls = json.load(open("data/p0g/controls.json", encoding="utf-8"))
    same = (controls["ok"] and len(controls["rows"]) == 16
            and all(c["ok"] and c["expected"] == c["got"] for c in controls["rows"]))
    ok &= verdict(same, f"Result 6 controls before any arm: {sum(c['ok'] for c in controls['rows'])} of "
                        f"{len(controls['rows'])} as expected")
    rep_rows = jsonl("data/p0g/g-repeat/records.jsonl")
    off = [r["circuit"] for r in rep_rows if r["cls"] in P0G_PASSES and cx_count(
        Path(f"data/p0g/g-repeat/outputs/{r['circuit']}.qasm").read_text(encoding="utf-8")) != r["out_cx"]]
    ok &= verdict(not off and len(rep_rows) == 24, f"Result 6 GUOQ repeat: {len(rep_rows)} records, outputs recounted, {len(off)} disagree")
    report = json.load(open("data/p0g/report.json", encoding="utf-8"))
    core = {a: round(sum(r["cpu_s"] for r in rows if r["arm"] == a), 1) for a in "CGP"}
    wtl = [sum(score[(n, "C")] < score[(n, "G")] for n in names), sum(score[(n, "C")] == score[(n, "G")] for n in names),
           sum(score[(n, "C")] > score[(n, "G")] for n in names)]
    as_report = lambda key: (got[key][0], *got[key][1:])
    same = (report["circuits_complete"] == len(complete) and not report["dry"] and report["core_seconds"] == core
            and report["check_failures"] == {a: sum(1 for r in rows if r["arm"] == a and r["cls"] not in P0G_PASSES) for a in "CGP"}
            and (report["primary_C_over_G"]["ratio"], *report["primary_C_over_G"]["ci95"]) == as_report("C over G")
            and (report["P_over_C"]["ratio"], *report["P_over_C"]["ci95"]) == as_report("P over C")
            and (report["P_over_G"]["ratio"], *report["P_over_G"]["ci95"]) == as_report("P over G")
            and all((report["secondary_per_size"][s]["ratio"], *report["secondary_per_size"][s]["ci95"]) == as_report(f"size {s}")
                    for s in ("5", "6", "7"))
            and report["C_vs_G_win_tie_loss"] == wtl and report["outcome"] == "pass" and report["kill_line"] is False)
    ok &= verdict(same, f"Result 6 report.json: ratios, intervals, outcome and win/tie/loss {wtl} as recomputed; "
                        f"mean core-seconds C {core['C'] / 24:.2f}, G {core['G'] / 24:.2f}, P {core['P'] / 24:.2f}")
    for label, pick, want in (("C over the mean of the two G runs", lambda g, h: (g + h) / 2, (0.940, 0.909, 0.972)),
                              ("C over the better of the two G runs", min, (0.953, 0.925, 0.982))):
        pairs = [(pick(score[(n, "G")], repeat[n]), score[(n, "C")]) for n in names]
        value = (round(geomean(pairs), 6), *interval(pairs))
        ok &= verdict(tuple(round(v, 3) for v in value) == want,
                      f"Result 6 {label}: {value[0]}, 95% interval {value[1]} to {value[2]}")
    anchored = [m.groups() for m in re.finditer(r"(?m)^([0-9a-f]{64})  (\S+)$",
                                               Path("reports/p0g-anchors/p0g-prereg.txt").read_text(encoding="utf-8"))]
    here = [(h, p.replace("docs/plans/", "preregistrations/").replace("spikes/", "code/")) for h, p in anchored]
    match = sum(Path(p).is_file() and hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for h, p in here)
    ok &= verdict(match == len(here) == 16, f"Result 6 stamped pre-registration: {match} of {len(here)} file hashes match "
                                             f"the files here (lab paths mapped as in 'Changes for publication')")
    passed = got["C over G"][2] < 1.0 and len(complete) >= 20
    kill = got["P over C"][2] < 1.0 and got["P over G"][2] < 1.0
    verdict(passed and not kill, f"Result 6 outcome: {'pass' if passed else 'null'}; kill line {'met' if kill else 'not met'}")
    ok &= passed and not kill
    return ok


def main():
    ok = True
    rows = list(csv.DictReader(open("data/qaoa/results.csv", encoding="utf-8")))
    rows.sort(key=lambda r: (int(r["size"]), r["case"]))
    got = {"Q": stats(rows, "guoq_300", "cand_300"), "T": stats(rows, "guoq_300", "cand_15"),
           "S long": stats(rows, "star", "cand_300"), "S short": stats(rows, "star", "cand_15"),
           "S* vs GUOQ@300": stats(rows, "guoq_300", "star")}
    for name, value in got.items():
        same = value == EXPECTED[name]
        ok &= same
        print(f"{name}: ratio {value[0]}, 95% interval {value[1]} to {value[2]}  {'matches' if same else 'DIFFERS FROM THE REPORT'}")
    q, t = got["Q"], got["T"]
    pass_q = 1 - q[0] >= GAIN_MIN and 1 - q[2] > 0 and 1 - got["S long"][2] > 0
    pass_t = t[0] <= TIME_RATIO_MAX and t[2] <= TIME_UPPER_MAX and 1 - got["S short"][2] > 0
    print(f"circuits {len(rows)}; pass Q {pass_q}, pass T {pass_t}; outcome {'pass' if pass_q or pass_t else 'null'}")
    ok &= not (pass_q or pass_t) and len(rows) == 145

    manifest = json.load(open("data/qaoa/held_out_manifest.json", encoding="utf-8"))
    bad = [c for c, m in manifest.items() if text_hash(Path(f"data/qaoa/circuits/{c}.qasm").read_text(encoding="utf-8")) != m["sha"]]
    print(f"circuits against the manifest: {len(manifest) - len(bad)} of {len(manifest)} match")
    ok &= not bad

    stamped = Path("reports/qaoa-explore-anchors/qaoa-freeze.txt").read_text(encoding="utf-8").split()[-1]
    config = hashlib.sha256(Path("preregistrations/search_config.json").read_bytes()).hexdigest()
    print(f"frozen search configuration against its timestamped hash: {'matches' if config == stamped else 'DIFFERS'}")
    ok &= config == stamped

    # Result 2: the audit's rule (code/qopt_audit/ledger.py) on its ledger. A row counts as a new wrong output only if
    # every evidence condition holds and it duplicates no known issue; the verdict is fallback when none counts.
    ledger = [json.loads(line) for line in Path("data/audit/ledger.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    counted = [r for r in ledger if r["cls"] == "wrong_output" and r["proved_twice"] and r["second_opinion_ok"]
               and r["tolerance_ok"] and r["reproduces_latest"] and not r["lead"] and r["duplicate_of"] is None]
    dups = sum(1 for r in ledger if r["duplicate_of"])
    print(f"audit ledger: {len(ledger)} rows, {dups} duplicates of known issues, {len(counted)} counted; verdict {'fallback' if not counted else 'needs the full rule'}")
    ok &= len(ledger) == 172 and dups == 170 and not counted

    # The tolerance flag is recomputed, not read: a difference counts only above the reproducer's gate count times the
    # tool's frozen tolerance (code/qopt_audit/frozen.py, build_ledger.py), and a reproducer may have at most 50 gates.
    tol = {"qiskit": 1e-05, "tket-swaps": 1e-04, "tket-noswaps": 1e-04, "pyzx": 1e-09}
    flag_off = [r["id"] for r in ledger
                if (r["distance"] is None or r["distance"] > r["reproducer_gates"] * tol[r["tool"]]) != r["tolerance_ok"]]
    big = [r["id"] for r in ledger if r["reproducer_gates"] > 50]
    print(f"audit ledger tolerance flags recomputed: {len(ledger) - len(flag_off)} of {len(ledger)} agree; reproducers over 50 gates: {len(big)}")
    ok &= not flag_off and not big

    bases = json.load(open("code/qopt_audit/bases.json", encoding="utf-8"))
    bad = [b for b, h in bases.items() if text_hash(Path(f"code/qopt_audit/bases/{b}.qasm").read_text(encoding="utf-8")) != h]
    print(f"audit base circuits against bases.json: {len(bases) - len(bad)} of {len(bases)} match")
    ok &= not bad and len(bases) == 40

    with open("data/qaoa/runs.csv", encoding="utf-8", newline="") as f:
        timed = list(csv.DictReader(f))
    hours = sum(float(r["seconds"]) for r in timed) / 3600
    print(f"Result 1 timed runs: {len(timed)} rows, {hours:.3f} h (the record: 27.032 h)")
    ok &= len(timed) == 27 and round(hours, 3) == 27.032

    refusals = [json.loads(line) for line in Path("data/qaoa/refusals.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    phase = Counter(r["job"].split("-")[0] for r in refusals)
    block6 = Counter(re.sub(r"-[^-]*$", "", r["job"]) for r in refusals if r["job"].startswith("held-6"))
    attempts = [block6[k] for k in ("held-6", "held-6-resume-1", "held-6-resume-2", "held-6-resume-3")]
    print(f"Result 1 PC-guard refusals: {len(refusals)} ({phase['dev']} development, {phase['held']} held-out); block 6 by attempt {attempts}, total {sum(block6.values())}")
    ok &= (len(refusals), phase["dev"], phase["held"]) == (3221, 656, 2565) and attempts == [720, 720, 659, 53] and sum(block6.values()) == 2152

    explore = [json.loads(line) for line in Path("data/qaoa/exploratory-observations.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    greedy = Counter()
    for row in explore:
        p = next(p for p in row["passes"] if p["pass"] == "x-greedy-reduce")
        greedy["unverified" if not p["verified"] else "win" if p["cx"] < row["input_cx"] else "tie" if p["cx"] == row["input_cx"] else "worse"] += 1
    best = [min([p["cx"] for p in row["passes"] if p["verified"]] + [row["input_cx"]]) / row["input_cx"] for row in explore]
    best_ratio = round(math.exp(sum(math.log(b) for b in best) / len(best)), 4)
    print(f"Result 1 exploratory passes: x-greedy-reduce {greedy['win']} wins, {greedy['tie']} ties, {greedy['worse']} worse, {greedy['unverified']} unverified; best of the three per circuit {best_ratio} of the input")
    ok &= [greedy[k] for k in ("win", "tie", "worse", "unverified")] == [5, 20, 4, 3] and best_ratio == 0.9758

    # Result 5: the survey's counts from its per-paper table.
    with open("data/survey/papers.csv", encoding="utf-8", newline="") as f:
        papers = list(csv.DictReader(f))
    main = [r for r in papers if r["stratum"] == "main"]
    apart = [r for r in papers if r["stratum"] != "main"]
    no_check = sum(r["label"] in ("per-step only", "by construction", "not stated") for r in main)
    exact = sum(r["label"] == "all (exact)" for r in main)
    every = sum(r["label"] in ("all (exact)", "all (approximate)", "verified compiler") for r in apart)
    print(f"Result 5: {len(main)} papers in Table 2, {no_check} state no final-output check, {exact} an exact check of every output; separate group {every} of {len(apart)} check or prove every output")
    ok &= (len(main), no_check, exact, len(apart), every) == (40, 27, 4, 9, 7)

    ok &= check_pyzx()
    ok &= check_quasar()
    ok &= check_p0g()
    ok &= check_posthoc()

    sums = [line.split("  ", 1) for line in Path("SHA256SUMS").read_text(encoding="utf-8").splitlines()]
    wrong = [n for h, n in sums if not Path(n).is_file() or hashlib.sha256(Path(n).read_bytes()).hexdigest() != h]
    print(f"SHA256SUMS: {len(sums) - len(wrong)} of {len(sums)} match")
    ok &= not wrong
    listed = {n for _h, n in sums}
    present = {p.as_posix() for p in Path(".").rglob("*") if p.is_file() and p.as_posix() != "SHA256SUMS"
               and ".git" not in p.parts and "__pycache__" not in p.parts}
    unlisted = sorted(present - listed)
    print(f"files not listed in SHA256SUMS: {len(unlisted)}{' ' + str(unlisted[:5]) if unlisted else ''}")
    ok &= not unlisted
    print("ALL CHECKS PASS" if ok else "SOME CHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
