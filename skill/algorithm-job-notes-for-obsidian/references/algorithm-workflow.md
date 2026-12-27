# Algorithm learning and route maintenance

Read for route migration, a learning-plan rewrite, or runnable example validation. Use the main skill for the canonical IDs and `platform-workflow.md` for runtime and output conventions. Source-repository tests require the repository checkout; installed bundles omit repository-only tests.

## Contents

- [Direction-Cleanup Workflow](#direction-cleanup-workflow)
- [Learning Quality Contract](#learning-quality-contract)
- [Reviewing numerical examples](#reviewing-numerical-examples)
  - [Comparing conventions](#comparing-conventions)
  - [Checking what the data can establish](#checking-what-the-data-can-establish)
- [Validate before finishing](#validate-before-finishing)

## Direction-Cleanup Workflow

Use this workflow whenever the task includes route cleanup or taxonomy repair:

1. Enumerate current top-level directions from navigation, route headings,
   folders, frontmatter, tags, `job_tracks`, matrices, JD tables, skills,
   agents, tests, and examples.
2. Compute the set difference from the nine IDs in this file; report the
   evidence in temporary files, not in the vault.
3. For each extra route, read its actual content and classify it as P0
   foundation, a nine-direction internal topic, or low-value redundancy.
4. Extract unique explanations, formulas, examples, and links before deleting
   anything. Preserve source URLs and the best existing prose.
5. Merge the useful material into the smallest suitable foundation or direction
   page. Prefer links to duplicated explanations.
6. Replace links, aliases, headings, frontmatter fields, tags, matrix columns,
   JD categories, tests, examples, skill routes, and agent rules.
7. Delete obsolete route files, directories, empty placeholders, and duplicate
   entrances after link replacement. Do not leave “deprecated”, “old entry”,
   or “see new page” stubs unless the local vault explicitly requires redirects.
8. Run the link inventory before and after. Investigate unexplained link loss;
   zero broken links alone is not enough.
9. Search for old route names and inspect each hit to distinguish a natural
   technical mention from a remaining top-level job definition.
## Learning Quality Contract

Organize the route as P0 common foundations, P1 direction core, and P2
cross-direction extensions. The main map must offer executable 4-week, 8-week,
12-week, pre-7-day, and pre-24-hour plans. Prefer artifacts over reading
counts: timed coding, C++17 compilation, hand-written ML/DL implementations,
project evidence, mock interviews, and redo results.

The DSA contract should cover recognition signal, naive solution and bottleneck,
invariant, algorithm steps, correctness, time/space complexity, runnable C++17,
optional Python, boundary cases, counterexamples, exercises with answers, oral
version, and variants. The C++ interview layer owns STL semantics, comparator
contracts, iterator invalidation, integer overflow, `size_t`, `lower_bound`,
`upper_bound`, heap defaults, and lifetime boundaries. Engineering pages own
RAII, ownership, concurrency, Sanitizer, ABI, build, and Python/C++ interfaces.

The ML/DL/PyTorch layer should train numerical stability and shape reasoning:
linear/logistic regression, MSE and gradients, stable Softmax/Cross Entropy,
kNN, k-means, PCA, Attention, LayerNorm, BatchNorm, IoU/NMS/Top-K, metrics,
autograd, `detach`, `no_grad`, `inference_mode`, `train/eval`, AMP, checkpoint,
DDP, and FSDP. Keep one detailed explanation per cross-topic concept.

Projects and interviews must ask for data split/leakage, baseline, loss,
metrics, ablation, seeds, bad cases, training/inference cost, deployment,
failure boundaries, and the candidate's exact contribution. A mother question
bank should provide a 30-second answer, a two-minute answer, follow-ups, common
mistakes, and links rather than hundreds of shallow definitions.
## Reviewing numerical examples

Start with one decision the learner can make by hand. Define the input
units, shapes, legal values and expected result. Keep the original slide
wording and page next to a different implementation convention. Point to
the version or source lines and give one case where the answers differ.

- **Choose a reference calculation.** For two real vectors of length two,
  list their elementwise products before summing. A column of shape `(2, 1)`
  times a row of shape `(2,)` can silently produce four products. Check shape
  as well as values. Repeat with unequal lengths to expose a swapped axis.
- **Make a wrong rule fail.** A cost of 1 per false alarm and 4 per miss
  gives a probability threshold of 1/5 when correct actions are free.
  Charging 1 for every review instead gives 1/4 if a review prevents the
  loss. At probability 0.22 the two rules disagree. Record what happens at
  equality and how a capacity limit changes the decision.
- **Check the numerical boundary.** Squaring `1e-200` in binary64 can give
  zero. Compare the length with a higher-precision reference and check
  positivity before applying a relative tolerance. For a residual expected
  to be zero after cancellation, justify an absolute error bound from the
  operands and test signs on both sides. Preserve the failed input and
  rerun the same case after a fix.
- **Keep units visible.** In NumPy 1.26.4, `np.timedelta64(2, "ns")`
  passes `isinstance(x, np.integer)` and converts to `2`. An image classifier
  should reject this duration even if class 2 exists. Test a duration as a
  scalar, a list element and an array element alongside a valid `np.int64`.
  Check the [numeric input inventory](python-runtime-validation.md#checking-numeric-inputs)
  before deciding where the conversion happens.
- **Check precision at the first operation.** Compare intervals `[2046, 2048]` and `[2048, 2050]`. All four endpoints fit binary16. Their midpoints differ by two, but rounding 2049 to the nearest even representable value gives 2048. The displacement divided by the width changes from 1 to 0.5. Widen the endpoints before computing the midpoints. Widening the final answer preserves the error.
- **Check both axes of a conversion.** To split a combined matrix with columns for state then input, try a state of width 2 and an input of width 3. Assign a different value to each gate, permute the output rows, split the columns and account for the bias once. Compare all pre-activation values on fixed inputs. Zero inputs can hide a swapped gate. An inverse conversion can repeat the same mistake and still pass a round trip.
- **Audit time and aggregation.** An event at time 3 that becomes visible
  at 7 cannot inform a decision at 5. Check both feature and label
  availability. For a ranking, specify the candidate set, gain function,
  treatment of ties and empty queries. An item of grade 2 contributes 2
  with a linear gain and 3 with an exponential gain of `2**grade - 1`.
  Recompute the ideal ranking using the same convention.

When training is out of scope, check algebra, dimensions, fixed scores,
counterexamples and source code. Keep fitting, optimizer steps, centroid
updates and similar operations out of tests, including toy runs. See the
[static inventory](python-runtime-validation.md#inventory-before-execution)
for reviewing a page that mixes arithmetic with model updates.

### Comparing conventions

Ask for a prediction before doing the calculation. Try a change that
preserves the decision and another that could reverse it. Keep the
original formula and identify the variable in the implementation that
plays each role. Choose a comparison relevant to the lesson.

- **Convert both sides.** The constraints `2x <= 6` and `2e-12 x <= 6e-12`
  have the same feasible set in exact arithmetic. At `x = 4` the second
  residual is only `2e-12`, so a fixed absolute tolerance of `1e-9` can
  accept a violation of a whole unit of `x`. Check feasibility in the
  original units before interpreting a solver status. Scaling only the
  left side changes the problem.
- **Count completed observations.** A score uses the observed mean plus
  `sqrt(log(n) / count)` with a natural logarithm. After five trials, one
  action has one success in two attempts and another has two in three.
  At `n = 5` the scores are about 1.397 and 1.399. At `n = 6` they are 1.447
  and 1.439. The winner changes. Check whether `n` counts completed trials
  or names the upcoming round. If feedback arrives late, also specify
  which attempts have outcomes.
- **Sum the paths to the recorded action.** Suppose three choices have
  probabilities 0.5, 0.3 and 0.2. If the third always falls back to the
  first, the first is delivered with probability 0.7. Removing the third
  before drawing and renormalizing gives 0.625. For a fixed outcome of
  one and a target that always chooses the first, a matching row contributes
  `1 / 0.7` or `1 / 0.625` to the importance-weighted sum. State which event
  the outcome describes.
- **Read the returned quantity.** If the largest marginal probabilities
  at two positions are 0.8 and 0.7, choosing the most probable label
  at each position gives 1.5 correct labels in expectation. A log
  probability of a discrete sequence cannot exceed zero. Check the return
  expression for each decoder and use the range to catch a misleading
  variable name. To compare paths, compute their joint scores under the
  same model.

Use fixed inputs for these checks. State the declared convention, the
result under each interpretation and what evidence could distinguish
them. If rounding hides the change of winner, keep more digits.

### Checking what the data can establish

For a worked example, ask the learner to predict the result before showing
the arithmetic. Change one condition, keep the other inputs fixed and show
which answer breaks. Choose a check that fits the claim.

- **Separate input from supervision.** A wrong answer followed by a
  correction can be part of the instruction. Label each span by role before
  deciding which tokens count in the loss. Confirm the first and last
  targets after shifting. Include a case where truncation removes every
  target. A test of a detached reference should fail when the detachment
  is removed. A reference that already has gradients disabled cannot
  detect that error.
- **Trace identities through retrieval.** Give two relevant items different
  IDs but the same grade. With relevant items A and B, returning A twice
  gives one distinct hit. Check IDs before counting. Compare the same
  returned list with and without a missed high-grade item in the judgments.
  For example, if the best known grade is 1 and the first result has
  grade 1, NDCG@1 is 1. Adding a missed item of grade 2 to the judgments
  changes NDCG@1 to 1/2 under linear gain. Name the evaluation unit and
  say how missing judgments and ties are handled.
- **Make the denominator visible.** In 200 impressions, suppose 40 led
  to clicks and 8 of those led to orders. The click rate is 20%, the
  conversion rate among clicks is 20%, and the joint rate is 4%. If 2
  more impressions led to orders without a click, the purchase rate is
  5% while the joint rate stays 4%. Use one binary outcome per impression
  and the same observation window throughout.
- **Reconstruct the decision.** List which items were eligible, retrieved,
  shown and actually observed. An unshown item has no observed click
  outcome for that decision. Name the event behind a sampling probability
  or propensity. A policy that never presented an action in a context
  cannot supply outcomes for that action there by reweighting. Distinguish
  a paper's sampled candidate protocol from a chronological replay.
  Using a later purchase to remove an earlier candidate changes the
  information available at the decision.

When the source, slides and code differ, keep each convention with its
scope and locator. Explain which one the example uses and why. Report
code inspection, fixed-input calculations and executed tests separately.

## Validate before finishing

Run the local commands appropriate to the repositories in scope. For the
Solvenotes vault, prefer the project maintainer from the Skills repository
root: `bash skill/solvenotes-vault-maintainer/scripts/dev_check.sh quick`
first and `bash skill/solvenotes-vault-maintainer/scripts/dev_check.sh full`
last. Use the maintainer's targeted checks for frontmatter, links, examples,
and formulas; use this Skill's own
`skill/algorithm-job-notes-for-obsidian/scripts/check_cpp_examples.py` for
marked C++ blocks. Use the repository's own `scripts/` and `tests/` rather
than inventing a parallel validator. Use `references/` for project-specific
rules and validation details.

For this skill's direction-aware behavior, run the isolated scanner tests and
validator as well:

```bash
python3 -m pytest skill/algorithm-job-notes-for-obsidian/tests
python3 skill/algorithm-job-notes-for-obsidian/scripts/validate_skill.py
```

When the request explicitly requires dependency-backed Python execution, use
the separate `vault-runtime` profile with a reviewed environment. Do not add
ONNX, PyTorch, or PySpark to `requirements-dev.txt` or ordinary public CI; the
known-good optional set lives in `requirements-runtime.txt`.

The scanner tests use small temporary Vault fixtures covering a valid nine-
direction map, a missing direction, an extra RL route, natural RL prose, a
combined route, stale frontmatter, and missing DSA/C++ entries. Unknown code
fences remain outside the runnable-code check; only the vault's explicit
`<!-- runnable: cpp17 -->` marker is eligible for compilation.

For the source skill repository, run its root hygiene, pytest, metadata,
install dry-run, and full validator commands; run the changed skill's isolated
tests and validator as well. For an agents directory without Git or tests,
perform a deterministic rule scan and report that it is a file-level check.
