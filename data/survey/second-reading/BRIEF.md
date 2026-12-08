# Blind second reading: 10 survey papers (2026-12-07)

Published copy: names of the lab's AI readers, a quoted request and lab paths are replaced or removed (see README.md).

## The rule that makes it count
- Label from the PDF text in `papers/` only.
- Do NOT open `data/survey/papers.csv`, the paper draft (its Table 3 or text), the v3.0 release survey files, any survey notes, or past mail about survey labels, before your answer is sealed.
- If you have seen our labels before (the three Claude readers' parent chats all have), do the reading in a **fresh context that has none of that memory** (a fresh subagent given only this brief and the PDFs), and say so in your answer. The Gemini reader: say whether you have read the v3.0 survey table before.
- Work alone. Do not compare with another reader before the seal.

## Labels (one per paper, for what its text says about checking its FINAL output circuits)
- A. all, exact: every final output is checked against its input by a named exact method
- B. all, approximate: every final output is checked against a distance or fidelity threshold
- C. sample: some final outputs, or some input states, are checked, but not all
- D. per-step only: each rewrite is checked during the search, but no final output is
- E. by construction: correctness is argued from sound rules, constraints or proofs, and no output check is reported
- F. not stated: the paper does not address output correctness

## How to read one paper
Search the text for: equivalen, verif, QCEC, unitary, fidelity, correct, sound, check, test. Read every hit in context, plus the start of the evaluation section and any artifact or limitations section. Label what the paper STATES, not what its code might do.

## Papers (files in `papers/`, hashes in `papers.sha256`)
1. paper-01.pdf: Equality Saturation for Quantum Circuit Optimization (Quasar), Yang, Raun, Tao, Gu
2. paper-02.pdf: Fast Quantum-Circuit Superoptimization (tzap), Albarghouthi
3. paper-03.pdf: AlchemQ, Laabs
4. paper-04.pdf: Optimizing Quantum Circuits, Fast and Slow (GUOQ), Xu et al.
5. paper-05.pdf: Automated quantum circuit optimization with randomized replacements, Szyniszewski et al.
6. paper-06.pdf: Context-Verified, Error-Budget-Aware Decomposition Selection for Toffoli Networks (QCPT), Bartkiewicz, Tulewicz
7. paper-07.pdf: Quantum Circuit Optimization with AlphaTensor, Ruiz et al.
8. paper-08.pdf: Circuit compilation in the quspect quantum SDK, Xu et al.
9. paper-09.pdf: SSR: A Swapping-Sweeping-and-Rewriting Optimizer, Huang et al.
10. paper-10.pdf: Cobble: Compiling Block Encodings, Yuan et al.

## Answer format (exactly this, 10 lines, then 2 lines)
```
1 <A-F> <page or section> <one short reason>
...
10 <A-F> <page or section> <one short reason>
reader: <name>, <model>, fresh context yes/no, seen our labels before yes/no
time: <minutes spent, measured>
```
If a paper fits two labels, give your pick first and the other in the reason.

Send the answer to the coordinator. The coordinator seals it with sha256 on arrival and compares only after all four are sealed.
