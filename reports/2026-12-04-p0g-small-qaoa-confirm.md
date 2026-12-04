# Pass-order search against GUOQ on small QAOA circuits (P0g): the counted run, 2026-12-04

Status: final; reviewed and re-checked on 2026-12-04. The plan is `preregistrations/P0g-small-qaoa-confirm.md` (in the lab's repository at `docs/plans/`), tagged `p0g-prereg` (df0c9a6) and stamped with OpenTimestamps on 2026-12-03 at 20:08; the stamp is attested in Bitcoin block 978647 (mined 20:49:32 +04), the first block that attests the stamp, as the stamped text says; its hash gives the seed 0x2a1a9949 = 706386249. The harness is `code/qopt_qaoa/p0g.py`.

## Outcome: pass

> On 24 fresh QAOA MaxCut circuits of 5 to 7 qubits, the P0e pass-order search (C) kept 0.944 times full GUOQ's CNOT count (G) at a 300 s cap, 95% bootstrap interval 0.911 to 0.978. Every output of every arm was checked with QCEC 3.12.0 and passed. A phase-polynomial optimizer (PhasePoly, P) was worse than both: P over C 1.087 (1.036 to 1.142), P over G 1.026 (1.003 to 1.054).

The rule (plan section 5): pass if the upper bound of the C over G interval is below 1.00. It is 0.978. The kill line (P beats both) is not met. Each interval is P0e's bootstrap (10,000 resamples, seed 20261028), with the circuits' pairs taken in circuit-name order, so every interval here reproduces exactly.

**What this does not show.** It holds for QAOA MaxCut at 5 to 7 qubits and one GUOQ run per circuit. The pass is carried by size 5. Per size (8 circuits each, decides nothing), only size 5's interval lies below 1.00; at size 6, where P0e found the pattern, the fresh circuits give 0.962 (0.918 to 1.004), weaker than P0e's 0.929 (0.897 to 0.964), and at size 7 0.991 (0.955 to 1.034). P0g did not test larger sizes; P0e found about even at size 8 and 0 of 80 won from size 14 up. The cap was equal and the compute was not: G used about five times C's core-seconds (threat 6).

## Secondary (decides nothing)

| Size | C over G | 95% interval | n | Mean core-seconds C / G / P |
|---|---|---|---|---|
| 5 | 0.884 | 0.831 to 0.939 | 8 | 47 / 298 / 17 |
| 6 | 0.962 | 0.918 to 1.004 | 8 | 58 / 299 / 40 |
| 7 | 0.991 | 0.955 to 1.034 | 8 | 78 / 299 / 121 |

C against G: fewer CNOTs on 14 circuits, the same on 7, more on 3. CNOTs out in all: C 949, G 1,017, P 1,042, from 1,236 in.

## Per circuit (CNOTs; wall seconds for C and P, G always ran the full 300 s)

| Circuit | Input | C (s) | G | P (s) | C against G |
|---|---|---|---|---|---|
| p0g-5-erdos_renyi-p1-r0 | 14 | 12 (22) | 12 | 12 (6) | same |
| p0g-5-erdos_renyi-p1-r1 | 16 | 12 (21) | 12 | 12 (7) | same |
| p0g-5-erdos_renyi-p2-r0 | 36 | 25 (40) | 28 | 30 (14) | fewer |
| p0g-5-erdos_renyi-p2-r1 | 28 | 20 (34) | 22 | 22 (7) | fewer |
| p0g-5-erdos_renyi-p3-r0 | 54 | 35 (57) | 43 | 45 (21) | fewer |
| p0g-5-erdos_renyi-p3-r1 | 60 | 38 (59) | 42 | 51 (33) | fewer |
| p0g-5-erdos_renyi-p4-r0 | 72 | 45 (74) | 56 | 60 (27) | fewer |
| p0g-5-erdos_renyi-p4-r1 | 72 | 45 (73) | 58 | 60 (27) | fewer |
| p0g-6-erdos_renyi-p1-r1 | 12 | 12 (20) | 12 | 12 (5) | same |
| p0g-6-erdos_renyi-p2-r0 | 52 | 35 (55) | 36 | 44 (82) | fewer |
| p0g-6-erdos_renyi-p3-r1 | 60 | 43 (68) | 50 | 48 (56) | fewer |
| p0g-6-erdos_renyi-p4-r0 | 72 | 54 (86) | 60 | 60 (50) | fewer |
| p0g-6-regular3-p1-r0 | 18 | 17 (28) | 16 | 16 (13) | more |
| p0g-6-regular3-p2-r1 | 36 | 32 (50) | 32 | 32 (26) | same |
| p0g-6-regular3-p3-r0 | 54 | 44 (69) | 48 | 48 (38) | fewer |
| p0g-6-regular3-p4-r1 | 72 | 65 (88) | 65 | 64 (50) | same |
| p0g-7-erdos_renyi-p1-r1 | 26 | 22 (39) | 22 | 23 (55) | same |
| p0g-7-erdos_renyi-p2-r0 | 48 | 37 (61) | 39 | 44 (77) | fewer |
| p0g-7-erdos_renyi-p3-r1 | 66 | 59 (87) | 57 | 57 (81) | more |
| p0g-7-erdos_renyi-p4-r0 | 88 | 67 (101) | 73 | 72 (112) | fewer |
| p0g-7-regular4-p1-r0 | 28 | 27 (40) | 24 | 23 (65) | more |
| p0g-7-regular4-p2-r1 | 56 | 46 (70) | 46 | 46 (129) | same |
| p0g-7-regular4-p3-r0 | 84 | 68 (102) | 71 | 69 (190) | fewer |
| p0g-7-regular4-p4-r1 | 112 | 89 (124) | 93 | 92 (258) | fewer |

Classes: C and P proven equivalent (exact mode), G equivalent within bound (approximate mode) on all 24; the grader's dense distance (difference form) is at most 4.7e-11 for C, 9.6e-16 for P and 2.6e-15 for G, so G's outputs are exact to float precision at these sizes (threat 3 did not bite).

## Checking

- All 72 outputs pass: C and P proven equivalent in exact mode, G equivalent within QCEC's resolution of the 1e-8 bound (plan section 4). No output scored its input.
- All 16 positive-control fixtures (the plan's 8 controls) passed before any arm ran (`controls.json`).
- Independent re-check, outside the harness: every count recounted from the output files; all 72 outputs re-proven by dense unitary comparison in the square-root form, whose float floor is about 1e-7 (worst 7.7e-8, that floor; none above 1e-6); the ratios and intervals recomputed with a separate implementation of the registered bootstrap, identical.
- No C output ends in a PyZX pass (threat 11); C's first proposal passed every time. P never hit its 300 s kill.

## Compute

2.80 core-hours (cap 8; plan line up to 6.0). Mean core-seconds per circuit: C 61, G 299, P 59. Every arm used one core (0.85 to 1.00), peak memory at most 0.51 GB. Wall time 2 h 50 min, one job at a time, other desktop apps closed.

## Threats that bear on the reading

1. One family, three sizes (threat 1). Nothing beyond QAOA MaxCut at 5 to 7 qubits.
2. One G run per circuit, and G is not repeatable at 300 s (threat 10; the pilot saw 1 and 2 CNOTs between days). The interval treats each G count as fixed. In a post-hoc sensitivity (decides nothing), random G variation of up to 1 CNOT per circuit leaves the upper bound below 1.00 in 199 of 200 simulated repeats, and up to 2 CNOTs in 160 of 200; a G that was 0.75 CNOT better on every circuit would make the result null. A non-scoring repeat of G on the 24 circuits measured it directly: the pass held (next section).
3. C was tuned on P0e's development circuits, which include size 6 (threat 5), and at size 6 a fresh 3-regular graph is a relabelling of one P0e used. Size 5 and 7 were never seen in tuning, and size 5 shows the largest gain.
4. Equal cap, not equal compute (threats 4 and 6): C stopped on its own rule after 47 to 78 core-seconds per circuit on average by size, P after 17 to 121, while G used the full 300. G was not run at C's compute, so no claim is made about it.
5. Prior art, re-run on the tag day (threat 8, 2026-12-03 21:08): no indexed work tests pass-order search against GUOQ on small QAOA; the nearest new work (arXiv 2611.35822) is verifier-guided RL against PyZX. Semantic Scholar refused the query (429) and OpenAlex lags.
6. PhasePoly as the specialist arm: the prior-art note's hypothesis (2026-11-27) that phase-polynomial resynthesis beats both is not supported with PhasePoly (both P intervals above 1); an exact method (HOPPS-style) was not tested.

## GUOQ repeat (post-hoc, non-scoring; decides nothing)

To measure threat 10 rather than simulate it, G ran once more on the same 24 circuits on 2026-12-04, 06:47 to 08:48, with the same image, settings, cap and grader (2.0 core-hours). All 24 outputs passed (equivalent within bound; grader dense distance at most 2.6e-15). The registered outcome above stands whatever this shows.

- G moved by a median of 1 CNOT per circuit (mean +0.17): the same on 9 circuits, better on 4, worse on 11, by 3 or more on 2 (p0g-5-erdos_renyi-p4-r0 by 4, p0g-5-erdos_renyi-p4-r1 by 6, both better). G repeat over G: 1.010 (0.993 to 1.026).
- C over the repeat's G: 0.936 (0.905 to 0.968); C fewer on 17, same on 3, more on 4.
- C over the mean of the two G runs (secondary, not the registered rule): 0.940 (0.909 to 0.972).
- C over the better of the two G runs on each circuit, the reading least kind to C: 0.953 (0.925 to 0.982).
- Per size against the repeat: 5: 0.877 (0.838 to 0.921); 6: 0.956 (0.907 to 1.004); 7: 0.977 (0.938 to 1.026). Size 5 still carries the pass. Against the better of the two G runs, size 5 is 0.904 (0.866 to 0.949), so its lead does not rest on one G run; sizes 6 and 7 still cross 1.00 on that reading.

## Deviations from the plan

None in the counted run; the plan's two reporting promises (core-seconds beside every ratio, the class beside every count) are met above. Before the tag, the pre-tag check changed three things, all in the tagged plan: size 6 uses regular3 and erdos_renyi only (the 4-regular graph on 6 nodes has 15 labellings and P0e used 14); the primary ratio is over the circuits that finish; a run stopped at the cap reports "not reached". A harness bug found in the dry run (a killed P run could copy a file from P's working folder) was fixed before the tag.

## Records

In `data/p0g/`: `selection.json` (sha256 9dcf1c83aebac2b1), the 24 input circuits and the rebased inputs G read (`circuits/`), `records.jsonl` (d13d53f5c0ef2cfe), `report.json` (73145ccf345a8112), `controls.json`, every arm's graded output (`outputs/C`, `outputs/G`, `outputs/P`), and the G repeat (`g-repeat/records.jsonl`, 9e3bdb099fbee136, and its outputs). Stamp file and proof: `reports/p0g-anchors/` (`p0g-prereg.txt` 6a216f9ca4d9ba22, `p0g-prereg.txt.ots` c7022b9ff1be52a4). `check_results.py` recomputes every figure above from these files.
