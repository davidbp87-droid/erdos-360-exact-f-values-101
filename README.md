# Erdős problem #360: exact values of f(n) for n = 2..101

**Bottom line: finite partial result.** The asymptotic question in
Erdős problem #360 was already solved by Conlon–Fox–Pham (2021); this
package does not touch it, is not a complete solution of anything new,
and carries no prize eligibility. It computes the exact finite values
of the colouring number f(n) defined below for every n from 2 to 101,
with an explicit witness colouring for each n and a solver
infeasibility result at f(n) − 1 colours, cross-checked by a second,
independent implementation. No earlier table of exact values was
located in the novelty audit in `NOVELTY.md` (2026-12-29); a negative
search is not a proof of priority.

## Problem

Let f(n) be minimal such that {1, …, n−1} can be partitioned into f(n)
classes so that n cannot be expressed as a sum of distinct elements
from the same class. How fast does f(n) grow?
(erdosproblems.com/360; Erdős–Graham.)

Known: Alon–Erdős (1996) f(n) = n^{1/3+o(1)}; Vu (2007) improved lower
bound; Conlon–Fox–Pham (2021, arXiv:2104.14766) determined the order of
growth up to a multiplicative constant:
f(n) ≍ n^{1/3} (n/φ(n)) / ((log n)^{1/3} (log log n)^{2/3}).
The factor n/φ(n) makes f irregular: highly composite n need more
colours than nearby primes, which the table below shows concretely.

## Result

Exactly:

- f(2) = 1
- f(n) = 2 for 3 <= n <= 11
- f(n) = 3 for 12 <= n <= 41, and f(43) = f(47) = 3
- f(n) = 4 for n = 42, 44, 45, 46 and every 48 <= n <= 101

So the first n needing 4 colours is n = 42, the last n needing only
3 colours in this range is the prime n = 47, and no n <= 101 needs
5 colours.  The full sequence for n = 2..101 is in
`results/table.csv`; witness colourings for every n are in
`results/table.json` (colour of each integer 1..n-1, colours
0..f(n)-1).


## Method

Primary computation (`compute_cpsat.py`, OR-Tools CP-SAT): for each n,
decide r-colourability for increasing r until feasible; exactness is the
adjacent pair INFEASIBLE at r = f(n)−1, feasible with witness at
r = f(n) (monotonicity in r covers all smaller r). The encoding is a
stage DP: x[i,c] = colour of i; R[c,k,s] is forced true whenever s is a
subset sum of colour-c elements among {1,…,k} (carry clause plus
x[k,c] ∧ R[c,k−1,s−k] → R[c,k,s]); R[c,n−1,n] = 0 is imposed. The stage
index enforces distinct summands. If a monochromatic subset summed to
n, induction would force R[c,n−1,n] = 1; conversely exact reachable-sum
sets satisfy all clauses for any valid colouring. Valid redundant
constraints (complementary pairs differ, class-size cap from pairing,
first-occurrence symmetry breaking) are used only for speed. Every
decisive (n, r) result is checkpointed to
`results/checkpoint_cpsat.jsonl` (append + fsync; reruns resume).

For n = 101 (`compute_extension.py`) the 4-colour witness is from
CP-SAT and the 3-colour infeasibility from a strengthened CaDiCaL
encoding (`compute_sat_fast.py`: same stage DP plus complementary-pair,
triple and class-size-cap clauses and stronger symmetry breaking).

Adversarial second implementation (`compute_sat.py`, CaDiCaL via
python-sat): independent solver and code. Encoding A is a hand-written
CNF with items processed in decreasing order, no redundant constraints
and no symmetry breaking beyond x[1,0]; it re-decides r = f(n)−1 (must
be UNSAT) for every n, the upper bound being the literal-checked
witness. Encoding B, for n ≤ 80, is the literal definition: every
subset of {1,…,n−1} summing to n is enumerated and forbidden to be
monochromatic by one clause per colour, again re-deciding r = f(n)−1.
Both must agree with the primary table on every n
(`results/table_sat.json`, merged from two checkpointed shards).

Literal verification (`verify.py`, standard library only): every
witness is checked by bitset subset-sum DP per colour; the table must
be contiguous, use exactly f colours, and record the adjacent solver
statuses. Negative controls (recolouring n−1 to the colour of 1, which
creates the monochromatic subset {1, n−1}; corrupting an f value;
truncating a witness) must all be rejected.

## Reproduce

```
pip install -r requirements.txt
nice -n 10 python3 compute_cpsat.py --lo 2 --hi 100 --workers 2
nice -n 10 python3 compute_extension.py --lo 101 --hi 101 --workers 2
python3 merge_table.py && python3 make_table.py
nice -n 10 python3 compute_sat.py --lo 2 --hi 65 \
  --checkpoint results/checkpoint_sat_a.jsonl --out results/table_sat_a.json
nice -n 10 python3 compute_sat.py --lo 66 --hi 101 \
  --checkpoint results/checkpoint_sat_b.jsonl --out results/table_sat_b.json
python3 merge_sat.py
./run_tests.sh        # literal verification + small recomputation
sha256sum -c SHA256SUMS
```

`run_tests.sh` also passes without the dependencies (literal
verification only) and says so.

## Authorship and disclosure

Signed: David Balsa <davidbp87@gmail.com>. Consent: yes. This work was
produced by Muse (Meta) Spark 1.3, an AI system, at David's request and
with his authorisation; David did not personally check the computation.
No peer review. Solver infeasibility results are only as trustworthy as
the encodings (justified above) and the two independent solvers agreeing
on every value.
