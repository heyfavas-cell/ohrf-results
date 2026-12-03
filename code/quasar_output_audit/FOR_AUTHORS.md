# Pairs reported not equivalent: Quasar artifact, Zenodo record 19055645

Checked: 201 (input, output) pairs from `quasar-artifact.tar.gz`. 193 were proven equivalent up to global phase.
The 8 below were reported not equivalent. All paths are relative to the top folder `quasar-artifact/` of the archive.
Input: `benchmarks/circuits/<case>.qasm`. Output: `results_provided/runs/<case>/<file>`.

| Case | Best-of metric | Step | Qubits | Input file | Output file | QCEC 3.11.0 | Second method | Recheck class |
|---|---|---|---|---|---|---|---|---|
| mod_mult_55 | cx, total, fidelity | 12 | 9 | benchmarks/circuits/mod_mult_55.qasm | results_provided/runs/mod_mult_55/fidelity_step12.qasm | not equivalent | not equal (dense unitary) | diagonal phase |
| vqe_uccsd_n4 | total | 8 | 4 | benchmarks/circuits/vqe_uccsd_n4.qasm | results_provided/runs/vqe_uccsd_n4/total_step8.qasm | not equivalent | not equal (dense unitary) | not diagonal |
| vqe_nativegates_ibm_tket_8 | cx, total, fidelity | 5 | 8 | benchmarks/circuits/vqe_nativegates_ibm_tket_8.qasm | results_provided/runs/vqe_nativegates_ibm_tket_8/total_step5.qasm | not equivalent | not equal (dense unitary) | not diagonal |
| vqe_4 | cx, total, fidelity | 11 | 4 | benchmarks/circuits/vqe_4.qasm | results_provided/runs/vqe_4/total_step11.qasm | not equivalent | not equal (dense unitary) | not diagonal |
| tof_10 | cx, total, fidelity | 11 | 19 | benchmarks/circuits/tof_10.qasm | results_provided/runs/tof_10/total_step11.qasm | not equivalent | not equal (3 random states) | consistent with diagonal |
| csum_mux_9 | cx, total, fidelity | 8 | 30 | benchmarks/circuits/csum_mux_9.qasm | results_provided/runs/csum_mux_9/2q_step8.qasm | not equivalent | QCEC ZX: probably not equivalent; QCEC construction: not equivalent | QCEC-only |
| rd53_131 | cx, total, fidelity | 9 | 16 (7 used) | benchmarks/circuits/rd53_131.qasm | results_provided/runs/rd53_131/total_step9.qasm | not equivalent | not equal (dense unitary) | diagonal phase |
| sf_274 | cx, total, fidelity | 9 | 16 (6 used) | benchmarks/circuits/sf_274.qasm | results_provided/runs/sf_274/total_step9.qasm | not equivalent | not equal (dense unitary) | diagonal phase |

Recheck classes. Diagonal phase: the matrix `U_in† U_out` is diagonal and not a multiple of the identity (off-diagonal entries below 1e-14). Consistent with diagonal: no dense test at 19 qubits; on 5 computational-basis inputs the output state equals the input state up to phase. Not diagonal: `U_in† U_out` is not monomial, and no qubit permutation was found. QCEC-only: 30 qubits, the recheck ran only the QCEC options below.

## Configuration

QCEC 3.11.0 (`mqt.qcec`), mqt-core 3.11.0, numpy 2.5.4, Python 3.14.6, Windows. Each check runs in its own process.
Options not listed are the 3.11.0 defaults: `numerical_tolerance` 2.27e-13, `trace_threshold` and `fidelity_threshold` 1e-8, default circuit optimizations, identity qubit layout, no partial equivalence, no ancillae.
- Stage A: `method="alternating"`, `timeout=100` s, `parallel=False`, `nthreads=1`; process killed at 150 s.
- Stage S: `method="simulation"`, `state_type=StateType.stabilizer`, `max_sims=22`, `seed=0`, `timeout=60` s, `parallel=False`, `nthreads=1`; process killed at 90 s.
- Stage B (`method="zx"`, 100 s) runs only if stage A gives no information; it ran for none of these 8 pairs.
- A pair is "not equivalent" if any stage returns `not_equivalent`. Equivalence is up to global phase.
- Second method: own numpy code (`audit.py`), gates rz, sx, x, cx. Up to 11 used qubits: full unitaries, equal if the largest element difference after removing the global phase is at most 1e-9. 12 to 20 used qubits: 3 Haar-random states (`numpy.random.default_rng(20261104)`), equal if the overlap magnitude is at least 1 - 1e-9 for all three. 21 or more used qubits: QCEC `zx` and `construction` (not independent of QCEC).
- Recheck QCEC variants, each with `method="alternating"`, `timeout=100`, `parallel=False`, `nthreads=1`: `backpropagate_output_permutation=True`; `check_partial_equivalence=True` with `set_all_ancillae_garbage=True`; `fuse_single_qubit_gates=False`, `reconstruct_swaps=False`, `reorder_operations=False`, `elide_permutations=False`. The rule was written before the first run (`PREREG.md`); the recheck was added afterwards and is marked as such there.

## Reproduce (bash; set `PY` once in step 1 and keep the same shell for steps 2 and 3; scripts `audit.py`, `select_pairs.py`, `recheck_reorder.py`, `recheck_extra.py` in the current folder)

1. Environment and data:
```
PY=venv/bin/python   # Windows: PY=venv/Scripts/python
python -m venv venv && $PY -m pip install "mqt.qcec==3.11.0" numpy==2.5.4 && curl -L -o quasar-artifact.tar.gz "https://zenodo.org/records/19055645/files/quasar-artifact.tar.gz?download=1" && tar xzf quasar-artifact.tar.gz
```
2. QCEC stages A and S and the second method, for sf_274 (diagonal phase) and vqe_4 (not diagonal); each prints `@@RESULT@@` with the label or `m2_equal`:
```
for c in sf_274:total_step9 vqe_4:total_step11; do for j in '"kind":"qcec","stage":"A"' '"kind":"qcec","stage":"S"' '"kind":"m2"'; do $PY -I audit.py worker "{$j,\"p1\":\"quasar-artifact/benchmarks/circuits/${c%%:*}.qasm\",\"p2\":\"quasar-artifact/results_provided/runs/${c%%:*}/${c##*:}.qasm\"}"; done; done
```
3. Recheck classes (all 8 pairs; about 2,150 CPU seconds for `audit.py run`, then about 60 for the rechecks); read `input_side_monomial` per pair in `out/recheck_reorder.json`, and the phases in `out/recheck_extra.json`:
```
mkdir -p work out && $PY -I audit.py run quasar-artifact work && $PY -I recheck_reorder.py quasar-artifact work out && $PY -I recheck_extra.py quasar-artifact work out/recheck_extra.json
```

## Scope

We checked the published files only. We did not re-run Quasar. We make no claim about causes.
