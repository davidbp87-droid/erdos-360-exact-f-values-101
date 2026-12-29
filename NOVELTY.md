# Novelty audit (2026-12-29, before computing and repeated before publishing)

## What is known

Erdos problem #360 asks how fast f(n) grows, where f(n) is the least
number of classes in a partition of {1,...,n-1} with no class containing
distinct elements summing to n. The asymptotic question is solved:
Alon-Erdos (1996) proved f(n) = n^{1/3+o(1)} with explicit logarithmic
factors; Vu (2007) improved the lower bound; Conlon-Fox-Pham (2021,
arXiv:2104.14766, Theorem 1.5) determined the order of growth up to a
multiplicative constant,
f(n) ~ n^{1/3} (n/phi(n)) / ((log n)^{1/3} (log log n)^{2/3}).
This package claims nothing about the asymptotics and does not reprove
any of those results. It computes exact finite values f(n) with explicit
colouring witnesses and solver infeasibility certificates at f(n)-1
colours. No prize is attached to #360 in the sources consulted.

## Searches performed 2026-12-29 (before computing)

- erdosproblems.com/360 (via search index): statement and the
  Alon-Erdos / Vu / Conlon-Fox-Pham references only; no finite table.
- Erdős Problem a Day, problem #360 page: status SOLVED (asymptotic,
  database updated 2025-08-31), formal statement, Conlon-Fox-Pham
  formula; no exact finite values and no reader submission with a finite
  table located (site search for submissions on #360 returned only the
  problem page and unrelated problems).
- OEIS: searches for the defining phrases
  (site:oeis.org "monochromatic" "subset sum" coloring;
  site:oeis.org "Alon" "Erdos" "subset sums" colors;
  "least number of classes" partition subset sum monochromatic;
  the initial terms 1,2,2,2,2,2,2,2,2,2,3,3,3 with "monochromatic subset
  sum") returned no OEIS sequence for f(n). GAP: because no sequence was
  identified, there was no b-file or Links section to inspect; if a
  sequence exists under different terminology, this audit would miss it.
- Zenodo: site searches for "Erdos 360" / "Erdős 360" and for
  "monochromatic subset" f(n) colouring returned records for other
  problems (#36, #60, #357, #361, #366, #564, #1183) and none for #360.
- DataCite: search for "Erdos 360" monochromatic returned no dataset
  record for this problem.
- teorth/erdosproblems tracker: the repository and the Erdős Problem a
  Day board (regenerated from the community database, 2026-12-28) list
  #360 as SOLVED (asymptotic). GAP: the individual tracker row for #360
  (including any OEIS link column) was not directly inspected.
- GitHub: search for "erdos-360" colouring/subset returned no repository
  computing exact values (only #361 repositories and problem pages).
- Own repositories: `gh repo list davidbp87-droid` (534 repositories on
  2026-12-29) contains no erdos-360-* repository, so this does not
  duplicate earlier work in this series.

## Conclusion of the audit

No published table of exact values f(n), and no OEIS sequence for f(n),
was located. A negative search is not a proof of priority: the finite
values may exist in a source these searches did not reach (in particular
an OEIS sequence under different terminology, the uninspected teorth row,
or unindexed December 2026 claims). The claim is therefore phrased as
"exact values computed and verified here; no earlier table located in
the audit above", and will be withdrawn or downgraded to an independent
confirmation if an earlier table is pointed out.

## Repeat audit before publishing (2026-12-29)

Repeated the #360 exact-values, Zenodo and OEIS searches above before
publishing: still only the asymptotic literature (Alon-Erdos, Vu,
Conlon-Fox-Pham), the Erdős Problem a Day SOLVED page, and #361
material; no exact finite table, OEIS sequence or Zenodo record for
#360 located.  Own repositories re-listed: 535, still no erdos-360-*.
