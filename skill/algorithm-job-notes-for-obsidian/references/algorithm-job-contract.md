# Algorithm-job contract

This reference keeps the stable contract close to the skill without repeating
the vault's project-specific instructions.

## Contents

- [Canonical IDs](#canonical-ids)
- [Migration decisions](#migration-decisions)
- [Required migration evidence](#required-migration-evidence)
- [Quality gates](#quality-gates)
- [Direction indexes](#direction-indexes)
- [Cleanup acceptance](#cleanup-acceptance)

## Canonical IDs

```text
cv
nlp_llm
recommendation
search
speech
robotics
automotive
embodied_ai
ai_infra
```

These IDs are the complete top-level algorithm-job set. A technical keyword is
not an ID. Map it by task and context, then link to the shared core concept.
The bundled `scripts/algorithm_job_taxonomy.py` is the machine-readable center
for this contract; do not hand-write a second direction list in a scanner or
test.

## Migration decisions

| Legacy presentation | Destination |
|---|---|
| RAG, Agent, Prompt, LLM Evaluation, alignment | NLP / LLM; retrieval links Search |
| advertising, CTR/CVR, multi-objective ranking | Recommendation |
| autonomous driving, intelligent driving, vehicle perception | Automotive |
| multimodal, VLM, video-language, audio-language | CV, NLP / LLM, Speech, Automotive, Robotics, or Embodied AI by task |
| reinforcement learning, policy optimization | Robotics, Embodied AI, or NLP / LLM alignment |
| GNN, knowledge graph | Recommendation, Search, CV, Robotics, or NLP / LLM support topic |
| time-series | Recommendation, Speech, Robotics, or Automotive support topic |
| MLOps, serving, deployment | AI Infra when model-serving or training related |

If no destination has enough value, remove the route and its empty index. Do
not leave a deprecated page just to preserve a filename; Git history remains
the archive.

## Required migration evidence

Before deleting a route, record in a temporary file:

- source paths and unique sections;
- destination page and inserted links;
- aliases, tags, frontmatter, matrix columns, and config entries changed;
- links and tests updated;
- final link-inventory comparison.

Do not put this ledger in the vault. Keep only the durable learning content.

## Quality gates

Every direction entry should expose a learner-facing route, prerequisites,
implementation artifact, evaluation protocol, interview prompts, and project
evidence. P0 common foundations must include Python, C++17, DSA, mathematics,
ML/DL, PyTorch, Linux, SQL, system basics, experiments, and communication.

Runnable code requires an explicit marker, self-contained inputs, stated
dependencies, and a recorded compile/test command. Unknown code fences are not
automatically executable.

Ordinary Python fences are syntax-checked only. Dependency-backed examples use
the exact `python-e2e` marker and the separate runtime gate described in
`python-runtime-validation.md`; that gate must fail on missing dependencies,
unsupported Java, timeout, or nonzero exit rather than reporting a skip as
coverage.

The read-only `scripts/check_algorithm_job_vault.py` checks Markdown files
recursively under `算法岗学习笔记`, including both `.md` and `.MD` extensions.
It reports paths relative to the vault and skips symbolic-link files and
directories instead of reading outside the selected tree. Canonical navigation
and foundation entries remain required directly under `算法岗学习笔记`.
Its JSON and text output include the recursive Markdown count and each omitted
symbolic-link path with its reason; directory exclusions are reported at the
link boundary without walking the target.

Both the standalone command and the maintenance adapter resolve the input
directory strictly. Check the exit code before parsing standard output.
Status 0 means the scanner found no structural issues. Status 1 includes a
report of findings, for example an existing vault missing its algorithm
directory. Status 2 indicates a command or scan error, such as a link loop
in the input path. For a root resolution failure both modes leave stdout
empty and send an `ERROR:` diagnostic to stderr, even with `--json`.

The scanner checks route-shaped navigation, frontmatter and obsolete route
filenames. It must allow technical prose to mention a cross-topic while
rejecting that same topic when it is configured as a top-level route.

Official JD entries require company, role, one canonical direction, stage,
location, check date, URL, and uncertainty/status notes. Small samples must
not be summarized as market percentages.

## Direction indexes

For each key map and each Markdown note under the optional `学习路径` folder
with `note_type: navigation` and the exact tag `topic/algorithm-job`, the scanner
checks explicit direction indexes. Use a pipe table starting with `ID` or
`方向 ID`, then `方向`, `顶层方向`, `本库方向` or `label`. Each such table should
pair all nine IDs with their canonical labels once. A label inside a code
block, comment or another table cannot fill a missing row. Use a different
header for a shortlist of individual jobs. A generic `ID` column only selects
a direction table when empty or containing a known direction ID. The explicit
`方向 ID` column always selects it. Keep `algorithm_files` scoped to
the algorithm tree. The JSON field `direction_tables` counts indexes across
both locations. Check the targets, learning sequence and exercise answers
by reading the linked pages.

For a coverage matrix, read the row across once and then follow one column
down to a concrete task. The first priority describes the general topic.
A direction can promote an extension to core work. For instance, an exercise
in reading a latency distribution can be optional for image restoration and
central to a serving project. State which measurement would demonstrate
the skill. Keep personal study urgency and employer requirements separate.

On those same maps a pipe table starting with `知识点/产物` and `优先级`
and containing a direction column selects the matrix check. Include each
canonical label once in any order. Keep a nonempty topic and a general
priority of `P0`, `P1` or `P2`, followed by one priority per direction.
Use `—` for an intentionally unassigned direction. These tables do not
change the count of ID indexes. Review the choices and links by hand.

## Cleanup acceptance

```text
all core maps: nine directions only
all job_track/direction enums: nine IDs only
all obsolete route files/directories: removed or explicitly required redirect
all useful legacy material: migrated
links: no broken targets after rename/delete
quality checks: repository-specific full suite passed
```
