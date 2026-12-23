"""Regenerates the seeded reading order of the post-freeze sample (`draw_position` in rows.csv).

The call, as run on 2026-12-07 before any paper was read:
    random.Random(20261207).sample(IN, len(IN))
IN is the pool as it stood at the draw: the 19 works that met the inclusion rule, other than Quarl (frame index 14,
already labelled), plus frame index 30, which screening later moved to borderline (see screened.csv).
Run from this folder: python draw.py
"""
import csv
import random
from pathlib import Path

IN = [5, 17, 20, 21, 22, 25, 30, 31, 32, 42, 44, 55, 61, 70, 81, 103, 126, 130, 145, 180]
order = random.Random(20261207).sample(IN, len(IN))
print("order:", order)

with open(Path(__file__).with_name("rows.csv"), encoding="utf-8", newline="") as f:
    rows = [r for r in csv.DictReader(f) if r["list"].startswith("frame")]
clear = sorted(int(r["frame_index"]) for r in rows if r["id"] != "arXiv:2307.10120")
drawn = [int(r["frame_index"]) for r in sorted((r for r in rows if r["draw_position"]), key=lambda r: int(r["draw_position"]))]
print("pool is the 19 clear works plus index 30:", sorted(clear + [30]) == IN)
print(f"the {len(drawn)} recorded draw positions match the order:", order[:len(drawn)] == drawn)
