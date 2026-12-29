#!/usr/bin/env python3
"""Adversarial second implementation for Erdos problem #360.

Independent of compute_cpsat.py in solver, encoding details and code path:

* Solver: CaDiCaL (via python-sat), a CDCL SAT solver, instead of CP-SAT.
* Encoding A ("dp", all n): a hand-written CNF.  Items are processed in
  DECREASING order n-1, n-2, ..., 1 (the primary code uses increasing
  order).  No complementary-pair constraints, no class-size cap and no
  first-occurrence symmetry breaking are used; the only symmetry break is
  x[1,0].  Exactly-one-colour is encoded with pairwise at-most-one clauses.
  R[c,k,s] = "sum s is forced reachable using colour c among the first k
  processed items", with unit clauses R[c,0,0], -R[c,0,s>0], -R[c,n-1,n]
  and implication clauses exactly as justified in compute_cpsat.py.
* Encoding B ("hyperedge", n <= 80): the literal definition.  Every subset
  S of {1,...,n-1} with sum n is enumerated by recursion, and for every
  colour c the clause OR_{i in S} -x[i,c] forbids S being monochromatic
  in colour c.  No DP variables at all.

For each n in the table produced by the primary computation this script
re-decides r = f(n)-1 (must be UNSAT); the upper bound f(n) <= f is the
table witness, checked literally here.  It writes
results/table_sat.json.  Any disagreement exits nonzero.  Checkpointed
in JSONL like the primary computation; --lo/--hi select a shard.
"""
import argparse
import json
import os
import sys
import time

from pysat.solvers import Cadical195


def check_witness(n, coloring):
    """Literal check: bitset subset sums per colour must avoid n."""
    if len(coloring) != n - 1:
        return False
    for c in sorted(set(coloring)):
        reach = 1  # bit s set iff s is a subset sum
        for i, col in enumerate(coloring, start=1):
            if col == c:
                reach |= reach << i
        if (reach >> n) & 1:
            return False
    return True


def solve_dp_cnf(n, r):
    # variable numbering
    def X(i, c):
        return (i - 1) * r + c + 1

    base = (n - 1) * r

    def R(c, k, s):
        return base + (c * n + k) * (n + 1) + s + 1

    clauses = []
    for i in range(1, n):
        clauses.append([X(i, c) for c in range(r)])
        for c in range(r):
            for d in range(c + 1, r):
                clauses.append([-X(i, c), -X(i, d)])
    clauses.append([X(1, 0)])
    items = list(range(n - 1, 0, -1))  # decreasing order
    for c in range(r):
        clauses.append([R(c, 0, 0)])
        for s in range(1, n + 1):
            clauses.append([-R(c, 0, s)])
        clauses.append([-R(c, n - 1, n)])
        for k, i in enumerate(items, start=1):
            for s in range(n + 1):
                clauses.append([-R(c, k - 1, s), R(c, k, s)])
                if s >= i:
                    clauses.append([-X(i, c), -R(c, k - 1, s - i),
                                    R(c, k, s)])
    return run_cadical(n, r, clauses, X)


def subsets_sum_n(n):
    out = []

    def rec(start, rem, cur):
        if rem == 0:
            if len(cur) >= 2:
                out.append(tuple(cur))
            return
        for i in range(start, min(rem, n - 1) + 1):
            cur.append(i)
            rec(i + 1, rem - i, cur)
            cur.pop()

    rec(1, n, [])
    return out


def solve_hyperedge_cnf(n, r):
    def X(i, c):
        return (i - 1) * r + c + 1

    clauses = []
    for i in range(1, n):
        clauses.append([X(i, c) for c in range(r)])
        for c in range(r):
            for d in range(c + 1, r):
                clauses.append([-X(i, c), -X(i, d)])
    clauses.append([X(1, 0)])
    subs = subsets_sum_n(n)
    for S in subs:
        for c in range(r):
            clauses.append([-X(i, c) for i in S])
    rec = run_cadical(n, r, clauses, X)
    rec["subsets"] = len(subs)
    return rec


def run_cadical(n, r, clauses, X):
    t0 = time.time()
    with Cadical195(bootstrap_with=clauses) as solver:
        sat = solver.solve()
        model = solver.get_model() if sat else None
    dt = time.time() - t0
    witness = None
    if sat:
        pos = {v for v in model if v > 0}
        witness = [next(c for c in range(r) if X(i, c) in pos)
                   for i in range(1, n)]
        assert check_witness(n, witness), (n, r, witness)
    return {"n": n, "r": r, "status": "SAT" if sat else "UNSAT",
            "seconds": round(dt, 3), "witness": witness,
            "clauses": len(clauses), "solver": "cadical195"}


def load_checkpoint(path):
    done = {}
    if os.path.exists(path):
        with open(path) as fh:
            for line in fh:
                if line.strip():
                    rec = json.loads(line)
                    done[(rec["mode"], rec["n"], rec["r"])] = rec
    return done


def append_checkpoint(path, rec):
    with open(path, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", default="results/table.json")
    ap.add_argument("--hyperedge-max", type=int, default=80)
    ap.add_argument("--checkpoint", default="results/checkpoint_sat.jsonl")
    ap.add_argument("--out", default="results/table_sat.json")
    ap.add_argument("--lo", type=int, default=2)
    ap.add_argument("--hi", type=int, default=10**9)
    args = ap.parse_args()

    with open(args.table) as fh:
        table = json.load(fh)
    done = load_checkpoint(args.checkpoint)
    summary = []
    for row in table:
        if not (args.lo <= row["n"] <= args.hi):
            continue
        n, f = row["n"], row["f"]
        if n == 2:
            summary.append({"n": n, "f": f, "dp": "ANALYTIC"})
            continue
        entry = {"n": n, "f": f}
        for mode, solver in (("dp", solve_dp_cnf),
                             ("hyperedge", solve_hyperedge_cnf)):
            if mode == "hyperedge" and n > args.hyperedge_max:
                continue
            # Upper bound f(n) <= f is the literal-checked witness in
            # the table; the adversarial solver re-decides the hard
            # direction, r = f-1 must be UNSAT.
            assert check_witness(n, row["witness"])
            for r, want in ((f - 1, "UNSAT"),):
                rec = done.get((mode, n, r))
                if rec is None:
                    rec = solver(n, r)
                    rec["mode"] = mode
                    append_checkpoint(args.checkpoint, rec)
                    done[(mode, n, r)] = rec
                print(mode, n, "r", r, rec["status"],
                      f"{rec['seconds']}s", flush=True)
                if rec["status"] != want:
                    print("DISAGREEMENT", mode, n, r, rec["status"],
                          "want", want, flush=True)
                    sys.exit(1)
            entry[mode] = "AGREE"
        summary.append(entry)
        tmp = args.out + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(summary, fh, indent=1)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, args.out)
    print("ALL AGREE", len(summary), "values")


if __name__ == "__main__":
    main()
