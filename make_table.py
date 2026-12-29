#!/usr/bin/env python3
"""Print summary statistics and write results/table.csv from the table."""
import csv
import json
import os
from collections import Counter

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "results", "table.json")) as fh:
    table = json.load(fh)

with open(os.path.join(here, "results", "table.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["n", "f(n)"])
    for row in table:
        w.writerow([row["n"], row["f"]])

counts = Counter(row["f"] for row in table)
print("range n=2..", table[-1]["n"])
print("counts by f:", dict(sorted(counts.items())))
for f in sorted(counts):
    ns = [row["n"] for row in table if row["f"] == f]
    print(f"f={f}: first n={ns[0]}, last n={ns[-1]}, count={len(ns)}")
    print("  n:", ns)
# runs of constant f
runs = []
for row in table:
    if runs and runs[-1][2] == row["f"] and runs[-1][1] == row["n"] - 1:
        runs[-1][1] = row["n"]
    else:
        runs.append([row["n"], row["n"], row["f"]])
print("runs (lo,hi,f):", [tuple(r) for r in runs])
print("sequence:", ",".join(str(row["f"]) for row in table))
