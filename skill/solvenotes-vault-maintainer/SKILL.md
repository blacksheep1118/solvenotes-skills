---
name: solvenotes-vault-maintainer
description: Use when maintaining the Solvenotes Obsidian vault from outside the vault, from any compatible agent host, including repository-wide validation, migration of maintenance tooling, clean export packaging, source-manifest checks, template hygiene, navigation consistency, and orchestration of the other Solvenotes note skills. Use $obsidian-vault-organizer for reusable vault cleanup, $ppt-to-md-for-obsidian for local courseware or research-paper PDF extraction, and $algorithm-job-notes-for-obsidian for algorithm-job taxonomy. It keeps learning content in /notes and sends scripts, tests, and temporary outputs to Skills or one task-specific temporary directory.
---

# Solvenotes Vault Maintainer

Use this skill only for the Solvenotes workspace. It is the project-level
orchestrator for a learning vault; it does not replace the reusable
`obsidian-vault-organizer`, `ppt-to-md-for-obsidian`, or
`algorithm-job-notes-for-obsidian` skills.

## Runtime And Output Profile

Read `references/platform-workflow.md` before choosing tools, paths, or output syntax. Resolve `SKILL_ROOT` from this `SKILL.md`; execute bundled scripts by absolute path with the available Python interpreter. Treat `$skill-name` references as skill identifiers and use the active host's supported invocation or file-reading mechanism.

Keep the live Solvenotes conventions and Obsidian metadata. The generic profile applies only to a separately requested export; never migrate the live workspace merely because the active host or destination platform changed. A prepared import is not a completed upload or native synchronization.

## Boundary

- `/notes` contains notes, navigation, review pages, learning paths,
  source citations, and source metadata in note frontmatter. It contains no
  `source_manifest.md` or source-manifest history pages.
- When source coverage is needed, prepare its manifest under this task's
  `RUN_TMP` and set `SOLVENOTES_MANIFEST_ROOT` explicitly. Do not create or
  reuse sibling `vault_sources`. Use `vault-basic` for routine local checks and
  `vault-full` only with that temporary manifest. The scripts retain a sibling
  root fallback for compatibility, but the active workspace `AGENT.md` takes
  precedence. Mirror each course/topic path relative to Notes. Reject a manifest
  root inside Notes, including symlink resolutions.
- Preserve `source_files`, source URLs, and page/slide markers in learning
  notes. Resolve manifest note targets against the matching Notes directory;
  moving the manifest must not erase source ownership or weaken coverage.
  Missing, unreadable, or empty required manifests make provenance and source
  coverage FAIL/unavailable, never an empty PASS; they do not block independent
  factual verification against adequate authoritative evidence. Report source
  fidelity and independently verified correctness separately. Public synthetic
  fixtures may use `fixtures/vault_sources`;
  never copy real private mappings into the public Skills repository.
- This skill owns maintenance scripts, tests, fixtures, package/export checks,
  and temporary diagnostics. Do not recreate these under `/notes`.
- Templates live in the hidden, versioned `.obsidian/templates/` directory and
  use `note_type: template`; they are not learning notes or navigation targets.
- Create one task-specific `RUN_TMP` outside the workspace. Route temporary
  reports, extracted inventories, caches, subprocess homes, and any explicitly
  authorized package files into that directory; remove that exact directory at
  handoff after checking that it contains no requested deliverable.
- The public Skills repository must remain self-contained: its CI uses source
  code and non-sensitive fixtures only, and never checks out a private Notes
  vault or its private mappings. The Notes repository's hidden
  `.github/workflows/vault-quality.yml` pins this source skill to a commit.
  A real-vault source-coverage gate requires the task's temporary manifest,
  which a Notes checkout alone cannot provide. Report unavailable manifests
  explicitly instead of accepting zero files. Do not make the two repositories
  follow floating `main` branches.
- Never modify an installed skill copy directly. Edit this source repository,
  validate it, then use the repository installation scripts to synchronize the
  mirror.
- A real Notes vault pins the exact Skills source and required dependency closure in
  `notes/.github/solvenotes-skills.lock.json`. The lock stores one full 40-character
  lowercase-hexadecimal
  commit SHA, `contract_version`, per-Skill runtime digests, and the dependency
  graph digest; do not copy a floating branch or a second
  SHA into another document. Validate it with `check_skills_lock.py` before a
  full gate. Use `update_notes_skill_lock.py` in dry-run mode first; `--write`
  only changes the lock and never commits or pushes.

## Required environment

Resolve this skill directory and set `SOLVENOTES_VAULT_ROOT` to the real Notes path. Read `references/maintainer-operations.md` before a gate, lock update, or export. Keep one task-specific temporary directory outside the workspace, and prepare `SOLVENOTES_MANIFEST_ROOT` only when source coverage is requested.

The full profile orchestrator `scripts/dev_check.sh` requires Bash. On Windows, use an available Bash environment for that gate or run the applicable Python checks individually with explicit roots and report their narrower scope. Never claim the full profile passed from a partial substitute. Resolve installed scripts by absolute paths; do not assume the current directory is the source repository.

## Quick Start

1. Read active host/project guidance and the Solvenotes-designated `AGENT.md` rules, then inspect Git status. Keep the same workspace contract across hosts.
2. Create one task-specific `RUN_TMP`, point temporary-output settings such as
   `TMPDIR` at it, then run `vault-basic` for the routine source-independent
   baseline. Keep diagnostics outside the vault and clean that exact task
   directory before handoff.
3. Use the generic Obsidian skill for link/frontmatter/structure work, the
   courseware skill for source-manifest and course coverage work, and the
   algorithm skill for the nine-direction algorithm-job contract and C++
   runnable examples. Use its separate runtime contract when explicitly
   marked dependency-backed Python examples must actually execute.
4. Edit notes semantically. Preserve the external source manifests and update
   their note targets together with `source_files` when notes move. Move unique
   content before deleting obsolete pages or routes.
5. Run `vault-full` only when this task has a prepared manifest under `RUN_TMP`
   and `SOLVENOTES_MANIFEST_ROOT` points to it; compile only explicitly marked
   runnable code. Build and verify a clean package outside the vault only when
   the user requests an export and local guidance permits package mode.
6. Validate the source skill repository and use the official update script in
   dry-run mode to compare source and installed metadata. Update the real
   installed mirror, then run its scanner against the vault, only when the user
   explicitly authorizes synchronization.
7. Report actual commands and PASS/FAIL/SKIP results. Do not commit or push
   unless the user explicitly authorizes it.

The current maintainer contract is version `2`. It covers the external vault
root, the lock format, the source-manifest boundary, the algorithm-job
nine-direction handoff, the maintainer-to-algorithm dependency closure,
marked runnable-code checks, the tool/vault command
surface, and clean-package exclusions. A version mismatch must fail before the
expensive vault scan.

## Main commands

Use `scripts/doctor.py --profile PROFILE --strict` before a long gate when the environment is uncertain. Select the narrowest profile that verifies the change:

| Profile | Evidence it checks |
| --- | --- |
| `vault-basic` | Source-independent structure, links, formulas, note quality, and lock |
| `vault-full` | Full content and source gate with a prepared external manifest |
| `vault-runtime` | Explicitly reviewed and marked dependency-backed Python examples |
| `online` | Read-only external URL availability, separately from source semantics |

Read `references/maintainer-operations.md` for exact commands, candidate validation, lock updates, runtime prerequisites, and export verification. Keep contract version `2` and the pinned dependency closure; do not bypass a lock mismatch to run a different installed copy.

## Direction contract

Algorithm-job top-level directions are exactly:

```text
cv, nlp_llm, recommendation, search, speech,
robotics, automotive, embodied_ai, ai_infra
```

The algorithm skill is the single owner of this taxonomy. Topics such as RAG,
Agent, GNN, reinforcement learning, diffusion, multimodal learning, and
advertising may occur as foundations or internal topics, but this skill must
not create them as new job directions.

## Evidence And Assumption Gate

Read each affected note before editing, preserve useful content and evidence, and distinguish structural findings from factual conclusions. Read `references/maintenance-review.md` for semantic corrections, cross-version results, source locators, implementation/documentation differences, and evidence gaps. For explicit sentence-by-sentence review or claim-level evidence records, read [sentence review](references/sentence-review.md). For ordered batches and independent study, apply the [study checks](references/maintenance-review.md#ordered-study-review).

Treat naturalness and certainty scans as contextual review candidates. Preserve sound theorem statements, negations, quotations, and technical terms; improve the explanation rather than mechanically replacing keywords. Missing courseware limits source fidelity, while independent factual verification can still proceed.

Read each use of “保证” with its own subject and scope. Check the evidence
for a separate promise even when the same sentence also denies one.

Preserve the probabilistic meaning of 几乎必然. Identify the random quantity
and check the assumptions before explaining why the exception has probability zero.

After generating prose, check for escaped paragraph breaks in the saved Markdown.
Keep literal escape sequences in teaching examples inside code spans or fences.
See [prose checks](references/maintainer-operations.md#editing-and-deletion-rules).

## Output Contract

Name the selected output profile and any import/rendering checks actually completed. Distinguish generated files from files imported into an application.

The final response names the real vault and repositories changed, separates
learning-content edits from maintenance migrations, reports installed-mirror
verification, and lists exact PASS/FAIL/SKIP commands. It never claims that a
GUI review, training run, checkpoint load, OCR pass, or network fetch happened
unless it actually did.

## Validate before finishing

Run `vault-basic` before editing and after source-independent changes. Read `references/maintenance-review.md` before semantic edits. Run
`vault-full` only when a task manifest has been prepared under `RUN_TMP` and
`SOLVENOTES_MANIFEST_ROOT` points to it. Run the algorithm Skill scanner and
its isolated tests when changing that skill in the source checkout. Installed bundles omit repository-only tests. Compile only marked
C++17 examples. When dependency-level execution is requested, also run
`vault-runtime` and report its executed-block count. Run the package builder
and inspect its ZIP listing before delivering an export. Keep generated reports
and caches outside `/notes`.

## Handoff Boundaries

- `$obsidian-vault-organizer` owns reusable vault link, duplicate, navigation,
  and note-quality methods.
- `$ppt-to-md-for-obsidian` owns local courseware and research-paper PDF
  extraction plus source-backed note methods.
- `$algorithm-job-notes-for-obsidian` owns the nine-direction taxonomy,
  algorithm-job route checks, marked C++ examples, and the reviewed
  dependency-backed Python runtime marker.
- The singular `/agent` directory owns Solvenotes execution order; this Skill
  owns the reusable external maintenance implementation.

## Bundled Resources

- `references/maintainer-operations.md`: Bash profile commands, candidate validation, locks, and requested exports.
- `references/maintenance-review.md`: semantic review, source locators, numerical results, and evidence reconciliation.
- `references/platform-workflow.md`: host-independent execution, output profiles, and portable export preparation.

The `scripts/` directory is the source of the external-vault maintenance gate,
the `tests/` directory covers its behavior, and `references/validation.md`
records the project-specific validation boundary. No copy of these resources
belongs inside `/notes`.
