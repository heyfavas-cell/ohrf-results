# PyZX positive control for the audit's null, 2026-11-04

The toolchain audit (`2026-10-28-audit-spike.md`) found no counted wrong output in Qiskit, tket, PyZX or QCEC. Nobody had measured how often its checking pipeline catches a wrong output that is really there. This record runs that check once, on one known bug, over 100 cases.

**Scope.** `full_optimize` and `basic_optimization` were outside the audit's registered scope. The audit ran PyZX only as `full_reduce` plus `extract_circuit` at pin 0.10.7. Its null holds for that path at that version. PyZX 0.10.8 changed `full_reduce` and fixed `basic_optimization` and `full_optimize`, so the null says nothing about 0.10.8. This control does not change the audit's result or its registration, and the audit code is untouched.

## The known bug

PyZX 0.10.7 applies an `XPhase` gate to the wrong qubit in `basic_optimization` once it has rewritten a CNOT pair into a SWAP. `full_optimize` and `phase_block_optimize` call it, so they are affected too. PyZX 0.10.8 (2026-11-01) fixes it. On the upstream example (`CNOT(1,0)`, `CNOT(0,1)`, `XPhase(1, 1/2)`), 0.10.7 gives an output that `verify_equality` rejects for both `basic_optimization` and `full_optimize`, and 0.10.8 gives an equivalent one for both.

## What ran

- Scripts: `spikes/qopt_audit/positive_control/run.py` and `dense_check.py`. `run.py` uses the audit's own schedule, generator, `observe` step (QCEC, two confirmations, tolerance, second opinion) and PyZX rebase, and adds two configurations: `full_optimize` and `basic_optimization` on its own. `dense_check.py` measures the dense phase distance of every output QCEC left undecided.
- Pins as the audit's, except PyZX: qiskit 2.5.2, pytket 2.18.4, mqt.qcec 3.10.2, PyZX 0.10.7 in one throwaway environment and 0.10.8 in another, Python 3.13.
- Sample: the first 100 cases of the audit's schedule with at most 10 qubits (the audit's dense-check limit): 54 boundary variants and 46 random circuits. Larger cases were skipped because QCEC runs to its wall on them.
- Tolerance: the audit's PyZX entry, 1e-9 per gate. Raw rows are in `spikes/qopt_audit/positive_control/results/`.

## Numbers

`full_optimize` accepts only Clifford+T circuits. It raised a TypeError on all 89 random-angle cases and verified the 11 boundary cases it accepted, on both versions. It gave no positive of its own. `basic_optimization` accepts any angle and carries the result.

`basic_optimization`, 100 cases, QCEC proven equivalent, unresolved and flagged shown separately:

| Pipeline result | 0.10.7 | 0.10.8 |
|---|---|---|
| verified (QCEC proves equivalent) | 47 | 69 |
| unverified (QCEC undecided) | 7 | 31 |
| wrong_output (counted) | 32 | 0 |
| oracle_disagreement (not counted) | 14 | 0 |

- **Catch rate on 0.10.7: 32 of 46, 70%.** The 46 are the outputs QCEC called not equivalent twice. All 46 are random-angle circuits. The 32 counted ones also have a second opinion saying not equivalent, with dense distance 1.70 to 2.00.
- **Misses by reason: 14 of 46.** QCEC flagged all 14, but the second opinion could not confirm: it returned no information on 12 and hit its wall on 2. The pipeline's rule files these as oracle disagreements, not wrong outputs. Their dense distance is 2.00 each, so they are wrong outputs the rule did not count.
- **Unresolved, kept apart.** 7 outputs on 0.10.7 and 31 on 0.10.8 are unverified: QCEC returned no information (6 and 28) or hit its wall (1 and 3). `dense_check.py` gives each a dense distance of at most 6.7e-9, below the audit's tolerance of 1e-9 per gate times the gate count, so a second tool finds all 38 equivalent to rounding. They are not counted as passes in the table.
- **Same cases on 0.10.8.** The 46 cases flagged on 0.10.7 give 22 verified and 24 unverified on 0.10.8 (equivalent to rounding by the dense check); none is flagged. The other 54 cases are unchanged in kind where verified on both (47) or unverified on both (7).

## What it means for the audit's null

On one real, known wrong-output bug in a path it did not run, the audit's checking pipeline counts 32 of 46 wrong outputs (70%), and QCEC flags all 46. The rule the audit set for a counted finding misses the rest because its second opinion cannot always decide. So the null is not blind to wrong outputs of this kind, and the pipeline's recall on a bug like this is 70% counted. That is one bug in one tool at 10 qubits or fewer.

## Compute and how the run went

- 0.10.7: 36.5 minutes for the 100 cases. 0.10.8: 51.0 minutes for the first 72 cases, where its 50-minute cap stopped it, then a resume (`run.py` on the same output folder) that finished the last 28 cases in 16.6 minutes.
- Total 104.1 minutes for the two runs, plus about 15 minutes for a 4-case smoke run and a first launch that included 20-qubit cases and was stopped. About 2 hours in all. **That is past the brief's 1-hour cap**, because the cap was set per run while the 0.10.8 run needed a resume and QCEC runs to its wall on undecided cases.
- The session restart on 2026-11-04 did not interrupt a run; the runs ended before it.

## Limits

- One bug, one tool, 10 qubits or fewer.
- `full_optimize` was not exercised on non-Clifford+T circuits, so this does not test the pipeline on that function.
- The 70% catch rate is for this bug and this second-opinion rule; it is not a recall for the audit's other tools.
