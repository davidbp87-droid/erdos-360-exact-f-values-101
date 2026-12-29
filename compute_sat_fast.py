#!/usr/bin/env python3
"""Exact f(n) for a range of n via CaDiCaL with a strengthened CNF.

Same stage-DP idea as compute_sat.py encoding A, plus valid redundant
clauses that only speed up the solver:
  * complementary pairs {i, n-i} have different colours;
  * no triple a<b<c with a+b+c=n is monochromatic;
  * each colour class has at most one element from each complementary
    pair (plus n/2 when n is even): a sequential-counter cardinality
    constraint;
  * symmetry breaking x[1,0], x[n-1,1] (n-1 cannot share colour 0 with 1,
    and the remaining colours may be permuted) and first-occurrence
    ordering of colours.
Items are processed in decreasing order.  For each n the adjacent pair
r=f(n)-1 UNSAT / r=f(n) SAT (with literal-checked witness) is computed;
monotonicity in r gives exactness.  Checkpointed in JSONL (append+fsync).
"""
import argparse
import json
import os
import sys
import time

from pysat.card import CardEnc, EncType
from pysat.solvers import Cadical195


def check_witness(n, coloring):
    if len(coloring) != n - 1:
        return False
    for c in sorted(set(coloring)):
        reach = 1
        for i, col in enumerate(coloring, start=1):
            if col == c:
                reach |= reach << i
        if (reach >> n) & 1:
            return False
    return True


def solve_one(n, r):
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
    if r > 1:
        clauses.append([X(n - 1, 1)])
    for c in range(1, r):
        clauses.append([-X(1, c)])
        for i in range(2, n):
            clauses.append([-X(i, c)] + [X(j, c - 1) for j in range(1, i)])
    for i in range(1, n):
        j = n - i
        if i < j:
            for c in range(r):
                clauses.append([-X(i, c), -X(j, c)])
    for a in range(1, n):
        for b in range(a + 1, n):
            c3 = n - a - b
            if c3 > b:
                for col in range(r):
                    clauses.append([-X(a, col), -X(b, col), -X(c3, col)])
    top = base + r * n * (n + 1)
    cap = (n - 1) // 2 + (1 if n % 2 == 0 else 0)
    for c in range(r):
        enc = CardEnc.atmost(lits=[X(i, c) for i in range(1, n)],
                             bound=cap, top_id=top,
                             encoding=EncType.seqcounter)
        clauses.extend(enc.clauses)
        top = max([top] + [abs(l) for cl in enc.clauses for l in cl])
    items = list(range(n - 1, 0, -1))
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
        assert check_witness(n, witness), (n, r)
    return {"n": n, "r": r, "status": "SAT" if sat else "UNSAT",
            "seconds": round(dt, 3), "witness": witness,
            "clauses": len(clauses), "solver": "cadical195-fast"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lo", type=int, required=True)
    ap.add_argument("--hi", type=int, required=True)
    ap.add_argument("--checkpoint",
                    default="results/checkpoint_sat_fast.jsonl")
    ap.add_argument("--out", default="results/table_sat_fast.json")
    args = ap.parse_args()
    done = {}
    if os.path.exists(args.checkpoint):
        with open(args.checkpoint) as fh:
            for line in fh:
                if line.strip():
                    rec = json.loads(line)
                    done[(rec["n"], rec["r"])] = rec
    table = []
    for n in range(args.lo, args.hi + 1):
        below = None
        for r in range(2, 10):
            rec = done.get((n, r))
            if rec is None:
                rec = solve_one(n, r)
                with open(args.checkpoint, "a") as fh:
                    fh.write(json.dumps(rec) + "\n")
                    fh.flush()
                    os.fsync(fh.fileno())
                done[(n, r)] = rec
            print(n, "r", r, rec["status"], f"{rec['seconds']}s",
                  flush=True)
            if rec["status"] == "SAT":
                table.append({"n": n, "f": r, "witness": rec["witness"],
                              "below_status": below,
                              "at_status": "SAT"})
                break
            below = rec["status"]
        else:
            sys.exit(3)
        tmp = args.out + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(table, fh, indent=1)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, args.out)
    print("DONE", args.lo, args.hi, [row["f"] for row in table])


if __name__ == "__main__":
    main()
