# Result 4: the QCEC 3.12.0 re-run (post hoc)

This check was run on 2026-12-08, after Result 4 was released. It is not part of the plan, and it changes no count in Result 4.

It asks whether QCEC issue 1134 explains the 9 TFIM pairs where QCEC 3.11.0 said "equivalent" and our second method measured differences. Issue 1134 is the blind spot in QCEC 3.11.0 and earlier: differences off the diagonal of up to about 1e-4 could pass. It was fixed in QCEC 3.12.0. The check re-runs the audit's first stage (QCEC's alternating checker, defaults, 1 thread, timeout 100 s) on QCEC 3.12.0 for 21 pairs:

- **The 9 TFIM pairs:** not equivalent, all 9.
- **2 TFIM pairs where both methods agreed (controls):** equivalent, both.
- **The 10 proven pairs whose "equivalent" rests on QCEC alone:** equivalent, all 10. Every angle in them is a multiple of π/4. That was read from the circuit files when the 10 were chosen, on 2026-12-08, and the two scripts here do not re-check it. One of them, `qcla_com_7`, is reported as equivalent up to global phase, which the plan counts as equivalent.

Files:

- `tfim_rerun.py`, `tfim_rerun.out`: the 11 TFIM pairs (QCEC 3.12.0, Qiskit 2.6.1, NumPy 2.5.5). Each row also gives dense distances: the largest element difference, the operator norm, the Frobenius norm over √N, the largest off-diagonal entry of the phase-aligned relative unitary, and its largest diagonal phase. For all 9 the differences are off the diagonal (largest diagonal phase 5.5e-9). The last 6 lines re-run the reproducer from issue 1134 on 3.12.0.
- `qcec_alone_rerun.py`, `qcec_alone_rerun.out`: the 10 pairs that rest on QCEC alone (QCEC 3.12.0).

To re-run, you need the Quasar artifact (reference [4] in the main README; its hash is in `../source.json`) unpacked, and QCEC 3.12.0:

    python -I -B tfim_rerun.py <unpacked artifact folder>
    python -I -B qcec_alone_rerun.py <unpacked artifact folder>

The run takes seconds. `check_results.py` reads the two output files and recounts the 9, 2 and 10. It does not run QCEC.
