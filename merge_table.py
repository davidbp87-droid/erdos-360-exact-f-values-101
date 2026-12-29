#!/usr/bin/env python3
"""Merge results/table_cpsat.json (n=2..100) and
results/table_extension.json (n=101) into results/table.json."""
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
rows = []
for name in ("table_cpsat.json", "table_extension.json"):
    with open(os.path.join(here, "results", name)) as fh:
        rows.extend(json.load(fh))
rows.sort(key=lambda r: r["n"])
assert [r["n"] for r in rows] == list(range(2, rows[-1]["n"] + 1))
with open(os.path.join(here, "results", "table.json"), "w") as fh:
    json.dump(rows, fh, indent=1)
print("merged", len(rows), "rows, n=2..", rows[-1]["n"])
