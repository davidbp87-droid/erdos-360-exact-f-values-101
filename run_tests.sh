#!/bin/sh
# Clean-copy tests: literal verification of the published table and
# witnesses (stdlib only), plus a small independent recomputation with
# both solvers if the dependencies are installed.
set -e
cd "$(dirname "$0")"
python3 verify.py
if python3 -c "import ortools, pysat" 2>/dev/null; then
  echo "dependencies found: recomputing n=2..30 with both solvers"
  tmp=$(mktemp -d)
  nice -n 10 python3 compute_cpsat.py --lo 2 --hi 30 --workers 2 \
    --time-limit 120 --checkpoint "$tmp/ckpt_cpsat.jsonl" \
    --out "$tmp/table_cpsat.json" > "$tmp/cpsat.log"
  nice -n 10 python3 compute_sat.py --table "$tmp/table_cpsat.json" \
    --hyperedge-max 30 --checkpoint "$tmp/ckpt_sat.jsonl" \
    --out "$tmp/table_sat.json" > "$tmp/sat.log"
  python3 - "$tmp/table_cpsat.json" <<'PY'
import json, sys
with open(sys.argv[1]) as fh:
    small = json.load(fh)
with open("results/table.json") as fh:
    full = json.load(fh)
assert [r["f"] for r in small] == [r["f"] for r in full[:len(small)]]
print("small recomputation agrees with published table")
PY
  rm -rf "$tmp"
else
  echo "ortools/python-sat not installed: skipping recomputation" \
       "(pip install -r requirements.txt to enable)"
fi
echo "ALL TESTS PASS"
