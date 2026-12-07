# Algorithm learning and route maintenance

Read for route migration, a learning-plan rewrite, or runnable example validation. Use the main skill for the canonical IDs and `platform-workflow.md` for runtime and output conventions. Source-repository tests require the repository checkout; installed bundles omit repository-only tests.

## Contents

- [Direction-Cleanup Workflow](#direction-cleanup-workflow)
- [Learning Quality Contract](#learning-quality-contract)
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
