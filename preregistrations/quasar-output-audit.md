# Quasar published-output audit: rule fixed before any check is run

Date written: 2026-11-04. This file is the branch's first commit. No checker has been run on any
Quasar pair when it is committed. What was done before it: the archive was downloaded, its checksum
compared, files listed and counted, gate names, qubit counts and angle spellings tallied by text
search, and the QCEC package's options and docstrings were read. No QCEC call has been made on any
circuit. Nothing about the outcome of any real pair is known.

Scope: this audits the optimized circuits that Quasar's authors published. It does not re-run
Quasar, does not re-test their claim (gate-count reductions against other optimizers), and says
nothing about circuits the tool was not published with. The result stays private until the
authors have seen it (D-173 proposal).

## 1. Data

- Source: Zenodo record 19055645, "Equality Saturation for Quantum Circuit Optimization (Artifact)",
  Yang, Raun, Tao, Gu; licence CC-BY-4.0. File `quasar-artifact.tar.gz`, 14,862,697 bytes,
  md5 `a5c61fe30982b379cd33946b740c8be7` (matches the record). Paper: PACMPL 2026,
  doi 10.1145/3808254.
- Handling: the archive is extracted into a new empty folder; nothing in it is executed. Its
  files are read as text. Scripts that read it run with `python -I`.
- Inputs: `benchmarks/circuits/*.qasm`, 176 files, one per case (OpenQASM 2.0, gates rz, sx, x, cx;
  qreg of the case's own size).
- Outputs: `results_provided/runs/<case>/*.qasm`, 2,411 files over 176 cases (intermediate steps and
  variants included).
- Which outputs are "the published outputs": the ones behind the study's own headline numbers.
  The artifact's `scripts/benchmark_select_best.py` picks, for every case, the file with the fewest
  `cx`, the file with the fewest total gates and the file with the highest modelled fidelity
  (ties broken by file size, then name). `select_pairs.py` in this folder re-implements that rule
  and reads the same way. Result of the selection (before any check): 176 cases, 201 distinct
  (input, output) pairs (151 cases have one file serving all three roles, the rest have two
  or three). The audited unit is the pair; reported counts are per pair and per case.
  Other run files (the other 2,210) are not audited; they are not the numbers the study reports.
- Normalisation, applied mechanically and recorded in the CSV: 15 of the 201 selected output files
  (`stepN.qasm`) contain only gate lines with no `OPENQASM`, `include`, `qreg` or `creg` header.
  For those the header of the case's input file is prepended (the artifact does the same in its
  `with_header.qasm` files). No other edit is made to any file.
- Qubits: both circuits of a pair are read with their declared registers and no layout or output
  permutation (none is declared). Initial layout = output layout = identity. Registers that
  differ in size between input and output are recorded and the pair is run as written.

## 2. Tools and pins (checked 2026-11-04)

- QCEC (PyPI `mqt.qcec`) **3.11.0**, released 2026-10-09, the latest on PyPI today; it pulls
  `mqt-core` **3.11.0** (the 4.x line of mqt-core is not what QCEC 3.11 uses). Release notes of
  both read. Relevant fixes: QCEC issue 1084 (alternating checker treated CRZ control and
  target as symmetric; fixed in mqt-core 3.10.1) and issue 1100 (construction checker reported
  false equivalence on a large GHZ pair; QCEC 3.11.0 treats collapsed DD checks as inconclusive).
- numpy **2.5.4**, Python **3.14.6**, Windows. No Qiskit is used (QCEC reads the OpenQASM itself).
- The installed versions are written into every result row set and into the README.

## 3. Checker method (first method, "M1")

QCEC `verify` with the configuration below, run in a separate worker process per stage so it can
be killed. Everything not listed is the 3.11.0 default.

- `numerical_tolerance` = default (2.27e-13); `trace_threshold` and `fidelity_threshold` = default (1e-8).
- `parallel` = False, `nthreads` = 1, so CPU time equals the worker's own time.
- Optimizations = default (fuse single-qubit gates, reorder, reconstruct swaps, elide permutations).
- Global phase: circuits are compared up to global phase (the optimizer ignores it). QCEC's labels
  `equivalent`, `equivalent_up_to_phase` and `equivalent_up_to_global_phase` all count as
  "equivalent" and the raw label is stored in the CSV.
- Layout handling: none (identity). No partial equivalence, no approximate checking, no ancillae
  or garbage qubits.
- Stage A: `method="alternating"`, cooperative `timeout` 100 s, hard kill at 150 s wall.
  The alternating DD checker can prove or refute equivalence.
- Stage B (only if A returns no_information, times out or is killed): `method="zx"`,
  cooperative timeout 100 s, hard kill at 150 s. The ZX checker can only prove; its
  `probably_not_equivalent` is treated as "no proof", never as "not equivalent".
- Stage S (every pair, after A, independent of A's answer): `method="simulation"`,
  `state_type` = stabilizer, `max_sims` = 22 (default), `seed` = 0, cooperative timeout 60 s, hard kill
  at 90 s. Stabilizer stimuli are used because rz-only differences are invisible to
  computational-basis stimuli. S can refute; if it passes it gives "probably" only.
- The construction checker is not used (it was the checker with the false-equivalent bug in
  issue 1100).

## 4. Outcome classes (reported separately, never merged)

For every pair, from the stage results:

1. **not equivalent**: any stage returns `not_equivalent`. If another stage returned equivalent for the
   same pair, the pair is flagged `stage_conflict` and listed on its own.
2. **proven equivalent**: stage A or B returns an equivalent label and no stage returns not_equivalent.
3. **probably equivalent**: neither A nor B proves, no stage refutes, and S passes all stimuli.
4. **unresolved**: everything else (timeouts, kills, `no_information`, parse or run errors, hard
   kills; the reason is stored). Timeouts are never counted as passes.

Pairs the budget did not reach are reported as **not run** (a fifth, separate count), never as passes.

## 5. Second method ("M2"), independent of QCEC where feasible

Own numpy code (in this folder), gates rz, sx, x, cx only (any other gate makes M2 report
`unsupported` for that pair). Active qubits = union of qubits touched by either circuit; the
others are identity in both and are dropped. Angles are evaluated from the written expressions
in float64.

- M2a, active qubits <= 11: full unitary of each circuit; equal up to global phase if
  the largest element difference after removing the phase is <= 1e-9.
- M2b, 12 to 20 active qubits: 3 Haar-random states (seeded `numpy.random.default_rng(20261104)`),
  equal up to global phase if |<a|b>| >= 1 - 1e-9 for all three.
- M2c, 21 or more active qubits (about 11 pairs): dense methods do not fit. M2 is then QCEC with
  `method="zx"` (stage B run unconditionally) plus `method="construction"` with a 100 s limit.
  These are not independent of QCEC's front end; the CSV marks `m2_independent` = false.

M2 is run on **every pair for which it is feasible** (not only the cases the task names), plus, for
all pairs, stage S. Rule for the second method:
- every pair QCEC classes "not equivalent" or "probably equivalent" or "unresolved": M2 runs and both
  answers are kept;
- every "large" pair (>= 12 active qubits or >= 1,000 gates in either circuit) and every rotation-heavy
  pair (more than 50 rz gates with an angle that is not a multiple of pi/4): M2 runs;
- pairs with <= 11 active qubits: M2a runs (it is cheap);
- If time runs out, M2 priority goes in this order: the first two bullets, then the rest.
A disagreement between M1 and M2 is reported as `m1_m2_disagree` with both answers; neither
overrules the other.

## 6. Time, order, cap

- Cap: **2 CPU hours (7,200 CPU-seconds)** for everything (positive control, timing, main run).
  CPU time is the worker's own `process_time`; a killed worker is charged its full hard-kill wall time.
  BLAS threads are set to 1 (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`).
  Up to 4 workers run at once; this changes wall time only.
- Order: ascending by (gates in input + gates in output), ties by case then file name.
- Timing step: 10 pairs at ranks `floor((k + 0.5) * N / 10)` for k = 0..9 of that order (the middle of each
  decile), plus the 3 largest pairs. Projected total = `(N / 10) * (sum of the 10 decile times)` plus the
  times of the 3 largest. If the projection exceeds 7,200 CPU-s, stop and report: no further
  pair is run. If not, run the rest in order; the 13 timed pairs keep their results (not re-run).
- Running stop rule: when the charged CPU total reaches 7,200 s, stop; remaining pairs are `not run`.

## 7. Positive control (before any real pair)

Run the full M1 ladder (stages A, B-if-needed, S) and M2 where feasible on each pair below. Each must
come out "not equivalent".

Group C1, the bug this checker had (QCEC issue 1084, Qiskit #16164 shape):
1. `crz(2.3) q[0],q[1]` against `crz(2.3) q[1],q[0]`.
2. `crz(1.0) q[0],q[1]` against `crz(1.0) q[1],q[0]`.
3. `swap q[0],q[1]; crz(1.0) q[0],q[1]; swap q[0],q[1]` against `crz(1.0) q[0],q[1]`.

Group C2, the optimizer-bug corpus github.com/barghouthi/quantum-optimizer-bugs (README circuits,
each an input that a tool turned into a wrong output):
1. `rz(1e17); rz(pi); rz(-1e17)` against the empty circuit (Qiskit, PennyLane, Qrisp, CUDA-Q, quilc output).
2. `rz(1e16*pi); rz(pi); rz(-1e16*pi)` against the empty circuit (Cirq).
3. `rz(pi); rz(-1e16*pi)` against the empty circuit (tket).
4. `rz(2147483647*pi/4294967295); rz(2147483648*pi/4294967297)` against the empty circuit (QuiZX).
5. `crz(2*pi) q[0],q[1]` against `cx q[0],q[1]` (MQT QMAP).
6. `u3(0,1e17,0); rz(-1e17)` against `rz(pi)` (qBraid; the output side is written from the README's statement
   that the six emitted gates equal Z, not from the tool's own output).
BQSKit's example has a matrix output and is skipped. The slower small-angle examples are skipped.

Group C3, faults injected into real Quasar pairs: the 10 pairs with the fewest gates that have at least one cx and
two rz; each mutant is made from the **output** file:
- m1 swap control and target of the first cx; m2 delete the first rz whose angle is not a multiple of 2*pi;
  m3 append `rz(1e-3)` on qubit 0; m4 append `rz(1e-6)` on qubit 0 (must be flagged);
- m5 append `rz(1e-9)`, m6 append `rz(1e-12)` (informational: they fix the detection floor, no pass rule).

Pass rule:
- C1, C3 m1 to m4: every one must be "not equivalent" by M1. Any miss: **stop**, report, no main run.
- C2 pairs whose angles all lie inside the range of angles found in the audited Quasar files (the script computes
  that maximum |angle| and prints it): a miss stops the run. C2 pairs with angles beyond that range: a
  miss is reported as outside the audited range and does not stop the run.
- M2, where feasible, must also flag C1 and C3 m1 to m4; a miss is reported (does not stop M1's run, but is
  carried into the results as a limit on M2).
- The detection floor from m5 and m6 is written in the README as the smallest perturbation shown to be flagged.

## 8. What the result will and will not say

- It holds for QCEC 3.11.0 / mqt-core 3.11.0 with the configuration above, for the 201 selected pairs, to the
  tolerance named, up to global phase and with identity layout. It is a numerical equivalence check, not an
  exact one (some outputs carry decimal angles such as a 15-digit pi).
- "Equivalent" is not "correct for hardware or for the paper's claim"; a rotation below the detection floor
  would not be seen.
- It says nothing about the files not selected, about the paper's gate-count numbers, or about how the
  circuits were produced.
- A "not equivalent" is not reported as a Quasar bug until it is confirmed by M2 and read by hand; the
  first report is counts only.

## 9. Output and tags

Per-pair CSV, the script, README with commands and versions, and a dated record in `docs/history`. Proposed tag
for Favas to create on this file's commit before the run: **`quasar-audit-prereg`** (and
`quasar-audit-results` on the merged result). Nothing is posted publicly, nothing goes to the public results
repository, and the authors are not contacted by this work.
