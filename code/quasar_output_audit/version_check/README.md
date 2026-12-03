# Version check: Zenodo 19055645 (audited) against 19571754 (cited by the paper)

Date: 2026-11-05. Not part of the registered rule. Status: uncommitted.

Data. Record 19571754 (published 2026-04-14, CC-BY-4.0), file `quasar-artifact.tar.gz`, 14,887,689 bytes, md5
`ff3a49973c97316bca0fb2d347ea5478` (matches the md5 and size on the record). Listed before unpacking: no absolute
paths, no `..`, no links. Unpacked into an empty folder; nothing in it was run. The audited record is 19055645
(2026-03-16, 14,862,697 bytes).

Script: `compare_versions.py` (reads files, compares SHA256, runs nothing from either archive). Output:
`compare_versions.json`. Pair list: `select_pairs.py` output on 19055645 (201 rows); `select_pairs.py` on 19571754
gives a byte-identical list.

## Result

| Item | Count |
|---|---|
| Pair rows compared | 201 |
| Unique files behind them (inputs and outputs) | 377 |
| Identical / changed / missing | 377 / 0 / 0 |
| Pairs identical in input and output | 201 of 201 |
| Selection (best cx, total, fidelity per case) | identical |
| Changed among the 8 not-equivalent pairs | 0 |
| Run files under `results_provided/runs/` (all cases) | 0 changed, 0 only in one version |

No pair file changed, so the QCEC check and the recheck were not re-run (0 CPU hours). The 193 / 8 / 0 counts follow from
byte-identical inputs and outputs and the identical selection; they were not re-measured on 19571754.

Rule files `seq-eg/rules.txt` (65 lines), `rules_pairwise.txt` (3,067), `rules_full.txt` (9,045) and `rules.py` (199):
all four byte-identical.

## Other changed files (outside `results_provided/runs/`)

Tree: 2,690 files (19055645), 2,692 (19571754). 8 changed, 5 only in the old, 7 only in the new.
- Changed: `README.md` (reproduction instructions, memory note, pre-built image; the sentence with the headline
  percentages is no longer in it), `Dockerfile`, `draw_all.sh`, `scripts/draw_depth.py`, `seq-eg/optimize.py`,
  `seq-eg/batch_run_timed.py` (per-step snapshots), `seq-eg/entry.py`, `results_provided/list_full.txt` (21 lines removed).
- Only in the new: `case_step_config.csv`, `view.csv`, `scripts/build_case_step_config.py`, `scripts/build_step_config.py`,
  `scripts/run_dag_eg.py`, `scripts/run_gap_fix.py`, `scripts/run_main.sh`.
- Only in the old: `.dockerignore`, `.gitattributes`, `.gitignore`, `dag-eg/.gitignore`, `scripts/run_fig15.sh`.
- Neither README contains the phrase "functionally equivalent"; both use "equivalent circuits" in the first paragraph only.

Reproduce: `python -I compare_versions.py <old_root> <new_root> <pairs_sel.csv> compare_versions.json`.

## GitHub comparison (VeriGu/Quasar, commit 89dfae5, committed 2026-04-22 04:32 UTC, parent d776cb6 of 2026-03-16)

- Selection: `list_full.txt` lost 21 entries (197 to 176 lines). All 21 have a folder in `results_provided/runs/` and none has a file in
  `benchmarks/circuits/`, so they are outside the 176 cases behind the 201 pairs. `case_step_config.csv` (177 lines, new) lists
  starting steps for the run scripts. The audited selection reads `benchmarks/circuits/` and the run folders, which are unchanged;
  it gives the identical 201 pairs on 19571754 (checked above). No pair is added, dropped or swapped.
- Version order: all 12 files the commit changed are byte-identical (git blob hashes, no line-ending filters) in the 19571754
  tarball, so the tarball contains the content of 89dfae5. It is not older than that commit. The record page dates the tarball
  2026-04-14, eight days before the commit; that date mismatch was not investigated. The tarball also holds `view.csv`, which is not
  in the commit.
