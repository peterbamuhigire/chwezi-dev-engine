# Independent workshop comparator

Run from this directory with Python 3.11 or later. The comparator and workshop use only the standard library.

```sh
python -B compare.py --self-check
python -B compare.py ../planner.py
```

Change the planner path if the files are installed in another layout. The planner reads one UTF-8 JSON request per line and writes one response per line. The comparator sends 135 original synthetic requests and reports accepted cases by family. A failure prints its case ID, input and actual reply so it can be replayed with `python -B compare.py ../planner.py --case <id>`. The subprocess allowance is 25 seconds for the complete run.

| Family | Requests | Independent check |
|---|---:|---|
| Dependency graphs | 67 | Enumerate tiny permutations and validate every ordering edge or directed cycle |
| Weighted paths | 15 | Enumerate bounded walks and check the selected edge indices, minutes and objective |
| Weighted intervals | 13 | Enumerate subsets and verify the reconstructed half-open schedule |
| Inventory streaming | 13 | Recompute every rolling query from the deduplicated history |
| String indices | 4 | Try every normalized position and check original spans |
| Numeric accumulation | 9 | Sum binary64 readings as exact rationals and apply the one-ulp error bound |
| Composite selection | 14 | Enumerate feasible subsets and check the returned certificate and search-limit status |

Cases are deterministic. Multiple correct certificates may exist. The checker verifies feasibility and objective independently of the planner. It does not benchmark the planner or establish requirements outside the documented workshop contract.
