# Audit of Quasar's published outputs with QCEC

Private until the Quasar authors have seen it (D-173 proposal). Rule: [PREREG.md](PREREG.md), committed before any
check was run, plus Addendum 1 (a register-name fix, committed before the affected pairs were rerun).

This checks the optimized circuits that the Quasar authors published. It does not re-run Quasar and does not re-test
their claim about gate-count reductions.

## Data and attribution

Artifact of "Equality Saturation for Quantum Circuit Optimization" (Yang, Raun, Tao, Gu; PACMPL 2026,
doi 10.1145/3808254), Zenodo record 19055645, file `quasar-artifact.tar.gz` (14,862,697 bytes,
md5 `a5c61fe30982b379cd33946b740c8be7`), licensed CC-BY-4.0. The archive is not stored in this repository.
`select_pairs.py` re-implements, in our own code, the selection rule of the artifact's `scripts/benchmark_select_best.py`.
Nothing in the archive was executed; its files were read as text.

## Result (QCEC 3.11.0 / mqt-core 3.11.0, configuration in PREREG.md section 3)

Pairs: 176 cases, 201 distinct (input, output) pairs (the outputs behind the best-cx, best-total-gates and
best-fidelity numbers of each case; 151 cases have one file serving all three).

| Outcome class (per pair) | Pairs |
|---|---|
| proven equivalent | 193 |
| probably equivalent | 0 |
| not equivalent | 8 |
| unresolved | 0 |
| not run | 0 |

Per case (worst pair of the case): 168 cases proven equivalent, 8 cases with a not-equivalent pair.
Equivalence is up to global phase, identity layout, numerical (see below). Of the 193: 189 proven by the alternating
checker, 4 by the ZX checker after the alternating checker returned no information or hit its time limit
(3 and 1 pairs). 188 also passed the stabilizer-state simulation stage; 5 simulation stages ran out of time with no information.

**The 8 not-equivalent pairs** (all agreed by the second method, none flagged by only one):

| Case | Output file | Qubits | Gates in / out | Second method |
|---|---|---|---|---|
| mod_mult_55 | fidelity_step12 | 9 | 147 / 114 | dense unitary: differs (max element difference 0.77) |
| vqe_uccsd_n4 | total_step8 | 4 | 220 / 171 | dense unitary: differs (1.22) |
| vqe_nativegates_ibm_tket_8 | total_step5 | 8 | 535 / 125 | dense unitary: differs (0.71) |
| vqe_4 | total_step11 | 4 | 509 / 268 | dense unitary: differs (0.83) |
| tof_10 | total_step11 | 19 | 518 / 277 | random states: overlap 0.75 |
| csum_mux_9 | 2q_step8 | 30 | 476 / 448 | QCEC construction checker: not equivalent (ZX: no proof). Not independent of QCEC. |
| rd53_131 | total_step9 | 7 | 649 / 361 | dense unitary: differs (0.77) |
| sf_274 | total_step9 | 6 | 927 / 606 | dense unitary: differs (0.77) |

Exploration, outside the registered rule (`explore_case_files.py`, output in `results/explore_not_equivalent_case_files.txt`):
in the 7 cases with at most 20 qubits, the other run files of the same case folders mostly match the input (second
method), and several of the files that do not are among the shortest in their folder. For vqe_4, `total_step10` (271 gates) matches the input
and `total_step11` (268 gates) does not; the two differ in a few dozen lines. This work did not find the cause. It
does not say whether the fault is in Quasar, in how the artifact was assembled, or in how a step file was saved.
A "not equivalent" here means: QCEC and a second method both say the two published files compute different
operators.

**Disagreements between the two methods: 9 pairs** (TFIM_step_10_4 to _80_4 and TFIM_step_100_8; the second
method's largest element difference is 2.4e-8 to 2.5e-7, QCEC says equivalent). Both are right under their own
tolerance: the second method's is 1e-9, QCEC flagged a 1e-6 rz in the control and not a 1e-9 one. The inputs
contain angles as small as about 3e-8; the cause of the 1e-7 differences was not established. Reported as a
disagreement, neither answer overrules the other.

**Register repair (Addendum 1).** 5 of the 201 published output files (adder_9 twice, hlf_10, multiply_10,
qaoa_10) declare `qreg node[...]` in their own header but apply their gates to `q[...]`, so as published they
are not valid OpenQASM and QCEC rejects them ("Usage of unknown quantum register"). In the first pass these 5
pairs were `unresolved` (`results/results_firstpass.csv`). After renaming the declaration to `q` they are proven
equivalent. Their rows carry `repaired_register` = True. 15 outputs had no header; the input's header was prepended
(`header_added` = True).

## Positive control (before the main run)

Run with the same harness; full rows in `results/control_results.json`. All 69 cases:
- Group C1 (QCEC issue 1084 / Qiskit #16164: CRZ control and target swapped, three pairs): all flagged not equivalent
  by the alternating checker (and the simulation stage).
- Group C2 (barghouthi/quantum-optimizer-bugs, 6 circuit pairs): all flagged not equivalent by the alternating
  checker, **except** that for the qBraid pair the alternating checker said `equivalent_up_to_global_phase` for
  `u3(0,1e17,0); rz(-1e17)` against `rz(pi)`, which is identity against Z; the simulation stage refuted it, so the ladder's
  class was not equivalent with a stage conflict. That pair has angles of 1e17, far beyond the largest angle in
  the Quasar files (53.3), so the rule counted it as outside the audited range. Also, the stabilizer simulation
  stage said "probably equivalent" for 4 of the 5 C2 pairs that the alternating checker refuted; the simulation
  stage is a weak refuter for rz-only differences.
- Group C3 (faults in 10 real Quasar pairs): swapped cx, deleted rz, appended rz(1e-3) and rz(1e-6): all 40 flagged by the
  alternating checker. Appended rz(1e-9) and rz(1e-12): not flagged, 20 of 20. The second method also flagged
  all four fault kinds and also not the 1e-9 and 1e-12 ones.
- Detection floor: a single rotation of 1e-6 is flagged, one of 1e-9 is not. Nothing between was tested.
  (The TFIM disagreements sit in that gap.)
- The second method does not support crz, swap or u3, so C1 and some of C2 were not checked by it.
- Must-flag misses: 0. The control was run with the harness before Addendum 1; the control pairs all use register `q`,
  which the fix does not touch.

## Addendum 2: reordering-aware recheck of the 8 pairs (post-hoc, exploratory)

Written after the results (see PREREG.md, Addendum 2). Scripts `recheck_reorder.py`, `recheck_extra.py`,
`recheck_phase_pattern.py`; outputs `results/recheck_reorder.json`, `results/recheck_extra.json`,
`results/recheck_phase_pattern.txt`. About 60 CPU seconds (cap 900).

**Structure of the raw files (all 8 pairs).** Same register name, size and order in input and output for every pair.
No measure, reset, barrier or conditional lines, no layout comments, no declared ancillas in any of the 16 files. The set of
qubits touched is identical in input and output in every pair. (The tof_10 output has an extra unused `creg c[16]`;
rd53_131 and sf_274 use a 16-qubit register with 7 and 6 qubits touched, in both files.) So nothing in the files points to a
layout, measurement or assembly difference.

**QCEC 3.11.0 options** (alternating checker): output permutation back-propagated, all rewriting optimizations off: not
equivalent for all 8. Partial equivalence with all ancillae garbage: equivalent up to global phase for mod_mult_55, rd53_131 and sf_274;
not equivalent for the other 5. QCEC cannot search for an unknown permutation.

**Dense test** (up to 9 qubits, six pairs): the mismatch operator `U_in^dagger U_out` (and `U_out U_in^dagger`) is tested for being a monomial
matrix whose index map is a qubit permutation with optional flips; a same-relabelling search over all qubit permutations runs for up to 8 qubits.

| Pair | Class | Evidence |
|---|---|---|
| mod_mult_55 | not equivalent as unitaries; differs by a diagonal phase operator only | mismatch is diagonal (off-diagonal 7e-16), phase -pi/2 on half of the 512 basis states, 0 on the rest, not a parity of bits; identity index map, so no reordering; QCEC partial-equivalence mode accepts it |
| rd53_131 | same | diagonal (2e-15), -pi/2 on 64 of 128 basis states, a parity of two qubits; partial-equivalence mode accepts it |
| sf_274 | same | diagonal (5e-15), a phase of pi/2 on half of the 64 basis states, set by one qubit alone (an S-type phase on one qubit); partial-equivalence mode accepts it |
| vqe_uccsd_n4 | still not equivalent | mismatch not monomial; no permutation found (best overlap 0.11) |
| vqe_nativegates_ibm_tket_8 | still not equivalent | not monomial; best permutation overlap 0.10 |
| vqe_4 | still not equivalent | not monomial; best permutation overlap 2e-6 |
| tof_10 | still not equivalent, probably the diagonal-phase kind (inferred) | 19 qubits, no dense test; on 5 computational-basis inputs the output state equals the input's up to phase (overlap 1.0000), while random states differ; QCEC options: not equivalent |
| csum_mux_9 | still not equivalent | 30 qubits; only the QCEC options were run (all not equivalent); not tested beyond that |

Counts: explained by reordering or layout 0; explained by file assembly 0; still not equivalent as unitaries 8, of which 3 are shown to
differ only by a diagonal phase operator, 1 is consistent with it, 3 are shown not to be of that kind and 1 (csum_mux_9) is untested.
A diagonal-phase difference leaves the output of the circuit unchanged if it is run on a computational-basis input and measured in the
computational basis; it changes the operator, so it matters if the circuit is a part of a larger one. This work does not say whether the
authors intend such differences.

**The 9 TFIM disagreements.** The two methods agree at a tolerance of 2.4e-8 to 2.5e-7 (largest element difference; operator-norm
distance 6.6e-8 to 6.3e-7). For TFIM_step_10_4 and TFIM_step_20_4 the output equals the input with all rz angles below 1e-5 removed
(difference 6e-12 and 4e-11); the inputs contain 3 to 28 such angles, down to 1e-9. For the other seven the outputs keep some small
angles and the match after removal is 6e-7 to 7e-6, so a single pruning threshold does not explain them. Cause not established; the
disagreement stays reported as a disagreement.

## Cost

CPU total charged (control, timing, first pass, rerun): 2,147 s (cap 7,200 s). The 10+3 pair timing step projected 1,820 s
before the full run (actual total for the pairs 2,054 s). The largest single pair took 209.5 s of QCEC CPU. The script stops launching new pairs at 7,000 charged seconds, slightly under the
registered 7,200; it was not reached.

## Limits (scope of this result)

- Holds for QCEC 3.11.0, mqt-core 3.11.0, numpy 2.5.4, Python 3.14.6, Windows, with the configuration in PREREG.md.
- Numerical, not exact: tolerances 2.27e-13 (QCEC DD), trace/fidelity 1e-8, second method 1e-9. A single rotation of
  1e-9 would not be seen.
- Equivalence up to global phase, identity qubit layout. "Equivalent" is not "correct for hardware".
- Covers the 201 selected pairs only, not the other 2,210 run files, not the paper's tables.
- 11 pairs with 21 or more qubits have no independent second method (QCEC ZX and construction were used). One of them is csum_mux_9, a not-equivalent pair.
- Two outputs (qft_10, qft_16) are empty circuits against inputs of 240 and 576 gates; both methods agree the inputs are
  identity up to global phase, so these pass.

## Reproduce

```
python -m venv venv
venv/Scripts/python -m pip install "mqt.qcec==3.11.0" numpy==2.5.4
# artifact extracted into <art>/quasar-artifact (read-only data)
venv/Scripts/python -I audit.py control <art>/quasar-artifact <work>
venv/Scripts/python -I audit.py timing  <art>/quasar-artifact <work>
venv/Scripts/python -I audit.py run     <art>/quasar-artifact <work>
venv/Scripts/python -I audit.py report  <art>/quasar-artifact <work> results
venv/Scripts/python -I explore_case_files.py <art>/quasar-artifact     # exploratory
```

Files: `PREREG.md` (rule and Addendum 1), `select_pairs.py`, `audit.py`, `explore_case_files.py`, `results/results.csv`
(one row per pair: gate counts in and out, outcome, checker, stage labels, CPU seconds, second method),
`results/results_firstpass.csv` (before Addendum 1), `results/records.jsonl` (raw stage records),
`results/control_results.json`, `results/timing.json`, `results/summary.json`.
