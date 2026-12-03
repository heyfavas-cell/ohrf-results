# Audit of Quasar's published outputs with QCEC, 2026-11-04

OD-BV 1 (the founder, 2026-11-04) chose a cheap, self-chosen audit now: check every input and output circuit that the Quasar authors published for equivalence, keep the result private, and offer the per-circuit table to the authors for review. GUOQ's lead author named Quasar as a recent outside test of GUOQ, so the authors may be a real signal before the 2026-12-09 decision (D-172).

**Scope.** This audits the published outputs of "Equality Saturation for Quantum Circuit Optimization" (Yang, Raun, Tao, Gu, PACMPL 2026, doi 10.1145/3808254; Zenodo 19055645, CC-BY-4.0). It does not re-run Quasar and does not re-test the paper's gate-count claim. The rule was committed first: `spikes/quasar_output_audit/PREREG.md`. Work and rows: `spikes/quasar_output_audit/`.

## What ran

- Pairs: 176 cases, 201 distinct (input, output) pairs: the files behind each case's best-cx, best-total-gates and best-fidelity numbers, chosen with the artifact's own selection rule. The other 2,210 run files were not audited.
- Checker: QCEC 3.11.0 (mqt-core 3.11.0, the latest on PyPI today), alternating checker with a ZX fallback and a stabilizer-state simulation stage, up to global phase, identity layout, default tolerances, hard timeouts of 90 to 150 s per stage. A second method of our own (dense unitary up to 11 qubits, three random states up to 20 qubits, QCEC ZX and construction beyond) ran on every pair it could.
- Positive control first (69 cases): the CRZ control/target pair from QCEC issue 1084 / Qiskit #16164, six circuit pairs from the optimizer-bug corpus, and faults injected into 10 real Quasar pairs. Every case the rule required to be flagged was flagged (0 misses). QCEC flags a single added rotation of 1e-6 and does not flag 1e-9.
- Compute: 2,147 CPU seconds charged against the 7,200-second cap (timing step on 13 pairs projected 1,820).

## Numbers

| Outcome (per pair, 201) | Pairs |
|---|---|
| proven equivalent | 193 |
| probably equivalent | 0 |
| not equivalent | 8 (8 cases of 176) |
| unresolved | 0 |

- The 8 not-equivalent pairs (mod_mult_55, vqe_uccsd_n4, vqe_nativegates_ibm_tket_8, vqe_4, tof_10, csum_mux_9, rd53_131, sf_274) are confirmed by a second method in 7 cases. For csum_mux_9 (30 qubits) the second method is QCEC's own construction checker, so it is not independent. The cause was not looked into.
- 9 TFIM pairs: QCEC says equivalent, the second method (tolerance 1e-9) shows differences of 2e-8 to 3e-7 (largest element difference). Reported as a disagreement.
- 5 published output files declare register `node` but use `q`, so they are not valid OpenQASM as published. They were unresolved in the first pass and are proven equivalent after renaming the declaration (Addendum 1 of the rule, written before the rerun).

## Addendum 2: reordering-aware recheck of the 8 (post-hoc)

After the results, the 8 not-equivalent pairs were checked for reordering, layout and file-assembly causes (`spikes/quasar_output_audit/README.md`, Addendum 2; about 60 CPU seconds). No pair is explained by either: registers, touched qubits and (absent) measurements, resets and ancillas are the same in input and output. In 3 pairs (mod_mult_55, rd53_131, sf_274) the output differs from the input by a diagonal phase operator only (plus or minus pi/2 on half the basis states); 3 (vqe_uccsd_n4, vqe_nativegates_ibm_tket_8, vqe_4) are shown not to be of that kind; tof_10 looks like the diagonal kind on 5 basis inputs; csum_mux_9 (30 qubits) was not tested beyond QCEC. The 9 TFIM disagreements agree at a tolerance of 2.5e-7 (largest element difference).

## Lessons

L-031 and L-032 in `docs/knowledge/lessons.md`.

## Limits

Holds for QCEC 3.11.0 and the configuration in PREREG.md; numerical, not exact; equivalence up to global phase; 201 selected pairs. 11 pairs with 21 or more qubits have no independent second method. A not-equivalent pair is not a finding about Quasar until the authors have seen it: it may come from how the artifact was assembled. Nothing was posted, the authors were not contacted.
