---
name: obsidian-vault-organizer
description: Use when the starting point is an existing Obsidian vault or Markdown note collection from GitHub, Notion export, or Logseq and the task is cleanup, broken-link repair, duplicate merge, navigation, validation, platform migration/export, or note-quality improvement; Chinese triggers include vault整理, 断链修复, 逐句审校笔记, 改成独立可学的笔记, 合并重复笔记, 笔记迁移, 导入Notion, Logseq整理. Use $algorithm-job-notes-for-obsidian when algorithm-job direction taxonomy, JD routes, or interview evidence is in scope; use $ppt-to-md-for-obsidian for local courseware or research-paper PDF extraction, $web-course-notes-for-obsidian for URL collection, and $notes-to-scientific-ppt when the main goal is a PPTX deck.
---

# Note Collection Organizer

## Runtime And Output Profile

Read `references/platform-workflow.md` before choosing tools, paths, or output syntax. Resolve `SKILL_ROOT` from this `SKILL.md`; execute bundled scripts by absolute path with the available Python interpreter. Treat `$skill-name` references as skill identifiers and use the active host's supported invocation or file-reading mechanism.

Preserve an existing collection's conventions. For a new collection without a requested platform, use portable Markdown; support Obsidian, GitHub Markdown, Notion import preparation, and Logseq Markdown preparation through the documented profile. Resolve platform-specific links and attachments explicitly. A prepared import is not a completed upload or native synchronization.

## Goal

Organize an existing Obsidian vault or Markdown note collection into a coherent note system without damaging source materials. Preserve local conventions, improve navigation, repair links, merge duplicate notes, and turn rough notes into usable study or research material.

Use this skill for vault-first work. If the main task is extracting local PPT/PPTX/PDF courseware or a research-paper PDF for a source-backed paper note, use `$ppt-to-md-for-obsidian` instead.

When a target vault follows solvenotes-style conventions, read `references/solvenotes-profile.md` before strict cleanup or project-specific validation. Follow the current workspace rules for temporary provenance records and validation profiles. Keep private mappings outside Notes and the public Skills repository, and preserve `source_files`, URLs, and page/slide markers in learning notes. Missing required source records make provenance and coverage unavailable; independent factual verification may still proceed against authoritative sources. Report those results separately. Other vaults retain their local provenance layout.

## Handoff Boundaries

Use this skill when the task starts from existing notes: cleanup, repair, merge, navigation, validation, platform migration, or note-quality improvement. If algorithm-job direction taxonomy, JD categories, or interview routes are being changed, hand off to `$algorithm-job-notes-for-obsidian` first. If extraction from local courseware or a local research-paper PDF is still the main task, switch to `$ppt-to-md-for-obsidian`; if public web source collection is still required, use `$web-course-notes-for-obsidian` first and hand off after a permitted file becomes local.

## Dry-run Mode

When the user asks for a dry run, audit and report planned edits only. Include broken links, duplicate note stems, proposed merges, proposed renames, source files that should stay read-only, and validation commands to run. Do not modify files until the user approves the plan.

Keep backup copies, backup directories, audit notes, coverage notes, and report Markdown files outside the vault by default. Create an in-vault artifact only when the user explicitly requests one or local guidance requires it. Use the chat response, git diffs, and validation output for ordinary audits. When deleting a previously generated report, remove stale links to it.

The Solvenotes profile is stricter: its legacy audit/report pages stay forbidden even if the generic `--allow-formal-coverage-audits` compatibility flag is supplied. Keep task-level source limitations in temporary review records, and preserve lasting claim-specific limits in the learning note or its source metadata.

For dry-run audits and broad cleanup, run `scripts/link_inventory.py` before editing when the vault is local. Keep the baseline outside the vault unless the user explicitly asks for a file artifact inside it. After cleanup, rerun the inventory and compare total link count, per-directory link counts, and the files with the largest link-count drops before claiming link coverage was preserved.

## Quick Start

1. Resolve the vault root, source-material boundaries, local guidance, and requested edit scope.
2. Audit links, duplicate note stems, empty files, conflict markers, and local navigation before editing.
3. Build an edit plan that separates source safety, note cleanup, link repair, and generated review-page updates.
4. Apply the smallest coherent set of vault edits, preserving local naming and useful cross-links.
5. Run link and quality validation before claiming the vault is organized.

## Evidence And Assumption Gate

Treat existing notes, local guidance, source files opened in the current task, git history, and validator output as evidence. Mark source-consistency claims as assumptions unless the corresponding source material was opened or extracted. If the original is unavailable, distinguish what can still be checked by derivation or independent authoritative evidence from what cannot be attributed to the original.

## Workflow

Read `references/organize-workflow.md` for source boundaries, merge/rename decisions, semantic review, and the validation sequence.

1. Inventory the collection and capture link coverage before broad cleanup with `scripts/link_inventory.py`.
2. Read candidate notes fully; merge unique explanations and provenance before removing redundant content.
3. Update inbound links, navigation, aliases, and metadata together when moving or renaming a note.
4. For sentence review or self-study edits, apply the [study review procedure](references/organize-workflow.md#study-review). Preserve the reader’s language and useful cross-links.
5. Validate before finishing: compare the link inventory, run `scripts/check_obsidian_links.py` and applicable quality checks, and inspect changed prose. A clean link count does not establish factual correctness.

For a platform migration, export to a separate destination with the profile workflow before changing the original collection. Resolve ambiguous targets and review platform-specific syntax before delivery.

## Quality Bar

Good vault organization should make the note system easier to navigate without hiding source provenance or local conventions. The final vault should have clear entry points, stable filenames, useful cross-links, no accidental source-file edits, and no new duplicate same-topic notes.

Avoid generic study templates, empty boilerplate sections, report files masquerading as notes, broad rewrites unrelated to the request, and moving source materials into the vault without explicit permission.

## Output Contract

Name the selected output profile and any import/rendering checks actually completed. Distinguish generated files from files imported into an application.

The final response should include:

- vault path and scope that were actually inspected,
- files created, updated, merged, renamed, or intentionally left untouched,
- source-file safety status, especially if source materials were found near notes,
- validation performed, including link and quality checks when run,
- unresolved broken links, duplicate candidates, naming conflicts, or local-guidance assumptions.

For dry-run work, clearly separate proposed edits from applied edits and do not claim changes were made.

## Bundled Resources

- `references/organize-workflow.md`: merge and rename workflow, source boundaries, and before/after validation.
- `references/platform-workflow.md`: host-independent execution, output profiles, and portable export preparation.
- `scripts/check_obsidian_links.py`: check Markdown links and Obsidian wiki links while ignoring fenced and inline code.
- `scripts/check_vault_quality.py`: check empty files, conflict markers, unbalanced fences/math, duplicate note stems, template residue, generic strict-study link placement, optional solvenotes profile residue, fail-closed Solvenotes legacy audit pages, and custom pattern files.
- `scripts/link_inventory.py`: inventory Markdown, wiki, and external links by file and directory for cleanup before/after comparisons.
- `scripts/extract_presentation_text.py`: extract partial PPTX and legacy PPT text hints into temporary files with explicit non-OCR, visual, and speaker-note coverage limits.
- `references/project-vault-workflow.md`: path discovery, local guidance loading, and editing boundaries.
- `references/obsidian-style.md`: note writing, formulas, links, navigation, and review page style.
- `references/validation.md`: lightweight validation checks for vault edits.
- `references/solvenotes-profile.md`: optional solvenotes-style cleanup, link-coverage, and validation profile.
