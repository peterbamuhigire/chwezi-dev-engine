# Reproduce the public checks

From `skills/languages/algorithm-selection-and-complexity/examples/workshop` run the following.

```sh
python -B -m unittest -q test_planner test_transfer
python -B benchmark.py
python -B phase_bench.py --module retained=planner.py --sizes 1000 6000 20000 --warmups 2 --repeats 7 --output phase-results.json
```

The candidate package passed 13 local tests. The separate blind evaluator ran 135 development requests, 86 distinct challenges and 42 scale checks at the retained core revision, all passed. Depot return was 21/21 and the online stream was 27/27 consecutive interactions. The first two clarification cases passed with independent substantive review. Fresh prompts exposed a narrower 1/4 semantic result. The rules in the sample CLI consequently serve only as a bounded demonstration.

Python 3.13.7, Windows 11 AMD64, Unicode 15.1.0. The whole CLI series used one warm-up and three repeated fresh processes per workload, with separate traced allocation runs. Of 42 workloads per version, 39 baseline and 38 final workloads produced usable measurements. Thirty-five had usable paired observations. The four-second allowance included process overhead on a shared workstation. Native RSS, production SLA and task-specific model cost remain `NOT_ASSESSED`. Phase peaks cover traced Python allocations in their own lifetime; summing them would double-count memory. See the phase benchmark command for the two warm-ups and seven repeated in-process observations per case.

Run `python -B comparator/compare.py --self-check` and `python -B comparator/compare.py planner.py` from the workshop directory. The [public comparator package](../../../skills/languages/algorithm-selection-and-complexity/examples/workshop/comparator/README.md) replays the independently authored development cases. The original challenge keys remain outside this repository so a later engineer can run a blind trial. Use a fresh sealed set before broadening claims after a repair.
