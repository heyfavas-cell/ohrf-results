"""Positive control for the audit's null: PyZX `full_optimize`, run through the audit's own checking pipeline.

`full_optimize` was outside the audit's registered scope (the audit ran PyZX as `full_reduce` plus `extract_circuit`
only). PyZX 0.10.7 has a known wrong-output bug in `basic_optimization`, which `full_optimize` calls; 0.10.8 fixes it.
`full_optimize` accepts only Clifford+T circuits, so `basic_optimization` runs as a second configuration.
This script adds both as extra configurations and sends their output through the audit's unchanged
`observe` step (QCEC, confirmation, tolerance, second opinion). It changes no frozen audit code.

Run it once per PyZX version, each in its own environment, from the repository root:
    python -m spikes.qopt_audit.positive_control.run <out> --cases 100 --max-qubits 10
Running it again on the same <out> finishes only the cases missing from the log (the time cap stops a run early)
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

from spikes.qopt_audit import frozen
from spikes.qopt_audit.bases import load_bases
from spikes.qopt_audit.generate import build, schedule
from spikes.qopt_audit.oracle import observe
from spikes.qopt_audit.run import _qubits
from spikes.qopt_audit.tools import plain_decimals
from spikes.qopt_p0 import verify
from spikes.qopt_p0.harness import _qiskit

KINDS = ["verified", "unverified", "wrong_output", "within_tolerance", "oracle_disagreement", "crash"]


def pyzx_full_optimize(text: str) -> str:
    """The audit's PyZX path with `full_optimize` in place of `full_reduce` plus `extract_circuit`."""
    import pyzx as zx
    circuit = zx.Circuit.from_qasm(plain_decimals(text)).to_basic_gates()
    out = zx.optimize.full_optimize(circuit).to_basic_gates().to_qasm()
    return _qiskit(out, 0, 1)  # the audit's rebase: PyZX emits H and CZ; no optimisation


def pyzx_basic_optimization(text: str) -> str:
    """The stage of `full_optimize` that holds the bug, on its own and on any angles (`full_optimize` itself accepts
    only Clifford+T circuits, which most of the audit's circuits are not)."""
    import pyzx as zx
    circuit = zx.Circuit.from_qasm(plain_decimals(text)).to_basic_gates()
    out = zx.basic_optimization(circuit).to_basic_gates().to_qasm()
    return _qiskit(out, 0, 1)


CONFIGS = {"pyzx-full-optimize": pyzx_full_optimize, "pyzx-basic-optimization": pyzx_basic_optimization}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("out")
    parser.add_argument("--cases", type=int, default=100)
    parser.add_argument("--max-qubits", type=int, default=frozen.DENSE_MAX_QUBITS)
    parser.add_argument("--budget-minutes", type=float, default=50)
    args = parser.parse_args(argv)
    import pyzx
    out = Path(args.out)
    (out / "work").mkdir(parents=True, exist_ok=True)
    bases = load_bases(Path(__file__).parents[1] / "bases")
    log = out / "log.jsonl"
    rows = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()] if log.exists() else []
    done = {(r["index"], r["config"]) for r in rows}  # resume: a rerun only does what the log lacks
    start = time.monotonic()
    try:
        taken = 0
        for index, case in enumerate(schedule(0)):  # the audit's own schedule, in order
            if taken >= args.cases or time.monotonic() - start > args.budget_minutes * 60:
                break
            text = build(case, bases)
            if _qubits(text) > args.max_qubits:  # QCEC cannot decide the larger ones inside the audit's wall
                continue
            taken += 1
            for config, fn in CONFIGS.items():
                if (index, config) in done:
                    continue
                t0 = time.monotonic()
                obs = observe(text, "pyzx", fn, workdir=out / "work")  # tolerance of the audit's pyzx entry
                rows.append({"index": index, "case_kind": case.kind, "case": case.name, "seed": case.seed,
                             "config": config, "pyzx": pyzx.__version__, "kind": obs.kind, "qcec": obs.qcec,
                             "confirmations": obs.confirmations, "second_opinion": obs.second_opinion,
                             "distance": obs.distance, "signature": obs.signature,
                             "seconds": round(time.monotonic() - t0, 3)})
                with log.open("a", encoding="utf-8", newline="\n") as handle:
                    handle.write(json.dumps(rows[-1], sort_keys=True) + "\n")
    finally:
        verify._WORKER.stop()
    print(f"pyzx {pyzx.__version__}: {taken} cases in {(time.monotonic() - start) / 60:.1f} minutes")
    for config in CONFIGS:
        count = Counter(r["kind"] for r in rows if r["config"] == config)
        print(config, {k: count[k] for k in KINDS})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
