#!/usr/bin/env python3
"""Primary exact computation for Erdos problem #360.

For each n, f(n) is the least r such that {1,...,n-1} can be coloured
with r colours with no monochromatic subset of distinct elements summing
to n.  For every n we compute, with OR-Tools CP-SAT, the adjacent pair

    r = f(n)-1 : INFEASIBLE
    r = f(n)   : OPTIMAL/FEASIBLE, with an explicit colouring witness

(monotonicity in r then gives exactness: fewer colours would also be an
(f(n)-1)-colouring with unused colours, and f(n) colours suffice).

Encoding (stage DP).  x[i,c] = 1 iff integer i has colour c.
R[c,k,s] is forced true whenever s is a subset sum of colour-c elements
among {1,...,k}:  R[c,0,0]=1, R[c,k,s] >= R[c,k-1,s], and
x[k,c] & R[c,k-1,s-k] -> R[c,k,s].  We impose R[c,n-1,n]=0.
If a monochromatic subset summed to n, induction on its largest element
would force R[c,n-1,n]=1, contradiction.  Conversely, if a colouring has
no monochromatic subset summing to n, setting R to the exact reachable
subset sums satisfies every clause.  The stage index k is what enforces
distinctness of the summands.

Redundant constraints (valid, only for speed): complementary pairs
{i,n-i} get different colours; each colour class has at most one element
from each complementary pair (plus n/2 when n is even); colour symmetry
is broken by x[1,0]=1 and first-occurrence ordering.

Checkpointing: every decisive (n,r) result is appended to a JSONL file
and fsynced before moving on; rerunning resumes from it.  UNKNOWN
(time-limit) results are recorded but retried on resume.
"""
import argparse
import json
import os
import sys
import time

from ortools.sat.python import cp_model


def solve_one(n, r, time_limit, workers, seed=360):
    m = cp_model.CpModel()
    x = {(i, c): m.NewBoolVar(f"x_{i}_{c}")
         for i in range(1, n) for c in range(r)}
    for i in range(1, n):
        m.Add(sum(x[i, c] for c in range(r)) == 1)
    if n > 1:
        m.Add(x[1, 0] == 1)
    for c in range(1, r):
        m.Add(x[1, c] == 0)
        for i in range(2, n):
            m.Add(x[i, c] <= sum(x[j, c - 1] for j in range(1, i)))
    for i in range(1, n):
        j = n - i
        if i < j:
            for c in range(r):
                m.Add(x[i, c] + x[j, c] <= 1)
    cap = (n - 1) // 2 + (1 if n % 2 == 0 else 0)
    for c in range(r):
        m.Add(sum(x[i, c] for i in range(1, n)) <= cap)
    R = {}
    for c in range(r):
        for k in range(n):
            for s in range(n + 1):
                R[c, k, s] = m.NewBoolVar(f"R_{c}_{k}_{s}")
        m.Add(R[c, 0, 0] == 1)
        for s in range(1, n + 1):
            m.Add(R[c, 0, s] == 0)
        m.Add(R[c, n - 1, n] == 0)
        for k in range(1, n):
            i = k
            for s in range(n + 1):
                m.AddImplication(R[c, k - 1, s], R[c, k, s])
                if s >= i:
                    m.AddBoolOr([x[i, c].Not(), R[c, k - 1, s - i].Not(),
                                 R[c, k, s]])
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = workers
    solver.parameters.random_seed = seed
    t0 = time.time()
    st = solver.Solve(m)
    dt = time.time() - t0
    name = solver.StatusName(st)
    witness = None
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        witness = [next(c for c in range(r) if solver.Value(x[i, c]))
                   for i in range(1, n)]
    return {"n": n, "r": r, "status": name, "seconds": round(dt, 3),
            "witness": witness, "solver": "ortools-cpsat",
            "workers": workers, "seed": seed}


def load_checkpoint(path):
    done = {}
    if os.path.exists(path):
        with open(path) as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if rec["status"] in ("OPTIMAL", "FEASIBLE", "INFEASIBLE"):
                    done[(rec["n"], rec["r"])] = rec
    return done


def append_checkpoint(path, rec):
    with open(path, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lo", type=int, default=2)
    ap.add_argument("--hi", type=int, default=150)
    ap.add_argument("--time-limit", type=float, default=600.0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--checkpoint",
                    default="results/checkpoint_cpsat.jsonl")
    ap.add_argument("--out", default="results/table_cpsat.json")
    args = ap.parse_args()

    done = load_checkpoint(args.checkpoint)
    table = {}
    for n in range(args.lo, args.hi + 1):
        if n == 2:
            # {1}: one colour, no subset sums to 2; zero colours impossible
            # because the set is nonempty.  Recorded analytically.
            table[n] = {"n": n, "f": 1, "witness": [0],
                        "below_status": "ANALYTIC", "at_status": "ANALYTIC"}
            print(n, "f=1 analytic", flush=True)
            continue
        f = None
        below = None
        for r in range(1, 10):
            rec = done.get((n, r))
            if rec is None:
                rec = solve_one(n, r, args.time_limit, args.workers)
                append_checkpoint(args.checkpoint, rec)
                if rec["status"] in ("OPTIMAL", "FEASIBLE", "INFEASIBLE"):
                    done[(n, r)] = rec
            print(n, "r", r, rec["status"], f"{rec['seconds']}s",
                  flush=True)
            if rec["status"] in ("OPTIMAL", "FEASIBLE"):
                f = r
                table[n] = {"n": n, "f": f, "witness": rec["witness"],
                            "below_status": below, "at_status": rec["status"]}
                break
            if rec["status"] == "INFEASIBLE":
                below = rec["status"]
                continue
            print("UNKNOWN at", n, r, "- stopping; rerun to resume",
                  flush=True)
            sys.exit(2)
        if f is None:
            print("no f found for", n, flush=True)
            sys.exit(3)
        # atomic snapshot of the table so far
        tmp = args.out + ".tmp"
        with open(tmp, "w") as fh:
            json.dump([table[k] for k in sorted(table)], fh, indent=1)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, args.out)
    print("DONE", args.lo, args.hi,
          "f:", [table[n]["f"] for n in range(args.lo, args.hi + 1)])


if __name__ == "__main__":
    main()
