# REFLECTION.md

## What worked
- Ablation by flags made it possible to *show* what each CSP technique contributes: forward checking alone is not
  enough on hard puzzles (24/27 solved), MRV fixes variable ordering (27/27, median 99 nodes), and hidden-single
  propagation brings the median to 0 search nodes.
- Soundness tests turned the logic rules from "looks right" into "never contradicts the true solution" (0 wrong hints
  over 1,516 hints on 27 puzzles).
- A* with Manhattan distance gave the same optimal cost as BFS with ~60x fewer expansions on hard 8-puzzles
  (786 vs 49,472 on average).

## Findings that surprised us
- AC-3 on pairwise `!=` constraints gave almost no benefit over MRV + forward checking (median 89 vs 99 nodes).
  The hidden-single rule, which is a non-binary reasoning step, is what makes propagation powerful.
- MRV only helped once single-digit domains were handled correctly (bug D6).
- Greedy best-first is very fast but found an optimal solution in only 1/10 hard instances.
- The logic grade is not the same as search difficulty: two of the three puzzles graded "medium" (needing pairs/pointing)
  hit the naive baseline's 300,000-node limit, while all five puzzles graded "hard" (rules alone get stuck) were solved
  by the naive baseline within its limit. The grade measures *rule* difficulty, not branching.

## Limitations
- Sudoku 9x9 only (no 16x16, no variants); the 8-puzzle only (no 15-puzzle).
- Only four inference rules; advanced human techniques (X-wing, chains) are not implemented, so some puzzles
  fall back to search for hints.
- Benchmark set is modest (27 Sudoku, 30 8-puzzles); naive baseline runs are capped (300,000 nodes / 5 s), so its true
  cost on 17-clue puzzles is under-reported. Timing is single-machine and Python-level.
- OR-Tools is a black box; its branch counts are not comparable to our node counts.
- The hint agent's CSP look-ahead reveals a digit but cannot explain *why* in human terms.

## Lessons learned
- Run the code early: the forward-checking bug showed up only because a result looked wrong.
- Keep the baseline honest and the limits visible, otherwise comparisons mislead.
- AI-generated code needs the same review and tests as any other code; weak AI-written tests are worse than none.

## Future work
- More rules (X-wing, swordfish) and a graded "explanation depth" setting for hints.
- Larger grids and Killer Sudoku / KenKen as extra CSPs; IDA* and pattern databases for the 15-puzzle.
- Optional simple GUI (Streamlit) on top of the same library.
- Expand the benchmark to hundreds of puzzles and report confidence intervals for runtime.
