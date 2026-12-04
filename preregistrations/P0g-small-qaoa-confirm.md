# P0g Pass-order search against GUOQ on small QAOA circuits: pre-registration plan (Track (b), I-016)

Status: draft, not tagged. Track (b), new methods (D-177): on top of D-172's 30 core-hours, at most 8 core-hours and 60 founder-minutes a month, starting 2026-12-01. Items marked [STEP 0] are measured before the tag. The tag and the stamp are the founder's.

## 1. The idea under test

P0e (`docs/history/2026-10-30-qaoa-explore.md`) found a pattern after its rule was applied, so it is not a claim (ideas row I-016).
- At size 6, the candidate at 300 s had 0.929 times GUOQ's CNOT count at 300 s: held-out, 11 of 15 circuits, interval about 0.897 to 0.964; development 0.885 on 4 circuits.
- It was about even at size 8, and won 0 of 80 from size 14 up.

**The question:** on fresh QAOA MaxCut circuits of 5 to 7 qubits, at equal time, does the P0e pass-order search keep fewer CNOTs than full GUOQ? And is a specialist phase-polynomial optimizer better than both at this size?

**Prior art** (study, 2026-11-27 and 2026-11-28): no indexed work tests pass-order search against GUOQ on small QAOA circuits. The method itself has precedents, which the public text cites: QTUNER and TuniQ, both pass autotuners. HOPPS (SAT-optimal {CNOT, Rz} synthesis) is out of scope: no code is linked from the paper (checked 2026-11-27), and its blockwise results go only up to 5-qubit blocks. PhasePoly is public and has QAOA in its suite, so it is the third arm. It is a heuristic search (a priority queue and a solution pool), not an exact synthesis. Its paper checks its own outputs: Qiskit unitaries below 8 qubits, and QCEC (Sec. IV-G).

## 2. Arms (all at 300 s per circuit, all outputs checked)

| Arm | What | Pin |
|---|---|---|
| C | The P0e candidate: beam search over the 18-pass pool (width 8, up to 10 steps), the frozen search configuration unchanged | `spikes/qopt_qaoa/search_config.json`, sha256 as in `search_config.sha256`; Qiskit 2.5.2, pytket 2.18.4, PyZX 0.10.7, networkx 3.7, psutil 7.2.2 (P0e `TOOL_PINS`), built from `spikes/qopt_qaoa/container/p0e-candidate.Dockerfile` as local image `ohrf-p0g-armc:p0e-pins` (id `sha256:9ea55f8b45b0ac5d6eff3f923cfb4fb6225c1a69b799a2fcebf533f6c7445395`, Python 3.12.16, built 2026-12-03 on the founder's word, `pip freeze` recorded at build); runs with `--network none` and the repository mounted read-only. 1 CPU and 4 GB, as in P0e |
| G | Full GUOQ, as in P0e | `wisq` 0.2.7 at `97c12a5`, local image `ohrf-wisq:97c12a5` (image id `sha256:d1fc9713d1fe6d872cdb0682028a4a92c9c0ed51a0a7dce72e4ca725ec0ac81b`, built 2026-10-28, recorded at step 0 on 2026-12-01) |
| P | PhasePoly | github.com/ruadapt/PhasePoly at `03c278fe522bd509e4a3c9ba814c0e09239a4279` (2026-08-09), built from `spikes/qopt_qaoa/container/phasepoly.Dockerfile` on base `python@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34` with its own pinned requirements.txt; local image `ohrf-phasepoly:03c278f`, id `sha256:21515ec9d5facdc29ea51647db43cb7a925a961d8011873c27bb91ed930130a5`; runs with `--network none` (step 0.1, 2026-12-01, on the founder's word). 1 CPU and 4 GB, like C and G in P0e (the step 0.1 smoke used 4 cores; the pilot used 1) |

**Budget:** 300 s each for C and G, as in P0e. PhasePoly's run length is set by its search bounds, not a clock; its paper says it "never exceeded 5,500 s" on its largest instance. [STEP 0: fix its bounds (the paper recommends Q = P = 1000), add a 300 s hard kill, record which of the two stops each run, and time P on 3 circuits. Also record the precision with which P prints angles: if it prints short angles, exact mode fails P and P scores its input, which biases against the kill line. Before the tag, decide whether a `pass_rounding` class applies.]

## 3. Circuits: fresh, drawn by a rule

- QAOA MaxCut at sizes 5, 6 and 7, 8 circuits per size (24 in total). Graph kinds by size, since P0e used even sizes only: size 5 erdos_renyi only (a 3-regular graph needs an even node count, and the only 4-regular graph on 5 nodes is K5); size 6 regular3 and erdos_renyi (not regular4: the 4-regular graph on 6 nodes is one graph up to relabelling, with 15 labellings, and P0e used 14, so the freshness rule cannot fill it; found at the harness dry run, 2026-12-03); size 7 regular4 and erdos_renyi. Depths 1 to 4: slot i (0 to 7) of a size gets depth i mod 4 + 1, kind number (i + floor(i/4)) mod K and replicate floor(i/4), so every size has every depth twice and every kind at every depth where it has two kinds. Run order: by sha256 of the seed and the circuit name. Harness: `spikes/qopt_qaoa/p0g.py`.
- **Generator:** `spikes/qopt_qaoa/make_qaoa.py`, with one change: a new circuit seed.
- **Seed:** the last 8 hex digits of the first Bitcoin block mined after the plan's timestamp is confirmed, the same rule as the QSymb re-test.
- **Freshness:** a draw whose edge set matches any P0e circuit of the same size is redrawn from the next sub-seed, so no graph repeats P0e's. The selection file lists every circuit with its hash before any arm runs.

## 4. Checker (the standing rule)

- Every output of every arm is checked against its input with QCEC 3.12.0 (mqt-core 3.12.0), the pin and grader of the QSymb re-test (`spikes/qsymb_retest/grader.py`).
- Exact mode for C and P. Approximate mode at 1e-8 for G, whose resynthesis is approximate, with the same dense distance beside it.
- An output that does not verify scores its input's CNOT count, as in P0e.
- **Positive controls before any arm runs**, as one harness step that must pass, or nothing starts: plan P0f section 8, controls 1, 5, 6, 10, 11, 12, 13 and 14. All of them passed on 2026-11-28 (P0f's post-hoc run). Lesson from P0f: the harness must implement the plan's control table, not a subset of it, and the pre-tag check must verify that it does.

## 5. Rule, fixed now

- **Primary:** the geometric mean, over the circuits that finish all three arms (at least 20 of 24, section 6), of C's CNOT count over G's, with the 95% bootstrap interval of P0e (`score.py`: 10,000 resamples, seed 20261028).
- **Pass:** the upper bound of the interval is below 1.00. Otherwise **null**.
- **Kill line:** if P beats both C and G (each ratio P over arm has its upper bound below 1.00), report "a specialist optimizer beats both at this size", and stop I-016. This holds even if C passes. It shows that a better optimizer exists at this size, not that no pass order wins.
- **Secondary, decides nothing:** the same ratio per size (5, 6, 7), and win, tie and loss counts.
- No significance claim beyond the interval. 24 circuits from one family.

## 6. Compute and founder time

| Item | Core-hours |
|---|---|
| 24 circuits x 3 arms x 300 s, one core each (step 0.3: one core per arm; C and P end early, so about 2.8 to 4 expected, size 7 the longest) | up to 6.0 |
| Checking (QCEC at small sizes; minutes in total) | under 0.5 |
| Step 0 pilot (3 circuits x 3 arms, dry) | under 1.0 |
| **Total** | **under 7.5 (cap 8)** |

Founder minutes: tag and stamp, 10. Reading the result, 20. Downloads OK, 5. That is under 60.

**Stop:** at 8 core-hours (the arms' container CPU seconds plus checking time), or if fewer than 20 of 24 circuits finish all three arms. In either case report "not reached" with the numbers in hand.

## 7. Threats

1. One circuit family, 3 sizes: says nothing beyond QAOA MaxCut at 5 to 7 qubits.
2. GUOQ's objective: P0e ran GUOQ with objective TWO_Q (`frozen.GUOQ`), the CNOT-count objective, and P0g keeps it. (An earlier draft said fidelity; that was wrong.)
3. Exact against approximate: G's outputs are approximate within a bound; the class goes beside every count.
4. Cores: if the arms use different numbers of cores, equal wall time is not equal compute. Step 0 measures it, and the report gives core-seconds beside the ratio.
5. P0e's candidate was tuned on P0e's development circuits, which include size 6. Freshness is by edge set, so at size 6 a fresh regular3 graph is still a relabelling of a graph P0e used (there are only two 3-regular graphs on 6 nodes up to relabelling); only its labels and angles are new.
6. P's budget is set by its search bounds, not by time (with a 300 s hard kill); equal time is not exact for P. Measured at step 0.3: P stopped on its bounds at 45 to 63 s on all 3 pilot circuits, never at the hard kill. C also ends early by its own rule (two restarts in a row with no new state): 51 to 88 s, 1,350 pass calls each. Only G uses the full 300 s. So 300 s is a cap, not equal compute; the report gives core-seconds beside every ratio. Harness rehearsal (2026-12-03, dry) on the largest P0g-shaped circuit (7 qubits, depth 4, 112 CNOTs): C 135 s, P 256 s, close to the kill. Some size-7 circuits may hit P's 300 s kill; a killed P run with no output file scores its input, which biases against the kill line, and the report counts P's hard kills.
7. P is one optimizer, chosen because it is available. A kill result shows that a better optimizer exists, not that no pass order wins.
8. The prior-art search is OpenAlex-indexed and lags new preprints by days to weeks; litsearch is re-run on the tag day.
9. Angle printing: if P prints angles with too few digits, exact checking fails its outputs and they score their inputs (step 0 decides how this is handled). Step 0.3: P prints full-precision angles at size 6, so this does not bite and no `pass_rounding` class is needed on this evidence.
10. GUOQ is not repeatable at 300 s (step 0.3: 51 CNOTs against P0e's 49 on the same circuit, same image and settings). P0g compares only arms run in P0g, never P0e's counts.
11. PyZX 0.10.7, arm C's pin, carries the `to_graph_like` boundary-Hadamard bug fixed in 0.10.9 (PR #594, fixes #593). Arm C's pyzx passes (`passes.py`, `_pyzx_direct`) run `full_reduce` or `clifford_simp` and then `extract_circuit`, and never call `to_graph_like`, so the bug is off C's path. Checked at step 0 in the arm C image (`spikes/qopt_qaoa/pyzx_boundary_check.py`, 37 s): 400 random `CNOT_HAD_PHASE_circuit` circuits (2 to 5 qubits, depth 10 to 40) and the PR's own unit case gave 0 wrong of 801 on C's path (`full_reduce` 401, `clifford_simp` 400, all tensor-equal), while the same circuits with `to_graph_like` inserted gave 9 wrong of 1,200 plus the unit case, so the check can see the bug. The pin stays at 0.10.7 so that C is P0e's frozen candidate. Every output is checked in any case; the report counts C outputs that fail the check and whether their pass sequence ends in a pyzx pass.

## 8. Step 0, before the tag (dry, not counted)

1. Pin PhasePoly: clone, build in a container, record the commit and image digest. Needs the founder's word for the download. Done 2026-12-01 on the founder's word ("Yes, download it"): see section 2. Smoke run, dry, not counted, on P0e's dev-6-erdos_renyi-p2-r0 with `--heap-size 1000 --ends-checked 1000`, 4 cores, 300 s hard kill: finished in 84 s, CX 52 to 44, rx gates passed through unchanged; output proven equivalent in exact mode on QCEC 3.12.0 (dense distance 6e-16); angles printed at full double precision, so threat 9 does not arise at this size and no `pass_rounding` class is needed.
2. Record the `ohrf-wisq:97c12a5` image id. Done 2026-12-01: see section 2.
3. Dry pilot on 3 circuits at size 6, drawn from a dry seed: all three arms, all checked, with cores and memory per arm. Done 2026-12-03 on P0e held-out circuits erdos_renyi-p2-r2, regular3-p4-r1 and erdos_renyi-p3-r1 (dry seed 20261202), 1 CPU and 4 GB per arm, no network. CNOTs in to C / G / P: 44 to 34 / 37 / 38; 72 to 60 / 64 / 64; 60 to 45 / 51 / 45. All 9 outputs pass the check (C and P proven equivalent in exact mode, G within the 1e-8 bound); C's first proposal passed each time. Each arm used 0.98 to 0.99 cores; peak memory at most 0.33 GB. C matched P0e's candidate counts exactly (34, 60, 45) and P matched its 2026-12-02 run, but G gave 37 where it gave 36 the day before (threat 10). Core-seconds per circuit: C 51 to 87, G about 297, P 45 to 63. Pilot compute 0.35 core-hours.
4. Implement the control step (section 4) in the harness, with a test that compares it with this plan's list. Done 2026-12-01: `spikes/qsymb_retest/fixtures.py` runs controls 1, 5, 6, 10, 11, 12, 13 and 14 as P0f section 8 states them (control 10 on a real P0e output, controls 11 and 14 with their dense distances), all 16 fixtures passing on QCEC 3.12.0; `controls_check.py` reads this plan's list and reports 8 of 8 in full (test in `tests/test_gates.py`).
5. Pre-tag check: plan and harness hashes, the control list, the selection rule. Done 2026-12-03: harness dry run (2 circuits at 60 s) and a full rehearsal (1 circuit, 3 arms, 300 s), both dry and thrown away; all 16 control fixtures passed both times; the dry gate passed 12 of 12, with the selection regenerated byte for byte in the arm C image. The dry run found one harness bug, fixed before the tag: when P was killed before writing a file, the copy step took a file from P's working folder. The tag is `p0g-prereg`; `python -m spikes.qopt_qaoa.p0g check` refuses the counted run unless the tag exists, the files it names are unchanged since the tag, and the tag is an ancestor of HEAD.
