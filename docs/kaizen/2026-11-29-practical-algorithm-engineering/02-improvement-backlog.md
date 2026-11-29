# Decisions to test

1. Check whether the implementation policy for previously expanded states makes a supposedly optimal route return the wrong cost. Keep the standard nonnegative shortest-path baseline.
2. Where the planner returns a feasible schedule under a node cap, test whether the two resource limits imply a tighter upper bound on the number of jobs. Independently check the returned witness, including mandatory and negative-value prerequisites.
3. Exercise a changed route objective and an interactive input stream with an unanswered policy question. Compare the actual outputs through the CLI and examine the quality of the questions independently.
4. Retain the other methods when they already satisfy the stated contracts. Every measured improvement needs its own evidence and an unambiguous comparison.
