---
name: algorithm-job-notes-for-obsidian
description: Use when maintaining algorithm-job learning notes, internship or recruiting maps, interview preparation, or direction-aware Markdown/Obsidian collections, including GitHub, Notion import, and Logseq; Chinese triggers include 算法岗笔记, 面试准备, 求职学习路线; enforce the nine directions, executable algorithms, and evidence-first JD analysis. Use $obsidian-vault-organizer for generic vault cleanup and $ppt-to-md-for-obsidian for local courseware or research-paper PDF extraction.
---

# Algorithm Job Learning Notes

Maintain an algorithm-job knowledge base that a learner can navigate, study,
implement, review, and use in interviews. This skill is a specialization of
the vault workflow: it adds a closed direction taxonomy, migration rules, and
evidence contracts. It does not turn every technical topic into a job route.

## Runtime And Output Profile

Read `references/platform-workflow.md` before choosing tools, paths, or output syntax. Resolve `SKILL_ROOT` from this `SKILL.md`; execute bundled scripts by absolute path with the available Python interpreter. Treat `$skill-name` references as skill identifiers and use the active host's supported invocation or file-reading mechanism.

Preserve an existing collection's conventions. For a new collection without a requested platform, use portable Markdown; support Obsidian, GitHub Markdown, Notion import preparation, and Logseq Markdown preparation through the documented profile. Resolve platform-specific links and attachments explicitly. A prepared import is not a completed upload or native synchronization.

## Quick Start

1. Read active host/project guidance and relevant navigation pages. Use the
   Solvenotes profile only when the target is that named workspace.
2. Run `git status --short --branch` in every repository in scope. Preserve
   unrelated user changes; do not reset, clean, commit, or push unless asked.
3. Read the current algorithm-job map, role map, coverage matrix, interview
   entry, JD sample page, and review pages before adding content.
4. Compare every configured direction against the canonical set below. Treat
   route headings, frontmatter, aliases, tags, `job_tracks`, matrix columns,
   examples, tests, skills, and agents as configuration surfaces.
5. Migrate unique useful content to P0 foundations or one of the nine
   directions, update links and metadata, then remove obsolete route files.
6. Validate links, frontmatter, examples, formulas, code markers, and the
   repository's own full checks before writing a final response.

For the bundled algorithm-job layout, resolve `SKILL_ROOT` to this skill directory and run the read-only checker after the collection's own quick gate:

```text
python "$SKILL_ROOT/scripts/check_algorithm_job_vault.py" /absolute/notes --json
```

The checker reads one canonical taxonomy from
`scripts/algorithm_job_taxonomy.py`. It inspects navigation headings, matrix
headers, route-shaped table/list rows, frontmatter direction fields, required
direction entries and the DSA/C++/training/ML handoff. It deliberately does
not reject a normal body sentence that mentions RL, GNN, RAG, multimodal
models or time-series. It never edits the vault.

For navigation with an explicit direction index, verify each ID against its
displayed label. Check the `direction_tables` count in JSON. The scanner also
recognizes navigation tagged `topic/algorithm-job` under `学习路径`. Review each
destination separately to confirm the link teaches the intended skill.

When writing a preparation plan, distinguish attempts, independent passes,
assisted solutions and repeat attempts. Give one small exercise with a
checkable answer and a failing case. Connect the learner's work to the
actual job wording and identify which parts are practice assumptions.

## Canonical direction set

This is the only algorithm-job top-level direction set. Keep the IDs stable.
Do not create a tenth direction or ID when a new technology appears.

| id | label | boundary |
|---|---|---|
| `cv` | CV | image/video understanding, restoration, generation, vision foundation models |
| `nlp_llm` | NLP / LLM | NLP, language models, training, alignment, evaluation, RAG, Agent, language multimodality |
| `recommendation` | 推荐 | user/content matching, recall, ranking, feedback, long-term value, experiments |
| `search` | 搜索 | query/document relevance, indexing, retrieval, ranking, search evaluation |
| `speech` | 语音 | audio signals, ASR, TTS, speaker, audio understanding, speech multimodality |
| `robotics` | 机器人 | perception, state estimation, localization, mapping, planning, control, robot systems |
| `automotive` | 汽车算法 | ADAS/autonomous driving perception, fusion, prediction, planning, vehicle deployment |
| `embodied_ai` | 具身智能 | vision-language-action, policy learning, robot data, world models, Sim2Real |
| `ai_infra` | AI Infra | training/inference systems, GPU/CUDA, parallelism, kernels, serving, profiling |

Map RAG, Agent, RL, GNN, multimodal, diffusion, advertising, and similar topics into these directions according to `references/algorithm-job-contract.md`; keep technical mentions in ordinary prose. The closed set governs job-route classification, not vocabulary.

## Evidence And Assumption Gate

Before editing, separate facts, local conventions, and assumptions:

- Use the vault's current filename, frontmatter, link, and source-manifest
  rules. Do not invent a second schema. In the current Solvenotes workspace,
  prepare any required manifest under this task's `RUN_TMP`, set
  `SOLVENOTES_MANIFEST_ROOT` explicitly, and remove it at handoff; do not create
  or reuse sibling `vault_sources`. Use `vault-basic` for routine local checks
  and `vault-full` only with that temporary manifest. Reject roots inside Notes,
  including symlink resolutions, and keep private mappings out of the public
  Skills repository. Preserve note `source_files`, URLs, and source markers;
  update manifest targets when moving source-backed notes. Missing required
  manifests are FAIL/unavailable, never an empty PASS. Do not invent course
  mappings for standalone job-preparation systems. Other vaults retain their
  local layout.
- Use official recruitment pages for current JD claims. Record company, role,
  direction, internship/graduate/full-time stage, location, check date, URL,
  and status uncertainty. Never fabricate a JD or generalize a small sample
  into a market percentage.
- Mark a code block as runnable only when it is self-contained, has its
  dependencies stated, and has been run or compiled. Do not extract and run
  every unknown Markdown fence.
- Read [Python validation](references/python-runtime-validation.md) before
  checking `python-e2e` examples. Use `--list-fences NOTE` for a read-only
  inventory of the saved examples across languages. Use `--list-marked` for
  static Python checks without probing installed packages. When checking
  labels, widths or other numeric inputs, add `--review-numeric-inputs` to
  locate broad scalar types and object conversions. Run only reviewed
  examples within the requested scope. If training is excluded, keep fitting
  and parameter updates out of every check. Ordinary Python fences remain
  syntax-only.
  Report missing dependencies as failures of the explicit runtime gate.
- Keep technical mentions of RL, multimodal, GNN, advertising, medicine, or
  time-series when they are part of a course, paper, project, or application;
  the prohibition concerns top-level job classification, not vocabulary.
- Keep source files outside the notes vault read-only. Put temporary scans and
  migration maps outside the vault; never create audit or cleanup report notes.

## Direction-Cleanup Workflow

Read `references/algorithm-workflow.md` and `references/algorithm-job-contract.md` before a taxonomy migration. Inventory route definitions, move unique learning content first, then update links, aliases, tags, frontmatter, matrices, and examples together. Delete obsolete route files only after their useful content and inbound links have been handled within the requested cleanup scope.

Apply the closed taxonomy to the algorithm-job system. A request to explain one algorithm or improve one note does not authorize restructuring the entire knowledge base.

## Learning Quality Contract

Use P0 foundations, P1 direction core, and P2 extensions. For a route or interview-plan request, read `references/algorithm-workflow.md` for the 4/8/12-week and interview countdown plans, DSA/C++17 contract, ML/DL numerical and shape reasoning, project evidence, and layered interview answers.

If the paper, slides and code use different conventions, look for a case
where the choice changes the result. For equivalent formulas, show what
stays the same. See [paired examples](references/algorithm-workflow.md#comparing-conventions).
A marker on an existing example identifies it for review. If the body
changed, prior execution evidence only covers the previous version.

Make progress measurable through working examples, correct boundary cases, project evidence, and redo results. Match the plan to the user's available time and current level; keep one authoritative explanation for shared concepts.

## Output Contract

Name the selected output profile and any import/rendering checks actually completed. Distinguish generated files from files imported into an application.

The final response must state the vault and repositories actually changed,
important migrations/deletions, the current nine-direction result, and exact
validation commands with PASS/FAIL. Distinguish static validation from
unexecuted GUI, training, checkpoint-load, OCR, or dependency-backed end to
end work. State whether commit or push occurred. Do not claim an installed
skill mirror changed when only the source repository was edited.

## Validate before finishing

Run the selected collection's link and quality checks. Use `scripts/check_algorithm_job_vault.py` when the collection follows the bundled `算法岗学习笔记` layout; other layouts need equivalent scoped checks, not a forced directory rename. Compile only reviewed blocks with `<!-- runnable: cpp17 -->`. Ordinary Python fences remain syntax-only. For numerical teaching examples, use the [worked checks](references/algorithm-workflow.md#reviewing-numerical-examples).

Read `references/algorithm-workflow.md` for source-repository tests and Solvenotes gates. Keep the tested scope explicit: route scan, compiled examples, optional runtime, and semantic review establish different things.

## Handoff Boundaries

- Use `$obsidian-vault-organizer` for generic vault link repair, duplicate
  merging, navigation, and note-quality cleanup. This skill owns the algorithm
  job taxonomy and migration decisions.
- Use `$ppt-to-md-for-obsidian` for local courseware extraction or a local
  research-paper PDF that needs a source-backed paper note; extracted text is
  not visual OCR.
- Use `$web-course-notes-for-obsidian` when collecting URL-based course or
  paper sources. If a permitted file is later downloaded and needs extraction,
  hand it off to the PPT skill while preserving the URL provenance.
- Use `$notes-to-scientific-ppt` when the desired output is a scientific deck,
  not a notes-vault route.
- Edit the source skill at `skill/algorithm-job-notes-for-obsidian` in this
  repository. Do not edit an installed mirror directly; use the repository's
  documented install/check flow only when the user explicitly requests
  synchronization.

## Bundled Resources

- `references/algorithm-workflow.md`: route migration, executable learning artifacts, and scoped validation.
- `references/platform-workflow.md`: host-independent execution, output profiles, and portable export preparation.
- `references/algorithm-job-contract.md`: compact contract for direction IDs,
  migration, evidence, and validation.
- `scripts/algorithm_job_taxonomy.py` and
  `scripts/check_algorithm_job_vault.py`: the single taxonomy and the
  read-only structural scanner for this skill.
- `scripts/check_cpp_examples.py`: compiles and runs only self-contained C++17
  blocks preceded by `<!-- runnable: cpp17 -->`; unknown Markdown fences are
  never executed. Its synchronized `scripts/run_with_timeout.py` helper kills
  the complete compiler/example process tree on timeout.
- `scripts/check_python_runtime_examples.py` and
  `references/python-runtime-validation.md`: list marked blocks without
  execution, or run only reviewed
  `python-e2e` blocks in isolated temporary working directories, with declared
  dependency and Java checks, bounded process trees, and hard failure on
  missing runtime coverage.
- `scripts/`: use the repository-level validators and install scripts; do not
  create a second installation mechanism inside this skill.
- `references/`: read the vault's local profile and validation notes before
  making broad changes.
