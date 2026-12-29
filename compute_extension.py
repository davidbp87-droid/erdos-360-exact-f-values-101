#!/usr/bin/env python3
"""Exact f(n) for n=101..120: SAT-fast UNSAT below, CP-SAT witness at f.

For each n: first ask CP-SAT for a 4-colouring witness (fast in
practice).  If one exists, ask the strengthened CaDiCaL encoding
(compute_sat_fast) to prove 3 colours impossible; then f(n)=4.
If CP-SAT proves 4 colours infeasible, ask CaDiCaL to confirm
4-colour UNSAT and CP-SAT for a 5-colouring witness; then f(n)=5.
Witnesses are literal-checked.  Checkpointed in JSONL (append+fsync);
the resulting table rows are written to results/table_extension.json
in the same format as results/table_cpsat.json, with below_status
"UNSAT(sat-fast)" and at_status "OPTIMAL(cpsat)".
"""
import argparse
import json
import os
import sys

from compute_cpsat import solve_one as cpsat_solve
from compute_sat_fast import check_witness, solve_one as sat_solve


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lo", type=int, default=101)
    ap.add_argument("--hi", type=int, default=120)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--checkpoint",
                    default="results/checkpoint_extension.jsonl")
    ap.add_argument("--out", default="results/table_extension.json")
    args = ap.parse_args()

    done = {}
    if os.path.exists(args.checkpoint):
        with open(args.checkpoint) as fh:
            for line in fh:
                if line.strip():
                    rec = json.loads(line)
                    done[(rec["method"], rec["n"], rec["r"])] = rec

    def get(method, n, r):
        rec = done.get((method, n, r))
        if rec is None:
            if method == "cpsat":
                rec = cpsat_solve(n, r, 900, args.workers)
            else:
                rec = sat_solve(n, r)
            rec = dict(rec)
            rec["method"] = method
            with open(args.checkpoint, "a") as fh:
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
            done[(method, n, r)] = rec
        print(method, n, "r", r, rec["status"], f"{rec['seconds']}s",
              flush=True)
        return rec

    table = []
    for n in range(args.lo, args.hi + 1):
        rec4 = get("cpsat", n, 4)
        if rec4["status"] in ("OPTIMAL", "FEASIBLE"):
            assert check_witness(n, rec4["witness"])
            rec3 = get("sat-fast", n, 3)
            assert rec3["status"] == "UNSAT", (n, rec3)
            table.append({"n": n, "f": 4, "witness": rec4["witness"],
                          "below_status": "UNSAT(sat-fast)",
                          "at_status": "OPTIMAL(cpsat)"})
        elif rec4["status"] == "INFEASIBLE":
            rec4s = get("sat-fast", n, 4)
            assert rec4s["status"] == "UNSAT", (n, rec4s)
            rec5 = get("cpsat", n, 5)
            assert rec5["status"] in ("OPTIMAL", "FEASIBLE"), (n, rec5)
            assert check_witness(n, rec5["witness"])
            table.append({"n": n, "f": 5, "witness": rec5["witness"],
                          "below_status": "UNSAT(sat-fast+cpsat)",
                          "at_status": "OPTIMAL(cpsat)"})
        else:
            print("UNKNOWN", n, rec4["status"], flush=True)
            sys.exit(2)
        tmp = args.out + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(table, fh, indent=1)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, args.out)
    print("DONE", [row["f"] for row in table])


if __name__ == "__main__":
    main()
