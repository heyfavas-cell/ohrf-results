# P0f section 8: the positive controls (excerpt)

Result 6's plan (`P0g-small-qaoa-confirm.md`, section 4) runs "plan P0f section 8, controls 1, 5, 6, 10, 11, 12, 13 and 14" before any arm. This file is that section, byte for byte from the tag. The rest of the P0f plan is not published here: P0f is the QSymb re-test, which did not reach its result, and its record is not public.

- Tag `qsymb-retest-prereg`, tag object `f91d066340911d054483c172cd530e1696035b01`, commit `96ed20c4db216857731ec09277d5b96c7714c0a8`, in the lab's private repository.
- The full plan file at the tag, `docs/plans/P0f-qsymb-retest.md`, has SHA-256 `511460a9f9a196811020434d52de83a6499cdea8e8c3eeadf9d1445ec42d05f5`. That hash is in the plan's OpenTimestamps-stamped pre-registration text, first attested in Bitcoin block 977634 (2026-11-26). The proof is in the private repository.
- Keys like [S80] point to the plan's source list, which is not published here.
- How `code/qsymb_retest/controls_check.py` maps these rows to its fixtures is in its `FIXTURE_CONTROLS` and `FIXTURE_GROUPS`. Result 6's run is in `data/p0g/controls.json`.

---

## 8. Positive controls (check 4)

Run before the main runs. Each must come out as stated, or the run stops and the checker problem is reported.

| # | pair | expected verdict | why |
|---|---|---|---|
| 1 | `swap; crz; swap` against `crz` with operands not swapped | not equivalent | QCEC certified this pair as equal until Sept 2026 [S80, S83] |
| 2 to 4 | three huge-angle cases from the public bugs corpus, with input and the known-wrong output | not equivalent | float absorption [S93] |
| 5 | `rz(theta)` against `rz(theta + 1e-5)`, one qubit | not equivalent in exact mode | the deviation QSymb's own check would accept [S135]; observed on 3.12.0 at theta 0.7 and 1.2345 |
| 6 | the same pair in approximate mode at 1e-8 | not equivalent | the approximate threshold is applied; observed on 3.12.0 |
| 7 to 9 | three outputs from the smoke run, each with one CX deleted | not equivalent | a mutation of real tool output |
| 10 | one output against itself with a global phase added | `equivalent_up_to_global_phase`, counted as a pass | the grader must accept global phase [S141] |
| 11 | `rz(theta)` against `rz(theta + 1e-9)` | `equivalent` or `equivalent_up_to_global_phase` in exact mode (expected, not a pass of the tool) | records that "exact" means within 1e-8; the dense distance must show 5e-10 |
| 12 | `rz(1e-7) q; cx` against `cx` alone | `not_equivalent` in exact mode; `equivalent` in approximate mode at 1e-8 | observed on 3.12.0; the approximate pass is consistent with the resolution scan (section 7), where approximate mode passed distances up to 5e-7; the cause is not tested |
| 13 | `rx(theta)` against `rx(theta + 1e-5)`, and `ry` likewise | `not_equivalent` in exact mode and in approximate mode at 1e-8 | positive control like row 5; observed on 3.12.0 (step 0, section 10.3). The earlier prediction of a blind spot came from the 3.11 code and is withdrawn |
| 14 | **arm B failing control:** `rz(2e-6)` on one qubit against none (dense distance 1e-6, twice the measured floor) | `not_equivalent` in approximate mode at 1e-8 | OD-CC 1, item 2; observed at 1, 4 and 12 qubits (F1) and one qubit (F2) on 3.12.0 |
| 15 | `rz(5e-7)` on one qubit against none (dense distance 2.5e-7) | recorded, no expected class | marks the floor: it passed at 1 qubit and failed at 4 and 12 qubits at 1e-8 |
