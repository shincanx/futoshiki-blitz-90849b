# Hidden Singles, Largest First

![make.fun](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)
![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/shincanx/futoshiki-blitz-90849b/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/shincanx/futoshiki-blitz-90849b/reward.svg)

Entry for the [make.fun bounty](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989): solve batches of Futoshiki puzzles as fast as possible.

`main.py` (Python 3.13, standard library only) reads the batch from
`$MAKEFUN_INPUT_DIR` (fallback `/input`) and writes solved grids to
`$MAKEFUN_OUTPUT_DIR` (fallback `/output`).

Solver design:

- Bitmask domains per cell, seeded by givens and by longest-inequality-chain
  bounds (a cell with d smaller ancestors and h larger descendants only
  holds values d+1 .. N-h).
- Queue-driven propagation: a singleton leaves its row and column, and each
  inequality trims both cells' bounds (arc consistency through empty cells).
  Only new singletons or moved bounds re-enter the queue.
- Hidden singles: per row/column and value, candidate counts plus position
  sums name the sole remaining cell the moment a count drops to one.
- Branching on the most constrained cell (MRV, inequality-degree tiebreak),
  largest value first, which measured fewer backtracks on the practice and
  edge batches than smallest-first.

Local timings (in-process, median): practice batch (31 puzzles) about
9.9 ms, edge batch about 2.1 ms, a generated 32x8x8 stress batch about
20 ms; all public examples match the reference outputs exactly.
