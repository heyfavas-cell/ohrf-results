"""Dense check of the outputs QCEC left undecided: rebuild each unverified case and compute the audit's phase distance.

    python -m spikes.qopt_audit.positive_control.dense_check <out> <result.json>

`run` records no distance for an output QCEC could not decide, so this re-runs `basic_optimization` on those cases
(deterministic) and measures the output against the input with the audit's own `phase_distance` (at most 10 qubits).
A distance at or below the audit's PyZX tolerance times the gate count means the output is equivalent to rounding.
"""
from __future__ import annotations

import argparse
import json
from itertools import islice
from pathlib import Path

from spikes.qopt_audit import frozen
from spikes.qopt_audit.bases import load_bases
from spikes.qopt_audit.generate import build, schedule
from spikes.qopt_audit.oracle import _distance
from spikes.qopt_audit.positive_control.run import CONFIGS
from spikes.qopt_audit.reduce import gate_count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("out")
    parser.add_argument("result")
    args = parser.parse_args(argv)
    import pyzx
    rows = [json.loads(l) for l in (Path(args.out) / "log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    want = sorted({r["index"] for r in rows if r["kind"] == "unverified"})
    cases = list(islice(schedule(0), max(want) + 1))
    bases = load_bases(Path(__file__).parents[1] / "bases")
    result = []
    for r in (r for r in rows if r["kind"] == "unverified"):
        text = build(cases[r["index"]], bases)
        distance = _distance(text, CONFIGS[r["config"]](text))
        limit = gate_count(text) * frozen.TOLERANCE["pyzx"]
        result.append({"index": r["index"], "config": r["config"], "distance": distance, "limit": limit,
                       "equivalent_to_rounding": distance is not None and distance <= limit})
    Path(args.result).write_text(json.dumps({"pyzx": pyzx.__version__, "checked": result}, indent=1) + "\n",
                                 encoding="utf-8", newline="\n")
    print(f"pyzx {pyzx.__version__}: {len(result)} unverified outputs, "
          f"{sum(x['equivalent_to_rounding'] for x in result)} equivalent to rounding, "
          f"max distance {max(x['distance'] for x in result):.3g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
