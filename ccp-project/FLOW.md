# FLOW.md - system workflow and data flow

## Component view
![architecture](docs/architecture.png)

## Sudoku solve flow
```mermaid
flowchart TD
    A[81-char puzzle string] --> B[sudoku.parse: validate characters and length]
    B --> C[sudoku.validate: reject clashing givens -> InvalidPuzzle]
    C --> D{solver}
    D -->|naive| E[row-major backtracking]
    D -->|csp-*| F[initial domains: assign every given, eliminate from peers]
    F --> G{ac3?}
    G -->|yes| H[AC-3 arc consistency]
    G -->|no| I
    H --> I[select cell: static order or MRV + degree]
    I --> J[try each digit: copy domains, assign, forward-check / propagate]
    J -->|domain wiped out| K[backtrack]
    J -->|all cells fixed| L[self-check is_solved]
    K --> I
    L --> M[SolveResult: grid, nodes, backtracks, time, status]
    E --> M
    D -->|cpsat| N[OR-Tools CP-SAT model: AllDifferent x 27] --> M
```

## Hint agent flow
```mermaid
flowchart LR
    P[percept: current grid] --> C1{solved?}
    C1 -->|yes| D1[done]
    C1 -->|no| C2{diagnose: clash or empty candidate set?}
    C2 -->|yes| D2[report inconsistency with explanation]
    C2 -->|no| C3[State: grid + candidate masks]
    C3 --> R[rules in order: naked single, hidden single, pointing pair, naked pair]
    R -->|rule fires| H[explained Hint: place or eliminate]
    R -->|none fires| S[CSP look-ahead: solve, reveal most constrained cell]
    S -->|no solution| D3[dead-end: an entered digit is wrong]
    S -->|solution| H2[search-derived Hint]
```

## 8-puzzle flow
`parse` (9 distinct digits) -> `is_solvable` (inversion parity; odd => `UnsolvableError`) -> strategy
(BFS queue / UCS or A* or greedy priority queue with heuristic `h`) -> goal test -> reconstruct path via parent
map -> `EightResult` (cost, path, expanded, generated, max frontier, time).

## Benchmark data flow
`data/sudoku_benchmark.csv` + seeded 8-puzzle scrambles -> `benchmark.run_*` -> `results/*.csv`
-> `benchmark report` stage -> `results/summary.md` + `results/*.png` -> numbers quoted in README.md.

## Error handling
Malformed input -> `InvalidPuzzle` / `ValueError`; unsolvable 8-puzzle -> `UnsolvableError`;
search limit reached -> `SolveResult.status == "limit"`; the CLI prints `Error: ...` to stderr and exits non-zero.
