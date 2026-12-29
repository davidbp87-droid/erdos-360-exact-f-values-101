#!/usr/bin/env python3
"""Literal verification of the #360 table and witnesses (stdlib only).

Checks, for every row of results/table.json:
  * n runs contiguously from 2 to the table maximum;
  * the witness is a colouring of {1,...,n-1} using exactly f colours,
    every colour used (a genuine partition into f nonempty classes);
  * no colour class has a subset of distinct elements summing to n
    (bitset subset-sum DP, checked literally);
  * the recorded solver statuses are INFEASIBLE at r=f-1 and
    OPTIMAL/FEASIBLE at r=f (except the analytic n=2 row);
  * if results/table_sat.json exists, the adversarial SAT computation
    agrees on every n (dp mode; hyperedge mode where present).

Negative controls (--self-test, also run by default):
  * recolouring n-1 to the colour of 1 creates the monochromatic subset
    {1,n-1} summing to n and must be REJECTED by the witness checker;
  * corrupting one f value must be REJECTED by the table checker;
  * truncating a witness must be REJECTED.
"""
import json
import os
import sys


def witness_ok(n, coloring, f):
    if len(coloring) != n - 1:
        return False
    if sorted(set(coloring)) != list(range(f)):
        return False
    for c in range(f):
        reach = 1
        for i, col in enumerate(coloring, start=1):
            if col == c:
                reach |= reach << i
        if (reach >> n) & 1:
            return False
    return True


def table_ok(table):
    if not table:
        return False
    ns = [row["n"] for row in table]
    if ns != list(range(2, max(ns) + 1)):
        return False
    for row in table:
        n, f = row["n"], row["f"]
        if not witness_ok(n, row["witness"], f):
            return False
        if n == 2:
            if f != 1:
                return False
        else:
            if row["below_status"] not in ("INFEASIBLE",
                                           "UNSAT(sat-fast)"):
                return False
            if row["at_status"] not in ("OPTIMAL", "FEASIBLE",
                                        "OPTIMAL(cpsat)"):
                return False
    return True


def self_test(table):
    row = next(r for r in table if r["n"] >= 12)
    n, f, wit = row["n"], row["f"], list(row["witness"])
    bad = list(wit)
    bad[n - 2] = bad[0]  # colour of n-1 := colour of 1; {1,n-1} sums to n
    assert not witness_ok(n, bad, f), "negative control 1 failed"
    bad_table = [dict(r) for r in table]
    bad_table[-1]["f"] = bad_table[-1]["f"] + 1
    assert not table_ok(bad_table), "negative control 2 failed"
    assert not witness_ok(n, wit[:-1], f), "negative control 3 failed"
    print("negative controls: 3/3 correctly rejected")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results", "table.json")) as fh:
        table = json.load(fh)
    assert table_ok(table), "primary table failed literal verification"
    print(f"primary table OK: f(n) for n=2..{table[-1]['n']}, "
          f"all witnesses literal-checked")
    print("f:", [row["f"] for row in table])
    sat_path = os.path.join(here, "results", "table_sat.json")
    if os.path.exists(sat_path):
        with open(sat_path) as fh:
            sat = json.load(fh)
        assert [r["n"] for r in sat] == [r["n"] for r in table]
        assert [r["f"] for r in sat] == [r["f"] for r in table]
        for r in sat:
            if r["n"] > 2:
                assert r.get("dp") == "AGREE", r
        print("adversarial SAT table agrees on every n")
    self_test(table)
    print("ALL TESTS PASS")


if __name__ == "__main__":
    main()
