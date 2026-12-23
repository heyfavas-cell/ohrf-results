# Open Horizon Research Foundry: results

Pre-registered, verified tests of quantum compilers. Each rule is fixed before the run, every compiler output is checked with an equivalence checker, and every outcome is published, including the ones where nothing wins.

| # | Study | Outcome | Record |
|---|---|---|---|
| 1 | Reordering existing passes against GUOQ on 145 fresh QAOA circuits | **Null**: the search did not beat GUOQ | [record](reports/2026-10-30-qaoa-explore.md) |
| 2 | Audit of Qiskit, pytket and PyZX for wrong outputs | **Fallback**: 172 differences found, none a new wrong output. An addendum: a positive control (QCEC flagged 46 of 46 known-bad PyZX outputs) | [record](reports/2026-10-28-audit-spike.md), [addendum](reports/2026-11-04-pyzx-positive-control.md) |
| 3 | Automated bug-triage test on the audit's findings | **Fail** under its own rule: the reports were not graded as registered | [record](reports/2026-11-02-model-triage.md) |
| 4 | Check of the Quasar authors' published output circuits with QCEC | **8 of 201 pairs reported not equivalent**; 193 proven equivalent; the authors traced 7 to an angle-printing bug and 1 to a mislabelled input | [record](reports/2026-11-04-quasar-output-audit.md) |
| 5 | Survey of 40 optimizer papers (2024 to 2026): do they state a check of their final outputs? | **27 of 40 state no check of any final output; 4 of 40 state an exact check of every output.** Counted from paper text only; it does not say any output is wrong | [table](data/survey/papers.csv) |
| 6 | Pass-order search against GUOQ on 24 fresh QAOA circuits of 5 to 7 qubits (P0g) | **Pass**: the search kept 0.944 times GUOQ's CNOT count at a 300 s cap (95% interval 0.911 to 0.978), every output checked; a phase-polynomial optimizer was worse than both. The gain is carried by size 5 | [record](reports/2026-12-04-p0g-small-qaoa-confirm.md) |

Check every result yourself with `python check_results.py` (Python 3 only). Cite: https://doi.org/10.5281/zenodo.23906909

## Terms

- **QCEC** is the equivalence checker of the Munich Quantum Toolkit, Python package `mqt.qcec` [2]. Given two circuits, it answers whether they compute the same operation.
- **Equivalent up to global phase.** The two circuits' unitaries differ only by a constant factor e^(iφ). No measurement can tell them apart, so this counts as equivalent everywhere here.
- **Dense unitary.** The full 2^n × 2^n matrix of an n-qubit circuit, computed directly and compared with the other circuit's matrix after aligning the global phase. We compute it for circuits that act on up to 11 qubits, as a second method beside QCEC.

## Result 1: reordering existing passes did not beat GUOQ on QAOA circuits

**Null.** A budgeted search over the existing passes of Qiskit 2.5.2, pytket 2.18.4 and PyZX 0.10.7 did not beat GUOQ [1] on 145 fresh QAOA MaxCut circuits of 6 to 22 qubits. The rule was fixed in advance and applied once.

| Test | CNOT ratio, candidate over GUOQ | 95% interval | Passes? |
|---|---|---|---|
| Quality: candidate at 300 s against GUOQ at 300 s | 1.0324 | 1.0213 to 1.0428 | No |
| Time: candidate at 15 s against GUOQ at 300 s | 1.0502 | 1.0403 to 1.0596 | No |

A ratio above 1 means the candidate kept more CNOT gates. The whole interval sits on the losing side. Each ratio is a geometric mean over the 145 circuits, and an output that did not verify scores its input's CNOT count: 8 of the candidate's 145 outputs at 300 s, 1 at 15 s, and 1 of GUOQ's at each budget. On the 136 circuits where every arm verified, the outcome is also null: 1.0298 (1.0187 to 1.0405) and 1.0489 (1.0388 to 1.0587). Verified means QCEC 3.10.2 proved the output equivalent and QCEC 3.11.0 did not answer not equivalent. GUOQ was `wisq` 0.2.7 at commit `97c12a5`, run 2026-10-29 to 2026-10-30. This result covers this pool of passes, this circuit family, these sizes and this GUOQ version only.

## Result 2: the audit found no new wrong output

**Fallback.** 1,472 fresh cases of 6 to 22 qubits went through Qiskit, pytket and PyZX in 4 configurations: 5,888 outputs in 30.01 of 30 compute hours. Triage witnessed 172 differences, all from Qiskit, and QCEC proved 171 of their reduced reproducers different. 170 duplicate the known issues Qiskit/qiskit#16864 and #17315, and the other 2 are within tolerance, so by the pre-registered rule none counts as a new wrong output and nothing was filed. QCEC decided 3,839 of the 5,888 outputs. It left 2,015 undecided (887 of PyZX's 1,472), and those were checked on one seeded random product state only, so the null does not rule out a wrong output among them. QCEC ran at its default numerical tolerance; on one case, `random:random:119:qiskit`, it answered equivalent up to global phase at a witness gap of 1.4e-9. Qiskit's maintainers treat the #16864 removals as within tolerance by design.

*Found after the release, and not part of the plan:* the counts above took "equivalent" from QCEC 3.10.2 and 3.11.0, which pass differences off the diagonal of up to about 1e-4 (QCEC issue 1134 [17]). We measured the 3,309 decided outputs of up to 18 qubits again, without QCEC: the 1,835 of 6 to 10 qubits by dense unitaries, and the 1,474 of 11 to 18 qubits by an estimate from two random states each, calibrated against dense on 218 pairs. QCEC 3.12.0 itself was not run on them. 84 differ from their input by more than QCEC 3.12.0 allows (1e-8), by at most 7e-5. Allowing for the estimate's calibrated error, it's 81 to 84, because 3 state estimates sit just above the line. 76 are Qiskit outputs that drop a controlled phase rotation (cu1) of the input with an angle of 1e-5 to 1e-4, read from the input and output files. That's the shape of Qiskit issue 16864. One more Qiskit output differs by 7e-7 and drops no such gate. 5 are tket and 2 PyZX outputs, at most 5e-6. Under the audit's own rule, none up to 10 qubits is outside tolerance. The 530 outputs of 19 to 22 qubits were not measured. The counts above are unchanged. The rows and scripts are in `data/audit/qcec312-exposure/`.

An addendum followed on 2026-11-04. It was not pre-registered, and it changes neither the audit's result nor its registration.

**Addendum: a positive control.** A null raises one question: would the checks have caught a wrong output that is really there? We ran the audit's own checking pipeline once on one known bug. PyZX 0.10.7 puts an `XPhase` gate on the wrong qubit in `basic_optimization`, and 0.10.8 fixes it. This path was outside the audit's registered scope. On 100 cases of up to 10 qubits, 46 outputs were wrong. QCEC flagged all 46. The audit's rule counted 32 of the 46 (70%). For the other 14 the second opinion could not confirm, so the rule filed them as oracle disagreements. On 0.10.8 none of the 100 outputs is flagged. This is one bug in one tool at 10 qubits or fewer.

## Result 3: the automated bug-triage test failed on its own rule

**Fail.** Two model families each judged 29 audit cases, including 5 planted faults, as a known issue or a new one, and drafted a bug report for each. The rule required the founder to grade every report blind; the founder graded none, so the test is a Fail whatever the numbers. Reported beside the outcome: one family named the right issue on 29 of 29 cases with all 5 planted faults, the other on 24 of 29, because 5 of its calls ended with no reply. The score rests on a rule fixed before the tag that counts #16974 as #16864: 28 of Claude's 29 answers and 23 of Gemini's 24 name #16974. The 29 cases hold 16 distinct input and output pairs, and a trivial rule (#16864 if any angle is below 1e-3) scores 23 of 29 with no canary right. Gemini was right on all 24 cases it answered, and the Fail does not say the models cannot do this work. The record lists every departure from the plan.


## Result 4: 8 of 201 published Quasar pairs were reported not equivalent

**8 pairs reported not equivalent.** We ran QCEC 3.11.0 [2] on 201 (input, output) pairs from the artifact of "Equality Saturation for Quantum Circuit Optimization" (Yang, Raun, Tao, Gu; PACMPL 2026, doi 10.1145/3808254) [3]. They are the files behind the best-CNOT, best-gate-count and best-fidelity numbers of each of the 176 cases. 193 pairs were proven equivalent up to global phase. 8 were reported not equivalent. None was left unresolved. We checked the published files only. We did not re-run Quasar, and we did not test its gate-count claims.

Table 1. The 8 pairs reported not equivalent. *Qubits*: the qubits the circuit acts on, and the size of the register it declares. *Second method*: the result of our own check, independent of QCEC except where the row says so (see Terms).

| Case | Qubits (used / declared) | Second method |
|---|---|---|
| mod_mult_55 | 9 / 9 | differs (dense unitary) |
| vqe_uccsd_n4 | 4 / 4 | differs (dense unitary) |
| vqe_nativegates_ibm_tket_8 | 8 / 8 | differs (dense unitary) |
| vqe_4 | 4 / 4 | differs (dense unitary) |
| tof_10 | 19 / 19 | differs (3 random states) |
| csum_mux_9 | 30 / 30 | QCEC's construction checker says not equivalent; not independent of QCEC |
| rd53_131 | 7 / 16 | differs (dense unitary) |
| sf_274 | 6 / 16 | differs (dense unitary) |

A second method of our own agrees on 7 of the 8. The plan fixed the rule before any check ran. A positive control came first: 69 cases, and every one the rule required to be flagged was flagged. A single added rotation of 1e-6 is flagged. One of 1e-9 is not.

**What a later check found.** After the results were known, we looked at the 8 for qubit reordering, layout and file-assembly causes (Addendum 2 of the plan, post hoc). No qubit reordering or file difference explains any of them. Registers, touched qubits, and the absence of measurements, resets and ancillas are the same in each input and output. 3 pairs (mod_mult_55, rd53_131, sf_274) differ from the input by a diagonal phase operator only. Such a difference leaves the result unchanged when the circuit runs on a computational-basis input and is measured in that basis. It does change the operator. 3 pairs (vqe_uccsd_n4, vqe_nativegates_ibm_tket_8, vqe_4) are not of that kind. tof_10 looks like the diagonal kind on 5 inputs. csum_mux_9 was not tested beyond QCEC. We also tested the rewrite rules in the artifact's three rule files, each rule alone, on random angles. Every parsed rule is exact or equal up to global phase, and none is a relative-phase rule: 33 exact and 5 global-phase in `rules.txt`, 2,408 and 520 in `rules_pairwise.txt`, 9,011 and 0 in `rules_full.txt`. So the rules alone do not explain the 3 diagonal-phase pairs. The rules were tested in isolation, not as applied inside the optimizer, and rules in which two names stand for the same qubit were not tested. 112 `rz 0` rules (identity) were not parsed. This check makes no claim about the cause. The authors have since given one, below.

**Also reported.** 9 TFIM pairs, counted among the 193: QCEC 3.11.0 says equivalent, and our second method, at a tolerance of 1e-9, shows differences of 2.4e-8 to 2.5e-7. The two agree at 2.5e-7. We report this as a disagreement. *Found after the release, and not part of the plan:*
- QCEC 3.11.0 accepted differences off the diagonal of up to about 1e-4 while it held phases to 1e-8. That is QCEC issue 1134 [17], opened 2026-11-06 and fixed in 3.12.0 on 2026-11-08.
- Re-run on 3.12.0 with the audit's first stage, QCEC says not equivalent for all 9. It says equivalent for 2 TFIM pairs where the two methods had agreed.
- The 10 proven pairs that rest on QCEC alone (all their angles are multiples of π/4) were re-run the same way, and all 10 are equivalent.
- The scripts and outputs of this re-run are in `data/quasar/qcec312-rerun/`.

The counts above follow the plan and are unchanged. 5 output files declare register `node` but use `q`, so they are not valid OpenQASM as published. They were unresolved in the first pass. They are proven equivalent after renaming the declaration, a repair the plan's Addendum 1 fixed before the rerun.

**What the authors said.** They replied on 2026-11-19 and 2026-11-20, and asked us to publish these lines, attributed to the Quasar authors:

> Seven of the eight pairs were caused by a bug in how Seq-EG prints angles: −(a + b) was written as −a + b. After the fix, all seven pass QCEC. The best CX count stays the same for five circuits and drops for two, and total gate counts change slightly. The eighth, tof_10, was a packaging mistake: the tof_10 input in the artifact is actually barenco_tof_10.

We have not yet checked the fixed files. The authors will publish a new version of the artifact, and we will re-check the 8 pairs on it and report the result in a later release.

**A rule in the optimizer's code.** Reading the code, we found that the rule `cx_theta_cancellation` in `dag-eg/src/rewrite.rs` (VeriGu/Quasar, commit 89dfae5) is encoded as `cx qc qt`, while its comment says `cx qt qc`. Only the commented version passes our matrix check. The authors confirmed that the encoded rule is mistyped and that the commented version is what they intended, and they will fix it in the next version of the artifact. We do not claim that this rule produced any of the published outputs.

**Status on 2026-12-08:**
- Reported to the authors: the 8 pairs on 2026-11-05 and the rule on 2026-11-06.
- Confirmed by them: all 9. They gave the causes of the 8 pairs (7 printing, 1 packaging) on 2026-11-19 and confirmed the rule on 2026-11-20.
- Fixed and checked by us: 0 of 9, because the new version of the artifact is not public yet.

**The authors were contacted on 2026-11-05.** Our policy keeps a result about someone else's published work private until its authors have had the chance to look (see Results about other people's work). This release was made after that wait.

**Where the circuits are.** The Quasar circuits are not copied here. They are in Zenodo record 19055645 [4] (CC-BY-4.0, by the Quasar authors), file `quasar-artifact.tar.gz`, 14,862,697 bytes, SHA-256 `8b32080ff90a55ce0de4f43e9a674ecd60e456520d34b9b8fe4224d82072425d`, md5 `a5c61fe30982b379cd33946b740c8be7`. The 201 pairs are byte-identical in Zenodo record 19571754 [5], the version the paper cites, and the selection of pairs is unchanged. We did not re-run QCEC on it. `data/quasar/` holds case and file names, gate counts and results only.

## Result 5: 27 of 40 optimizer papers state no check of their final outputs

**27 of 40 papers (67.5%) state no check of any final output circuit. 4 of 40 (10%) state an exact check of every output.**

We read 40 papers from 2024 to 2026 that propose a quantum-circuit optimizer or synthesizer and report a gain. For each one we labelled what the paper says about checking that its optimized circuits still compute what the inputs did.
- **Paper text only.** The counts come from the papers' text. Whether a paper's public code checks its outputs is a separate column in the table, with the commit and the date we read it.
- **It does not say any output is wrong.** A paper that states no check may still produce correct circuits; it reports no evidence that it does.

Table 2. What 40 optimizer papers state about checking their final outputs (corpus frozen on 2026-11-25; labels as of 2026-11-27).
- *All:* every final output is checked against its input by a named method. A comparison of full unitaries or tensors counts as exact; the four exact checks here use an elementwise tolerance of 1e-7 or tighter. A fidelity or distance budget counts as approximate. A library's default can be much looser: Qiskit 2.6.1's `Operator.equiv` at its defaults passes a 1e-5 radian error on one rotation.
- *Sample:* some final outputs are checked.
- *Per-step only:* each local rewrite is checked during the search, but no final output is.
- *By construction:* correctness is argued from sound rules, constraints or proofs about the algorithm, and no output check is reported.
- *Not stated:* the paper does not address output correctness.

Each label rests on a section or position in the paper, given in `data/survey/papers.csv`.

| Category | Papers | Share |
|---|---|---|
| All, exact | 4 | 10% |
| All, approximate (a distance or fidelity threshold) | 2 | 5% |
| Sample | 7 | 17.5% |
| Per-step only | 4 | 10% |
| By construction | 13 | 32.5% |
| Not stated | 10 | 25% |
| **No check of any final output** (per-step only, by construction, not stated) | **27** | **67.5%** |

**The four exact checks:**
- BOPS [7]: every output, with undecided candidates rejected;
- QCPT [8]: a dense unitary up to 12 qubits (elementwise 1e-7), QCEC above (trace threshold 1e-12);
- VarTODD [9]: an external evaluator compares each candidate's signature tensor;
- AlchemQ [15]: every output ships a certificate, by ZX-calculus reduction or, for 16 of its 400 results (circuits of up to 6 qubits), a numeric tensor comparison (elementwise tolerance 1e-9 in the archived run it reports; a normalized residual of at most 2e-6 in its later protocol). Its verifier shares one PyZX implementation with its certifier, which the paper names as a limitation.

All four work on small or narrow circuit classes.

**Leading optimizers.** None of the papers on the six best-known general-purpose optimizers here states a check of every output: GUOQ [1], QSymb [12], Quasar [3], tzap [13], QALM [11] and POPQC [14]. tzap's paper checks a sample.

Their public code is a separate matter:
- QALM's artifact checks every output (branch `artifact`, read 2026-11-25). It publishes the verdicts, not the output circuits, so the checks cannot be repeated from outside.
- tzap's tests check its 23 smallest benchmarks.

**A separate group, counted apart.** 9 more papers from 2026 fall outside this optimizer scope: AI-driven circuit search, verified compilers, placement, pulse timing and error-correction circuits. 7 of the 9 check or prove every output. Three of them are verified compilers, whose machine-checked proofs cover the compiler's own code. We report the group beside Table 2, not inside it, because a search driven by an agent needs a checker in its loop and a verified compiler proves its outputs by theorem. Mixing the two kinds of paper would blur both shares.

**Read after the freeze, not counted.** GraftQ (Li, Chen and Zhang, arXiv 2611.35822 v1, 26 November 2026) is an optimizer in this table's scope, but it is dated after the corpus froze, so it stays out of every count above. Adding a paper because we happened to read it would pick the corpus by hand. By the table's rule it would be *all, approximate*. It checks every selected output exactly against a PyZX reference circuit (section 6.1 and appendix D.4: 80,674 outputs, none rejected). It checks that reference against the input only by fidelity on one random state, at tolerance 1e-6 (section 4.2). Its figure of up to 94.1% is a solve rate, the share of inputs with at least one valid candidate, and not a share of wrong outputs. Read 2026-12-06. Its public code (github.com/Xiao-diLi/GraftQ at `56f884b4ae`) holds the model and the checker, but not the test circuits or the outputs.

**How the papers were found and read:**
- **Search:**
  - keyword searches of arXiv for 2024 to 2026 circuit-optimization papers (2026-11-05): 25 arXiv API queries, seeded with a list of named candidate methods; a planned OpenAlex query failed because the service had paused anonymous search, so it added nothing. Ten of the arXiv queries returned no entries at the time, so a rerun will not give the same lists. The commands and their output are in `data/survey/search-2026-11-05/`;
  - the papers citing GUOQ [1] (2026-11-06);
  - a scan of new 2026 papers (2026-11-25).

  It is a search, not a census.
- **Inclusion rule:** a paper dated 2024 to 2026 that proposes a method that transforms quantum circuits (rewriting, resynthesis, synthesis or search) and reports an empirical gain in gate count, depth or a similar cost. Excluded:
  - one theory paper with no empirical gain;
  - one extended abstract with no evaluation;
  - two pass autotuners, which choose settings of existing compilers rather than transform circuits.
- **Corpus:** 34 papers on 2026-11-05, 37 on 2026-11-06 and 40 on 2026-11-25. No paper has been added since, and this release fixes the corpus at 40.
- **Labelling:**
  - For 9 papers, the evaluation and correctness passages were read in full.
  - For 30, the full text was searched for check terms (equivalence check, verify, QCEC, feynver, "we checked", unitary match), and every hit was read in context. In the table, @N% marks a position N% of the way through the full text.
  - One paper, labelled "sample", was labelled from its results section alone.
  - The categories were set during the first labelling pass on 2026-11-05. They were not pre-registered.
  - Four later changes are recorded in the table:
    - one paper moved from not stated to by construction on the 2026-11-05 re-check;
    - one moved from all to sample on 2026-11-25, after the second reading;
    - on 2026-11-27, full-text reads moved one paper from not stated to all, and one from not stated to by construction. Its first label had rested on the abstract alone for the first, and on part of the evaluation for the second.
  - The labels were made by Claude model instances run by the founder (see "Who did the work").
- **Second reading:** to test the labels, a separate instance of the same model family labelled 6 papers from their text alone. It did not see our labels, and its labels were sealed with a hash before we compared.
  - **Which 6:** the three most-quoted papers (two that the exact count then rested on, BOPS and AlphaTensor-Quantum [10], and tzap, behind the leading-optimizer line), plus the three most recent additions. They were chosen on 2026-11-25.
  - **Result:** 5 of 6 agreed on first reading. On AlphaTensor-Quantum it read "sample" where we had "all, qualified". We adopted "sample": every decomposition is checked exactly at the tensor level, but the circuit-level checks ran only where practical, and not every decomposition was turned back into a circuit.
  - **Limits:** the 6 are not a random sample, and a reader of the same model family is not independent.
- **Random second reading (2026-12-07, after this table's labels):** 10 of the 40, drawn by a seed declared before the draw. Four readers labelled them from the PDFs alone, each in a fresh context that had not seen our labels. Each answer was sealed with a hash before we compared. Files, prompts and the comparison are in `data/survey/second-reading/`.
  - **Readers:**
    - three Claude Sonnet 5.5 instances, which share one model and one method, so they are close to one reading;
    - one Gemini instance (`gemini-4-hydrogen-high`), started by a chat that had read the v3.0 table, though the reader itself saw only the brief and the PDFs.

    They read the passages around check terms, not whole papers.
  - **Result:** the three Claude readers agreed with all 10 labels. The Gemini reader agreed with 9 (95% Wilson score interval 60% to 98%). On AlphaTensor-Quantum [10] it read "by construction" where we have "sample". That paper has now drawn three labels: "all, qualified" at first, then "sample", then "by construction". It is the least firm label in the table. Read as "by construction", the headline would be 28 of 40.
  - **Limits:**
    - The 10 papers carry only three of the six labels: by construction, sample and all, exact. Per-step only, approximate and not stated were not tested.
    - Every reader, like every labeller, was an AI model. No person has re-read these papers.

**What this result does not say:**
- It does not say any paper's outputs are wrong.
- It does not describe what code does. A paper that states no output check may ship code that checks every output; QALM's does.
- It does not judge rules or proofs. "By construction" means the paper argues correctness; it does not mean the argument fails.
- It is not a census. At least three 2024 to 2026 optimizer papers we know of are missing because the search did not find them: Quarl, BQSKit's resynthesis work and Qiskit's AI transpiler. Adding all three would put the no-check share between 27 of 43 (63%) and 30 of 43 (70%). After the freeze we labelled them by the same rules, from their text, with one reader:
  - Quarl (arXiv 2307.10120 v1 read; the PACMPL 2024 version not read): by construction.
  - The AI transpiler, Kremer et al. (arXiv 2405.13196): by construction.
  - BQSKit's resynthesis work is several papers, and we labelled one of them, Kalloor et al. (arXiv 2510.18000): sample.

  With them, 29 of 43 (67%) state no check. That's inside the range, and Table 2 is unchanged. Quarl is dated 2023 on arXiv. Without it the figure is 28 of 42. The other BQSKit papers are unread.

  Three is far from the whole gap. After the freeze, a separate list (2024 to 2026 papers citing Quartz or VOQC) held 16 of our 40 and 20 more papers that meet the inclusion rule. Those 20 were screened by abstract, by one reader. By a two-list estimate, the 40 are about half of the qualifying papers or fewer (an estimated 88 qualifying papers; 79 to 120 under other readings). We labelled 8 of the 20 by the same rules, read in a seeded order. We skipped 4 papers in that order because we could not read them, so the 8 lean toward papers on arXiv. Of the 8, 4 state no check of any final output (3 to 5 on two borderline calls), and none states an exact check of every output. So 27 of 40 describes this corpus. It is not a measured rate for the field. The rows, the citation list and the screening are in `data/survey/post-freeze/`. `data/survey/post-freeze/draw.py` and `check_results.py` regenerate the seeded order from seed 20261207 ("What you cannot check here" says how frame index 30 entered the draw).
- One exact check compares tensors, not circuits. VarTODD [9] checks each candidate's signature tensor; we count it as exact. Read strictly as a check of the circuits themselves, the exact count would be 3 of 40.

## Result 6: on small QAOA circuits, the pass-order search kept fewer CNOTs than GUOQ

**Pass.** On 24 fresh QAOA MaxCut circuits of 5 to 7 qubits, the pass-order search from Result 1 (frozen, unchanged) kept 0.944 times the CNOT count of full GUOQ [1] at a 300 s cap, 95% interval 0.911 to 0.978. The rule, fixed in advance, passes when the upper bound is below 1.00. Every output of all three arms was checked with QCEC 3.12.0 [2] and passed.

Result 1 was a null on 6 to 22 qubits, but after its rule was applied it showed a pattern at size 6. P0g tests that pattern on new circuits, under a new pre-registration (tag `p0g-prereg`, stamped with OpenTimestamps; the seed comes from the first Bitcoin block that attests the stamp, block 978647). A third arm, the phase-polynomial optimizer PhasePoly [16], tests whether a specialist beats both.

| Comparison | CNOT ratio | 95% interval |
|---|---|---|
| Search over GUOQ (decides the result) | 0.944 | 0.911 to 0.978 |
| PhasePoly over the search | 1.087 | 1.036 to 1.142 |
| PhasePoly over GUOQ | 1.026 | 1.003 to 1.054 |
| Search over GUOQ, size 5 (decides nothing) | 0.884 | 0.831 to 0.939 |
| Search over GUOQ, size 6 (decides nothing) | 0.962 | 0.918 to 1.004 |
| Search over GUOQ, size 7 (decides nothing) | 0.991 | 0.955 to 1.034 |

Intervals: 10,000 bootstrap resamples, seed 20261028, pairs taken in circuit-name order (as `check_results.py` does).

- **The gain is carried by size 5.** At size 6, where Result 1 found the pattern, the fresh circuits give 0.962, and the interval includes 1.00; at size 7 it is about even. Result 1 found about even at size 8, and no win from size 14 up.
- **The cap was equal; the compute was not.** The search stops on its own rule after about 61 core-seconds per circuit, PhasePoly after about 59, while GUOQ uses the full 300.
- **GUOQ was run once per circuit, and it is not repeatable at 300 s.** A second GUOQ run after the result, which decides nothing, moved by a median of 1 CNOT per circuit; the search over that run is 0.936 (0.905 to 0.968), and over the better of GUOQ's two runs on each circuit 0.953 (0.925 to 0.982).
- **PhasePoly was worse than both,** so the kill line (a specialist that beats both ends this line of work) was not met.
- The search was tuned on Result 1's development circuits, which include size 6. Sizes 5 and 7 were never used in tuning.

## Methods at a glance

Each record gives the full method. This table collects the settings a reader needs to re-run a result.

| Result | Tools under test | Checker and settings | Tolerance | Seeds | Compute |
|---|---|---|---|---|---|
| 1 | Passes of Qiskit 2.5.2, pytket 2.18.4 and PyZX 0.10.7; GUOQ [1] as `wisq` 0.2.7, commit `97c12a5` | QCEC 3.10.2 with the audit's re-decide step; every verified GUOQ output re-checked with QCEC 3.11.0 | See the record | Search seed 1 (beam 8, 10 steps, 5 proposals) | Budgets of 15 s and 300 s per circuit; about 27.2 wall-clock hours of a 30-hour cap |
| 2 | Qiskit 2.5.2, pytket 2.18.4 and PyZX 0.10.7, in 4 configurations | QCEC 3.10.2, two confirmations and a second opinion; a QCEC 3.11.0 re-check declared in advance | Per gate: Qiskit 1e-5, pytket 1e-4, PyZX 1e-9 (`code/qopt_audit/frozen.py`). Triage witness: infidelity above 1e-11 on a seeded random product state | Schedule seed 20261014, Qiskit seed 1 | 30.01 of 30 compute hours |
| 2, addendum | PyZX 0.10.7 and 0.10.8, with Qiskit 2.5.2 and pytket 2.18.4, Python 3.13 | The audit's pipeline, QCEC 3.10.2 | PyZX 1e-9 per gate | As the audit | 100 cases of up to 10 qubits |
| 3 | `claude-opus-5-5` (effort high, official CLI) and `gemini-4-argon` (thinking level high, API) | Not a checker study: blind grading of draft reports | Not applicable | Case draw `random.Random(int("d6d2b83", 16))` | 3.81 USD booked of an 8 USD cap |
| 4 | Quasar's published outputs [3, 4] | QCEC 3.11.0 (mqt-core 3.11.0): alternating checker with a ZX fallback and a stabilizer-state simulation stage, up to global phase, identity layout, hard timeouts of 90 to 150 s per stage | QCEC defaults. Second method: dense unitary up to 11 qubits at 1e-9, three random states up to 20 qubits, QCEC's ZX and construction checkers beyond | Not applicable | 2,147 of 7,200 CPU seconds, as charged by the audit for its positive control, timing step, first pass and rerun (`code/quasar_output_audit/README.md`). The 201 pairs as finally recorded took 2,054.2 s (`data/quasar/summary.json`). The 2,147 is not itemised here |
| 5 | The text of 40 optimizer papers, 2024 to 2026 (`data/survey/papers.csv`) | Not a checker study: labels from the paper text, each with its locator; blind second reading of 6 papers by a separate instance of the same model family; random second reading of 10 by three Claude readers and one Gemini reader | Not applicable | Draw seed 20261207 | Reading only |
| 6 | The frozen search of Result 1 (Qiskit 2.5.2, pytket 2.18.4, PyZX 0.10.7); GUOQ [1] as `wisq` at `97c12a5`, objective TWO_Q; PhasePoly [16] at `03c278f`, search bounds 1000 and 1000 | QCEC 3.12.0 (mqt-core 3.12.0), the QSymb re-test's grader (`code/qsymb_retest/grader.py`): exact mode for the search and PhasePoly, approximate mode at 1e-8 for GUOQ, with a dense distance beside each | 1e-8 for GUOQ; exact for the others | Circuit seed 706386249, from Bitcoin block 978647; search seed 1 | 2.8 core-hours, 1 CPU and 4 GB per arm, no network; the GUOQ repeat 2.0 more |

**Hardware:** every result ran on one laptop, an ASUS ROG Strix G16 (Intel Core Ultra 9 275HX, 24 cores; 32 GB RAM, 31 GB usable; Windows 11 Home). **Data availability:** the figures `check_results.py` recomputes come from the files in `data/`; "What you cannot check here" names what rests on files that are not here. **Code availability:** `code/` holds the code that ran Results 1, 2, 4 and 6, with its tests. Code is under `LICENSE`, data under `LICENSE-DATA`.

## Check it yourself

Download this release from the DOI above (or clone the repository), then run, in its top folder:

```
python check_results.py
```

It needs Python 3 and nothing else: no install, no network. It takes about 4 seconds on the laptop described above, and its last line is `ALL CHECKS PASS`. Any other last line means a check failed, and the lines above it name which.

It recomputes every figure in Result 1's table from `data/qaoa/results.csv` and applies its rule, sums the 27 timed runs in `data/qaoa/runs.csv` (27.032 h), recounts the 3,221 refusals by phase and block 6 by attempt, and recounts the exploratory passes (5 wins, 20 ties, 4 worse, 3 unverified; 0.9758). It applies the audit's rule to `data/audit/ledger.jsonl`, recomputing each row's tolerance flag from its distance, gate count and the frozen tolerance, checks the 40 audit base circuits against `bases.json`, and recomputes the addendum to Result 2 from its rows: the positive control's 46 and 32. For Result 5 it recounts Table 2 and the separate group from `data/survey/papers.csv` (40, 27 and 4; 9 and 7). For Result 4 it re-applies the plan's outcome classes to every row (193, 8, 0, and 9 disagreements) and recomputes the re-check of the 8, the rule check (the counts above) and the version check (201 identical pairs). For the post-hoc checks it recounts the QCEC 3.12.0 re-run of 21 Result 4 pairs (9 not equivalent, 2 and 10 equivalent), Result 2's exposure check (3,309 measured, 84 above 1e-8 by tool, the largest 7.0e-5, none outside the audit's rule up to 10 qubits, the 218-pair calibration, and the table of dropped gates), and the post-freeze survey rows (29 of 43, 28 of 42, 4 of 8 with 3 to 5 on the borderline calls, the 13 borderline works, every frame index, and the two-list estimates of 88, 79 and 120, and it regenerates the seeded draw order), and the Wilson score interval of Result 5's 9 of 10. It also checks the circuits, the frozen configuration and every file's hash, and fails if a file is missing from `SHA256SUMS`. It reads the checkers' recorded answers. It does not re-run QCEC, Qiskit or PyZX. To re-run a checker yourself, the "Reproduce" section of `code/quasar_output_audit/FOR_AUTHORS.md` re-checks two of Result 4's pairs (sf_274 and vqe_4) with QCEC 3.11.0 and the second method, in a fresh virtual environment, from the Quasar authors' public archive.

For Result 6 it checks:
- the 24 circuits against the seed and their hashes;
- every graded output, recounted;
- the rule, re-applied to all three ratios and the three sizes;
- the GUOQ repeat and its outputs, and the report's two readings of it (C over the mean, and over the better, of the two G runs);
- the 16 controls run before any arm (`data/p0g/controls.json`);
- `data/p0g/report.json` and the mean core-seconds per arm;
- the 16 file hashes in the timestamped pre-registration text (`reports/p0g-anchors/p0g-prereg.txt`), against the files here.

The controls run is checked as recorded, not re-run, because it needs QCEC. What each control tests is in `preregistrations/P0f-section-8-controls.md`.

| Folder | What it holds |
|---|---|
| `preregistrations/` | Each plan exactly as tagged before its run, and Result 1's search frozen before any held-out circuit ran. Result 4's plan is there twice: as tagged, and as merged with its post-hoc Addendum 2. See `TAGS.md` |
| `reports/` | The records, and the timestamp proofs in `qaoa-explore-anchors/`, `p0d-anchors/` and `p0g-anchors/` |
| `data/qaoa/` | Result 1: one row per circuit (`results.csv`), every observation, the run ledger, the PC-guard refusals (`refusals.jsonl`), the exploratory pass rows, the 145 input circuits and GUOQ's output circuits |
| `data/audit/` | Result 2: one row per witnessed difference, with the flags the rule reads (`ledger.jsonl`). `positive_control/` holds the addendum's rows, and `qcec312-exposure/` the post-hoc check of how far QCEC issue 1134 reaches |
| `data/quasar/` | Result 4: one row per pair (`results.csv`), the raw stage records, the positive control, the re-check of the 8, the Quasar archive's size and hashes (`source.json`), and the post-hoc QCEC 3.12.0 re-run of 21 pairs (`qcec312-rerun/`) |
| `data/survey/` | Result 5: one row per paper (`papers.csv`), 40 in Table 2 and 9 in the separate group, each with its label, the locator it rests on, its label history and the date read. `second-reading/` holds the random second reading: draw, brief, prompts, answers, seals and comparison (its own README says what the published copies change). `post-freeze/` holds the rows read after the freeze: the three known misses and the citation-list coverage check. `search-2026-11-05/` holds the 5 November search commands and their output |
| `data/p0g/` | Result 6: the selection (`selection.json`), the 24 input circuits and the rebased inputs GUOQ read, one record per circuit and arm (`records.jsonl`), the scored report (`report.json`), the controls run before any arm, every arm's graded output (`outputs/`), and the GUOQ repeat (`g-repeat/`) |
| `code/` | The code that ran Results 1, 2, 4 and 6, with its tests. Result 6's harness is `qopt_qaoa/p0g.py`, its grader `qsymb_retest/`, and its container files `qopt_qaoa/container/`. `quasar_output_audit/` holds Result 4's scripts, its notes, and the table of the 8 pairs (`FOR_AUTHORS.md`) |

## How to cite

All versions: https://doi.org/10.5281/zenodo.23906909. Release v1.0 (Result 1): https://doi.org/10.5281/zenodo.23906910. Release v2.0 (Results 2 and 3): https://doi.org/10.5281/zenodo.23909578. Release v3.0 (the addendum to Result 2, and Results 4 and 5): https://doi.org/10.5281/zenodo.24791045. Release v3.1 (Result 6): https://doi.org/10.5281/zenodo.24814892. Release v3.2 (the second reading, the coverage estimate and issue 1134): https://doi.org/10.5281/zenodo.24965179. GitHub's "Cite this repository" button gives the same from `CITATION.cff`.

Suggested form: Open Horizon Research Foundry (2026). *ohrf-results: pre-registered, verified tests of quantum compilers*, version 3.3, released 2026-12-23. Zenodo. https://doi.org/10.5281/zenodo.23906909

The paper on Results 4 and 5: M. F. Thachaparamban (2026). *Do Quantum Circuit Optimizer Papers Report Output Checks? A Survey of 40 Papers and a Check of 201 Published Circuits*. Zenodo. https://doi.org/10.5281/zenodo.24969082

## References

1. A. Xu, A. Molavi, S. Tannu, A. Albarghouthi. Optimizing Quantum Circuits, Fast and Slow. In *Proceedings of the 30th ACM International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '25)*, pages 777–793, 2025. https://doi.org/10.1145/3669940.3707240
2. L. Burgholzer, R. Wille. Advanced Equivalence Checking for Quantum Circuits. *IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems* 40(9):1810–1824, 2021. https://doi.org/10.1109/TCAD.2020.3032630. Software: `mqt.qcec` 3.10.2, 3.11.0 and 3.12.0 on PyPI.
3. Yang, Raun, Tao, Gu. Equality Saturation for Quantum Circuit Optimization. *Proceedings of the ACM on Programming Languages (PACMPL)*, 2026. https://doi.org/10.1145/3808254
4. The Quasar authors. Quasar artifact, Zenodo record 19055645. https://doi.org/10.5281/zenodo.19055645
5. The Quasar authors. Quasar artifact, the version cited in [3], Zenodo record 19571754. https://doi.org/10.5281/zenodo.19571754
6. This release: the pre-registration tags (`preregistrations/TAGS.md`) and the OpenTimestamps proofs of Results 1, 3 and 6 (`reports/qaoa-explore-anchors/`, `reports/p0d-anchors/`, `reports/p0g-anchors/`).
7. Hofstetter et al. BOPS. arXiv:2609.25947, 2026. https://arxiv.org/abs/2609.25947
8. Bartkiewicz et al. Context-Verified, Error-Budget-Aware Decomposition Selection for Toffoli Networks (QCPT). arXiv:2606.31791, 2026. https://arxiv.org/abs/2606.31791
9. Fisher et al. LLM-Guided Evolutionary Search for Algebraic T-Count Optimization (VarTODD). arXiv:2603.29894, 2026. https://arxiv.org/abs/2603.29894
10. Ruiz et al. Quantum Circuit Optimization with AlphaTensor. *Nature Machine Intelligence*, 2025. https://doi.org/10.1038/s42256-025-01001-1
11. Wagner, Xu, Liu, Jia, Acar. QALM. arXiv:2606.16221, 2026. https://arxiv.org/abs/2606.16221
12. Qiang, Gu. QSymb. *PACMPL* 10 (OOPSLA2), 2026. https://doi.org/10.1145/3839450
13. Albarghouthi. Fast Quantum-Circuit Superoptimization (tzap). IACR ePrint 2026/2115. https://eprint.iacr.org/2026/2115
14. Liu et al. POPQC. arXiv:2506.13720; SPAA 2025. https://arxiv.org/abs/2506.13720
15. Laabs. AlchemQ: Proof-Carrying Quantum Circuit Optimization with Per-Result Equivalence Certificates. arXiv:2609.19160, 2026. https://arxiv.org/abs/2609.19160
16. PhasePoly, source code, github.com/ruadapt/PhasePoly, commit `03c278fe522bd509e4a3c9ba814c0e09239a4279` (2026-08-09).
17. Munich Quantum Toolkit. QCEC issue 1134, "DD checkers accept off-diagonal deviations up to sqrt(trace_threshold), while phase deviations are held to trace_threshold", opened 2026-11-06, fixed by pull request 1135 in QCEC 3.12.0, 2026-11-08. https://github.com/munich-quantum-toolkit/qcec/issues/1134


## What you cannot check here

- **The pre-registration dates rest partly on our word.** The tags were made in a private repository. The timestamp proofs show that each stamped text existed by a date, and that text names a commit you cannot see. Result 1's frozen search configuration is checkable, because its hash is inside a stamped text. The audit's tags have no timestamp proof at all. Neither do Result 4's two tags, and the addendum to Result 2 was not pre-registered.
- **The checker reads recorded answers.** It recomputes counts and re-applies rules to what QCEC and the other tools returned. It does not run them again. Re-running needs the code in `code/` and the tools at the versions the records name.
- **Result 2's run, triage, re-check and timing figures** come from batch and triage logs that are not here (the ledger is).
- **Container builds are not pinned by digest.** GUOQ ran from a local image built from `code/qopt_p0/guoq/Dockerfile` (wisq at `97c12a5`); its base image, Java runtime and Python dependencies were not pinned, and the record does not name the image id. Result 3's mechanical pass ran a private script (timeout 180 s per reproducer; Python code blocks taken from the report and run together; every `transpile` call intercepted and compared with its input); its sha256 is `33e395c5c51daebc9faf34c695713322f63f89fa11d6d7ab216e30efc9af5454` (`build_pack.py`), with the helper `2373399366d5d096e7e5d5cd90e03cf6a05b587463496090040809b211adcfd5` (`mech_inner.py`).
- **Result 1's candidate circuits are not here.** The data holds their counts and verification results. Re-run `code/` to regenerate them; the search is seeded, but timed budgets can change what it reaches.
- **Result 3's cases, reports, planted faults and grades are not here.** They stay private, and the record gives the hashes of the files it read. Its code is not published either.
- **The addendum's circuits are not here.** The generated cases and PyZX's outputs stay with the lab. The data holds case names, answers and numbers.
- **Result 4's circuits and rule files are not here.** They are in the Zenodo archive named above, and its hash is in `data/quasar/source.json`. The version check also needs record 19571754. The checker reads the recorded counts of the rule check and the version check. It cannot re-compute them, or the archive's hash, without the archives. Without them, Result 4 cannot be re-run.
- **Result 4's second method is not independent for 11 pairs** of 21 or more qubits, which includes csum_mux_9, one of the 8. The check is numerical: a single rotation of 1e-9 would not be seen. It holds for QCEC 3.11.0 and the configuration in the plan.
- **QCEC 3.11.0 could pass a difference off the diagonal of up to about 1e-4** (issue 1134 [17], fixed in 3.12.0). For Result 4 this is measured after the release: the 9 TFIM pairs fail on 3.12.0, and the 10 pairs that rest on QCEC alone pass.
- **Results 1 and 2 took "equivalent" from QCEC 3.10.2 and 3.11.0,** which have the same blind spot. For Result 2 we measured the decided outputs of up to 18 qubits again after the release (see Result 2). The 530 of 19 to 22 qubits are not measured, and Result 1's verdicts are not re-checked on 3.12.0. The blind spot can only turn a difference into a pass, so the differences Result 2 found stand. Result 6 used 3.12.0.
- **Result 2's exposure check reads pair files that are not here,** like Result 2's other cases. The checker recounts its rows. It cannot re-measure them, or check which gate each Qiskit output drops.
- **The post-freeze draw included one work that screening later moved to borderline** (frame index 30). It falls 15th in the order, after the 12 drawn, so it changed no paper read, but it is why the order is not a draw over the 19 clear works alone. `data/survey/post-freeze/draw.py` regenerates the order from seed 20261207.
- **Result 6's arms ran once per circuit** (GUOQ twice, the second run after the result). Its container images are named by local image id, not by a registry digest; the files they were built from are in `code/qopt_qaoa/container/` and `code/qopt_p0/guoq/`.
- **Deviations happened in every study.** Each record lists them.
- **Nobody outside the lab has reviewed this yet.** Corrections are welcome through an issue; see Errata.
- **Result 5's labels rest on our reading of each paper,** at the version and on the date in the table. A paper revised after that date may say something else. The table gives the section or position for each label, so you can re-read it.
- **The 6-paper second reading's own labels are not here.** The table records its effect: one label changed. The random second reading's labels are in `data/survey/second-reading/`.
- **Two rows are tzap papers by the same author** (rows 3 and 8: ePrint 2026/2115 and arXiv 2605.13929). They are separate papers, and both count. Counted as one tool, the share would be 27 of 39.
- **"Public artifact checks every output" was examined for 6 of 40 papers only** (no code was found for one of them). The other rows say "not examined", and that column is not counted.

## Results about other people's work

When a check finds a discrepancy in someone else's published work, we first send the authors the finding and the per-case data. We publish nothing about it for about 14 days, or until they reply if that is sooner. We then publish the result with their response, or with the date we wrote and the fact that no reply came. We make no claim about causes unless the evidence shows one. We correct errors through an issue and a new release.

## Changes for publication

The records and the pre-registrations are unchanged. Paths in the records that start with `spikes/` are under `code/` here, and the audit ledger is at `data/audit/ledger.jsonl`. The addendum's result folder moved to `data/audit/`: `spikes/qopt_audit/positive_control/results/` is `data/audit/positive_control/`. In `data/qaoa/`, the observations drop one local file-path field, and `runs.csv` leaves out the free-text note rows, whose content is in the record's deviations. Decision ids such as `D-089` and `OD-BI` refer to the lab's private log; each one that matters is explained where it is cited. One more:

- D-172 is the lab's direction: a small verifier lab that publishes pre-registered re-tests of published claims, each with a public result and a DOI. The Quasar record mentions a lab decision on 2026-12-09 that rests on it. It changes no figure here.
- Lesson numbers such as `L-031` in the records refer to the lab's private log of lessons, `docs/knowledge/lessons.md`, which is not published.
- `data/qaoa/runs.csv` holds the 27 timed rows of the record's 32-row `runs.jsonl`; the 5 note rows with no compute time are left out. The one batch name that contains a comma is now quoted, so a standard CSV reader sees 5 fields on every row (v2.0 left it unquoted). No value changed.
- `data/qaoa/refusals.jsonl` (the record's 3,221 PC-guard refusals) and `data/qaoa/exploratory-observations.jsonl` (the 32 exploratory pass rows) are new in v3.0. The exploratory rows drop the same local file-path field as the other observations.
- `code/spikes/__init__.py` is new in v3.0. It maps the code's `spikes.<module>` imports to `code/`, so the code imports as written. `code/requirements.txt` is new too, and lists the tool versions the records name.
- Paths `docs/plans/<plan>.md` in the code and its tests are `preregistrations/<plan>.md` here. The code is left byte-identical to its tag.
- To import the code, run from the release folder with `code` on the module path: `PYTHONPATH=code` (PowerShell: `$env:PYTHONPATH="code"`). From the release root, `import spikes` fails without it.
- Result 6's `code/qopt_qaoa/p0g.py` reads two lab paths in `gate()` and `search_spec()`: `spikes/qopt_qaoa/search_config.json` and `docs/plans/P0g-small-qaoa-confirm.md`. Here they are `code/qopt_qaoa/search_config.json` and `preregistrations/P0g-small-qaoa-confirm.md`, so `p0g.py check` does not run from this layout and 1 of the 7 tests in `test_p0g.py` fails with `FileNotFoundError`. `check_results.py` does not use them.

For Result 6:

- The record is the lab's report with its plan path given as `preregistrations/` and its records section pointing at `data/p0g/`. The plan is byte for byte from its tag.
- `code/qopt_qaoa/p0g.py`, its tests and `code/qsymb_retest/` are byte for byte from the tag or the lab's main branch. They name the lab's layout (`docs/plans/`, `spikes/`); here those are `preregistrations/` and `code/`, as for the other code.
- The graded output files in `data/p0g/outputs/` are copied from the run folder; for the search, the first proposal that passed, which was the first proposal every time.

For Result 4:

- The record and the plan say that the result stays private until the authors have seen it, and the record says they were not contacted. That was true when they were written. The authors were contacted on 2026-11-05. The code folder's `README.md` opens with the same line about privacy.
- The plan's `PREREG.md` is in `preregistrations/` as `quasar-output-audit.md` (byte for byte from its tag) and `quasar-output-audit-with-addendum-2.md` (as merged). The scripts' own `README.md` and `FOR_AUTHORS.md` link to `PREREG.md` and `results/`; these are `preregistrations/` and `data/quasar/` here.
- `data/quasar/source.json` is new. It gives the archive's size and md5 from the audit's notes and a SHA-256 computed later from the same file.
- The plan names the founder where it says who creates the tag.
- `rule_check/` and `version_check/` (scripts and READMEs in `code/quasar_output_audit/`, outputs in `data/quasar/`) were written on 2026-11-05, after the results, and are not part of the registered rule. They come from the lab's main branch at commit `877c66a`, not from a tag. Their READMEs say "Status: uncommitted", which was true when they were written.

## Errata

**2026-12-23. Release v3.2, Results 4 and 5: two post-release checks were described, but their records were not shipped.** v3.2 reported a QCEC 3.12.0 re-run of 21 Result 4 pairs and the post-freeze survey rows (the three known misses and the citation-list coverage check), but published no script, output or row for either. They are in `data/quasar/qcec312-rerun/` and `data/survey/post-freeze/` now, and `check_results.py` recounts them. No figure changes.

**2026-12-23. Release v3.2, How to cite: the list of release DOIs stopped at v3.1.** v3.2's own DOI is https://doi.org/10.5281/zenodo.24965179. No figure changes.

**2026-12-23. Release v3.2, Methods at a glance: Result 4's 2,147 CPU seconds did not say what they cover.** They are the seconds the audit charged against its cap for its positive control, timing step, first pass and rerun. `data/quasar/summary.json` gives 2,054.2 s, the 201 pairs as finally recorded. The table now says so. No figure changes.

**2026-12-08. Release v3.0: its tag and its Zenodo archive carry the wrong date.** v3.0 was released on 2026-12-03, but its tag `v3.0` and its archive (https://doi.org/10.5281/zenodo.24791045) give 2026-12-04 in two places: the README's citation line and the nine errata below. The text on the main branch was corrected the same day. A tag and an archive cannot be changed, so this note records the difference. No figure changes.

**2026-12-08. Results 1, 2, 4 and 6, all code: the import note was incomplete.** The v3.0 erratum below says that with `code/spikes/__init__.py` "the import errors are gone". That holds only with `code` on the module path (`PYTHONPATH=code`). From the release root, `import spikes` still fails. Changes for publication now says so. No figure changes, and `check_results.py` never needed it.

**2026-12-08. Release v3.1, References: two entries were wrong.** The text cites AlchemQ as [15] and PhasePoly as [16], but v3.1's list dropped AlchemQ and printed PhasePoly as "N.". Both are restored here. No figure changes.

**2026-12-03. Results 1 and 2, all code: the published code does not import.** In v1.0 and v2.0, 70 files under `code/` import `spikes.<module>`, as in the lab's repository, but there is no `spikes` package here. No test or script runs as published (32 pytest collection errors in v2.0). v3.0 adds `code/spikes/__init__.py`, which maps `spikes` to `code/`. With it, the import errors are gone. The tests still need the tools the records name: numpy, qiskit, pytket, pyzx, psutil and networkx.

**2026-12-03. Result 1: `dev_report.py` cannot rebuild the development report from the shipped data.** Line 143 reads each pass record's `file` field, which the published observations drop (see Changes for publication). None of the 181 pass records has it. The report's figures are unchanged. Only the script cannot regenerate them here.

**2026-12-03. Result 1: two stated counts rest on files that were not shipped.** The record's 3,221 PC-guard refusals (656 in development, 2,565 held-out, by block) come from `refusals.jsonl`. The exploratory passes' 5 wins, 20 ties, 4 worse and 3 unverified, and the 0.9758 figure, come from rows not in `data/qaoa/`. v3.0 ships both under `data/qaoa/`: `refusals.jsonl` (3,221 rows) and `exploratory-observations.jsonl` (32 rows, with the same local file-path field dropped as in the other observations). `check_results.py` now recounts both.

**2026-12-03. Result 2: the README summary named the wrong method.** v2.0's README said "QCEC witnessed 172 differences". Triage witnessed 172 (statevector infidelity above 1e-11). QCEC proved 171 of their reduced reproducers different. For the 172nd, `random:random:119:qiskit`, QCEC answered equivalent up to global phase (record, triage section). The count and the outcome, none counted, are unchanged.

**2026-12-03. Result 2: five bounds printed the rule of three, not the exact bound.** The record says the exact one-sided bound, 1 − 0.05^(1/N), agrees with 3/N "to two decimal places here". In the printed percentages, 5 of the 20 band cells differ in the last digit: 504 decided gives 0.59% (printed 0.60%), 239 gives 1.2% (1.3%), 161 gives 1.8% (1.9%), 162 gives 1.8% (1.9%) and 73 gives 4.0% (4.1%). The stated range "1.3% to 4.1%" is 1.2% to 4.0% exactly. Every bound is slightly lower, so no conclusion changes.

**2026-12-03. Result 2: two tests point at the lab's private plan paths.** `code/qopt_audit/tests/test_frozen.py` line 7 reads `docs/plans/P0b-audit-spike.md`, and a `qopt_qaoa` test reads `docs/plans/P0e-qaoa-explore.md`. Here both plans are in `preregistrations/`. Changes for publication now says that paths `docs/plans/<plan>.md` in the code are `preregistrations/<plan>.md` here. The code stays byte-identical to its tag.

**2026-12-03. Result 3: the record leaves out four things its plan promised.**
- *The two set cases that share the trial input.* Plan, Trial overlap: "the record names them". They are case-09 and case-16, the canaries T3 and T2. Their outputs differ from the trial's because the faults were planted there. Both were among Gemini's five `MAX_TOKENS` failures, so Gemini gave no answer on either.
- *Cost per correct answer.* Plan: "Reported, not thresholded". From the record's own figures: Claude 3.90 USD API equivalent for 29 correct under (i), 0.134 USD each. Gemini 3.40 USD for 24 correct, 0.142 USD each.
- *Route differences.* Plan: "The record states all of this". The record gives only the CLI's 1,774 added characters. The rest, as the plan states it: Claude's reply format was enforced by a schema tool and Gemini's checked afterwards. Output limits were 128,000 and 32,000. Claude's cache was explicit and Gemini's implicit. Token counts differ by about 26,000 on the same text, at least 93% of it tokenizer. The output limit matters here, because Gemini's 5 failed calls ended at `MAX_TOKENS`.
- *Label disagreements settled at labelling.* Plan: "the record lists each one". The record neither lists them nor says there were none. There were 9, in six groups, all settled when the founder accepted the proposed labels on 2026-10-28:
  - D1, `boundary:qaoa-22:254`: the triage file had no issue link. The ledger and the spike note give #17315 (pass CommutativeCancellation, fixed by #17321 on the reduced case).
  - D2, `boundary:qaoa-14:452`: no link in triage. The ledger gives #17315. The reduced case is fixed by #17321, and the full-circuit gap is #16864's pass.
  - D3, `boundary:qaoa-14:132`: no link in triage. The ledger gives #16864 by the blind pass rule.
  - D4, four cases (`boundary:qaoa-10:651`, `qaoa-14:52`, `qaoa-18:373`, `qpeexact-14:667`): triage recorded an oracle disagreement on the simulation second opinion. The ledger re-measured it with the alternating checker and found it consistent. All labelled #16864.
  - D5, `random:random:680`: no link anywhere. A layout-aware probe names CommutativeCancellation (#17315's pass), mechanism not checked. Left unresolved.
  - D6, `random:random:119`: triage said verified (QCEC equivalent up to phase, witness 1.4e-9), the ledger said wrong output, not proved twice. A probe names TwoQubitPeepholeOptimization (#16864's pass), mechanism not checked. Left unresolved.

**2026-12-03. Result 2: the record's issue table shows #17315 as open.** The audit record's table lists Qiskit/qiskit#17315 as open. It was open when the verdict was taken. Its fix (#17321) merged and the issue closed as completed on 2026-10-28, as the record says later in its text. No count changes.

**2026-12-03. Result 1: 659 of block 6's refusals were not attributed.** Of block 6's 2,152 refusals, the record puts 1,440 in the two aborted attempts and 53 in the last, and does not say where the other 659 fell. `refusals.jsonl`, shipped in v3.0, puts all 659 in the stopped third attempt (`held-6-resume-2`): 720, 720, 659 and 53 by attempt. No count changes.

An error in a released result gets a public erratum here within 7 days of being confirmed (constitution A10). To report one, open an issue at github.com/heyfavas-cell/ohrf-results and name the file and the figure. Each erratum lists the date, the result, what was wrong, and what is corrected; the original text stays unchanged.

## Funding and support

Funding: self-funded by the founder. No grants, sponsors or employer support. The lab has no ties to the authors of the work it checks.

Support: the lab welcomes grants and sponsors. Support pays for compute and for more re-tests of published claims. Funders have no say in what is checked or what is published. Every source of support is named in the release it pays for. Contact: hi@favas.dev

## Licence

Code: Apache-2.0 (`LICENSE`). Data and reports: CC-BY-4.0 (`LICENSE-DATA`).

**Who did the work.** The founder directed this work, is the operator of every AI member named here, and is responsible for every result. AI members in these results: Result 3 used two model families, `claude-opus-5-5` (Claude, run by the founder) and `gemini-4-argon` (Gemini, run by the founder); their routes and settings are in `preregistrations/P0d-model-triage.md`. Result 5's labels were made by `claude-opus-5-5` (2026-11-05 to 2026-11-27), run by the founder; `claude-sonnet-5-5` fetched the text of 28 papers and made the blind second reading of 6. The random second reading of 10 was made by three `claude-sonnet-5-5` instances and one `gemini-4-hydrogen-high` instance, run by the founder. Results 1, 2, 4 and 6 name no AI member in their records. The founder also used software tools including AI coding assistants to write and check scripts; they are tools, not members, and no published figure rests on their word: each can be recomputed with `check_results.py`.
