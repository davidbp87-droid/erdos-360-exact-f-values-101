#!/usr/bin/env python3
"""Merge adversarial SAT shard summaries into results/table_sat.json
and shard checkpoints into results/checkpoint_sat.jsonl."""
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
rows = []
for name in ("table_sat_a.json", "table_sat_b.json"):
    with open(os.path.join(here, "results", name)) as fh:
        rows.extend(json.load(fh))
rows.sort(key=lambda r: r["n"])
assert [r["n"] for r in rows] == list(range(2, rows[-1]["n"] + 1)), rows[-1]
with open(os.path.join(here, "results", "table_sat.json"), "w") as fh:
    json.dump(rows, fh, indent=1)
with open(os.path.join(here, "results", "checkpoint_sat.jsonl"), "w") as out:
    for name in ("checkpoint_sat_a.jsonl", "checkpoint_sat_b.jsonl"):
        with open(os.path.join(here, "results", name)) as fh:
            out.write(fh.read())
print("merged adversarial SAT:", len(rows), "rows, n=2..", rows[-1]["n"])
