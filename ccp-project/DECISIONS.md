# DECISIONS.md

Each entry: decision, why, alternatives considered, trade-offs.

## D1. Two puzzle families (Sudoku + 8-puzzle)
- **Why:** the brief says "Sudoku or comparable puzzles" and requires three distinct course topics. Sudoku carries
  CSP + logic + the agent; the 8-puzzle carries uninformed/informed search, which Sudoku does not naturally need.
- **Alternatives:** Sudoku only (would make "search" just backtracking variants, which the brief says does not count
  as separate topics); N-Queens/KenKen (more code, less new insight).
- **Trade-off:** two domains mean two benchmarks, but each topic has a real, separate component.

## D2. Domains as bitmasks
- **Why:** removing a digit, counting candidates and copying state per search node become single integer operations;
  copying 81 ints per node makes backtracking trivial (no undo logic).
- **Alternatives:** sets/dicts per cell (clearer, ~5-10x slower in Python); NumPy arrays (overhead for tiny arrays).
- **Trade-off:** less readable; mitigated by `digits_of`, `popcount` helpers and comments.

## D3. One configurable CSP class instead of separate solvers
- **Why:** flags `mrv`, `ac3`, `propagate` turn techniques on one at a time, giving a proper ablation
  (`csp-fc` -> `csp-mrv-fc` -> `csp-ac3-mrv-fc` -> `csp-propagation`).
- **Alternatives:** one file per solver (duplicated code, unfair comparisons).
- **Trade-off:** a few `if self.flag` branches inside hot loops.

## D4. Naive baseline kept deliberately naive, with limits
- Row-major order, digits 1..9, consistency check at assignment only. Limit: 300,000 nodes or 5 s in the benchmark
  so the suite finishes; limit hits are reported as unsolved, never hidden.
- **Alternative:** no limit (benchmark could run for hours on 17-clue puzzles).

## D5. "Node" definition
- A node is one value assignment tried by the search. Forced moves found by propagation are free, which is exactly
  the benefit being measured. CP-SAT reports `NumBranches`; it is shown for reference only, not as an equal comparison.

## D6. Bug found and fixed during development (forward-checking mode)
- A cell whose domain shrank to one digit was treated as "assigned" even though the digit had not been removed from
  its peers. Fix: a single-digit cell counts as unassigned until no peer still contains that digit. Plus a defensive
  `is_solved` self-check before any result is returned.

## D7. Four inference rules, not more
- Naked single, hidden single, pointing pair, naked pair: all sound, all easily explained in one sentence.
  Stronger techniques (X-wing, chains) would raise coverage but make every explanation harder to defend in a viva.
  Puzzles the rules cannot finish are graded "hard" and handled by CSP look-ahead.

## D8. Hint agent order: consistency -> logic -> search
- Simplest sufficient reasoning first, because a learner benefits more from "hidden single in row 4" than from
  "search says 7". Search results are labelled as search-derived. Eliminations are kept in a `State` between steps.

## D9. Benchmark data
- 24 generated puzzles (fixed seeds, uniqueness verified with the CSP solution counter) + 3 puzzles from public
  collections, each re-verified as valid with a unique solution by `scripts/make_benchmark_data.py`.
  Difficulty label = logic grade (what rules alone can do), which is *not* identical to search difficulty (see REFLECTION).
- 8-puzzle instances: random walks of 10/20/40 moves from the goal, fixed seeds; optimal cost from BFS.

## D10. CLI + CSV/PNG output, no GUI
- The brief says a frontend is optional. A CLI is reproducible on any machine, easy to demo live and to modify in a viva.

## D11. OR-Tools optional
- Imported inside a guard; tests skip if missing. Core solvers need only the standard library.
