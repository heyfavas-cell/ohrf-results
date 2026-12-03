# Rule check: do the rewrite rules in the Quasar artifact hold only up to a relative phase?

Date: 2026-11-05. Not part of the registered rule. Status: uncommitted. Data: `seq-eg/rules.txt`, `rules_pairwise.txt`, `rules_full.txt`
of Zenodo record 19055645; the three files are byte-identical in record 19571754 (see `../version_check/`).

Script: `check_rules.py` (numpy; reads the rule text as data; angle expressions go through a small evaluator that accepts numbers, `pi`,
theta names and `+ - * /`). Output: `rule_check.json`. CPU: 2.2 s.

Method. Each rule's two sides are built as unitaries on the qubits the rule names, with random angles (2 draws per rule, seed 5) and every
qubit name mapped to a different qubit. Standard `rz` = diag(e^(-it/2), e^(it/2)), `sx` = (1/2)[[1+i, 1-i], [1-i, 1+i]]. A rule is
classed exact (largest element difference below 1e-9), global phase only, relative (diagonal, non-global) phase, or other mismatch.

| Class | rules.txt (65 lines, 39 rules) | rules_pairwise.txt | rules_full.txt |
|---|---|---|---|
| Exact | 33 | 2,408 | 9,011 |
| Global phase only | 5 | 520 | 0 |
| Relative (diagonal) phase | 0 | 0 | 0 |
| Other mismatch | 0 | 0 | 0 |
| Not parsed: `rz 0 ...` rules (identity) | 1 | 110 | 1 |

The only gates in the three files are `cx`, `rz`, `sx` and `x`; there is no `ccx`, `ccz`, `t` or `tdg`.
Examples, global phase only: `sx qc ; rz (pi) qc; sx qc; ==> rz (pi) qc;` and
`sx qc ; rz (pi/2) qc; sx qc; ==> rz (pi/2) qc; sx qc; rz (pi/2) qc;`.
The inputs of mod_mult_55, rd53_131 and sf_274 contain only `cx`, `rz`, `sx` and `x`.

Caveats.
- Rules were tested in isolation, not as applied inside the e-graph optimizer.
- Rule instances in which different qubit names stand for the same qubit were not tested.

Reproduce: `python -I check_rules.py <artifact_root>/seq-eg <out_dir>`.
