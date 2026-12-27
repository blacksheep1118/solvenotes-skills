---
name: ppt-to-md-for-obsidian
description: Use when local PPT/PPTX/PDF courseware or research-paper PDFs need extraction into source-checked Markdown or Obsidian course or paper notes, including GitHub, Notion-import, and Logseq outputs; Chinese triggers include PPT转笔记, 课件转Markdown, PDF课件整理, 论文PDF笔记. Use $web-course-notes-for-obsidian for URL-first collection and $obsidian-vault-organizer for vault cleanup after drafting.
---

# Courseware And Papers To Notes
## Runtime And Output Profile

Read `references/platform-workflow.md` before choosing tools, paths, or output syntax. Resolve `SKILL_ROOT` from this `SKILL.md`; execute bundled scripts by absolute path with the available Python interpreter. Treat `$skill-name` references as skill identifiers and use the active host's supported invocation or file-reading mechanism.

Preserve an existing collection's conventions. For a new collection without a requested platform, use portable Markdown; support Obsidian, GitHub Markdown, Notion import preparation, and Logseq Markdown preparation through the documented profile. Resolve platform-specific links and attachments explicitly. A prepared import is not a completed upload or native synchronization.

## Goal
Convert local slide-based course material into explanatory notes in the selected platform format. For a local research-paper PDF, write a source-backed paper note that explains its research gap, method, evidence, reproducibility, and failure boundaries. Outputs should read as standalone notes with useful explanations, source links, and cross-links.

When writing into an existing project or collection, read the active host and project guidance and referenced rules. Load custom `AGENT.md`, `agent.md`, or `agent/` files only when the workspace designates them. Apply the user request and project conventions before generic defaults. Keep source files read-only unless the user explicitly asks to rename, move, or delete them. For vault-only organization work, use `$obsidian-vault-organizer`.

When updating this skill, edit its source. From the Skills repository root, run `python scripts/validate_all.py --skill ppt-to-md-for-obsidian`. Determine the actual installed skills root from the loaded skill location. Preview the update with `python scripts/update_installed_skills.py --skill ppt-to-md-for-obsidian --destination ACTUAL_SKILLS_ROOT --dry-run --prune --self-check`, then apply the same target without `--dry-run` only when the update is authorized. Use the available Python interpreter. Keep the selected client's install location and update it through the repository script.

When a target vault follows solvenotes-style conventions, read `references/solvenotes-profile.md` before validation or source-evidence work. For the current Solvenotes workspace, prepare any required `source_manifest.md` under the task's `RUN_TMP`, set `SOLVENOTES_MANIFEST_ROOT` explicitly, and remove it at handoff; do not create or reuse sibling `vault_sources`. Use `vault-basic` for routine local checks and `vault-full` only with that temporary manifest. Other vaults follow local policy. Reject a manifest root inside Notes, including symlink resolutions. Keep private mappings out of the public Skills repository. Preserve `source_files`, source URLs, and page/slide markers in notes. Missing required manifests are FAIL/unavailable, never an empty PASS. Solvenotes also forbids `99_内容覆盖审查.md` and `coverage_audit` pages.

## Handoff Boundaries

Use this skill while extracting local courseware or a research-paper PDF and drafting source-backed notes. For a paper PDF, verify the paper metadata and write a paper note; for courseware, preserve slide/page order and course coverage. Once notes have been drafted and the remaining work is only link repair, duplicate cleanup, navigation restructuring, or vault-wide validation, switch to `$obsidian-vault-organizer`. If the user starts from public URLs instead of local files, use `$web-course-notes-for-obsidian` first; hand off here only after a permitted PDF/PPT has become a local source file that needs extraction.

## Quick Start

1. Resolve source files, target note folder, local guidance, and whether the source is courseware or a research paper.
2. Extract or inventory the source with the bundled scripts before rewriting.
3. Build a source-to-note map for pages, formulas, and evidence; include examples and exam-scope terms for courseware when relevant.
4. Write or update notes only after coverage gaps and assumptions are explicit.
5. Run project-local link, note-quality, residue, example, and coverage checks before the final response; use bundled checks only when the project has no equivalent.

## Evidence And Assumption Gate

Treat slide/page text, visible titles, formulas, filenames, course order, and user-provided scope as evidence. Mark anything inferred from noisy extraction as an assumption, and do not present it as source coverage unless it has been checked against an extracted or visible source. For missing or unreadable source sections, report the gap and its impact on the output instead of silently filling it. For figure/table labels, nesting, units, dates, and footnotes, see [Source tables and model conditions](references/validation.md#source-tables-and-model-conditions).

For paper sources, verify the full title, author list, year, DOI when assigned, and venue or publication status from the paper itself or an official bibliographic record. Do not infer them from a filename, surrounding notes, search-result snippets, a citation in another paper’s reference list, or memory. Search snippets and reference entries are candidate locators only; they do not establish access to the cited paper or support its claims. Distinguish a dated arXiv preprint from a peer-reviewed venue when the source only supports the former. When citing paper PDFs, record differing physical/printed pages and check figure/table/equation IDs on the rendered page; verify source-code `#L` anchors against the raw file at its pinned commit.

## Source Review

Read `references/source-workflow.md` before drafting. Preserve each note's source ownership and traceable page/slide markers; review formulas, algorithm conditions, worked answers, and scoped claims semantically. Update affected chapter and review copies together.

Identify self-written teaching examples as `自拟教学例` and keep their reasoning and provenance clear. The older marker `自拟教学例：源课件未提供可独立还原的对应例题` remains accepted for compatibility. Keep temporary audit artifacts outside the learning collection; apply `references/solvenotes-profile.md` only to the Solvenotes workspace.

## Default Outputs

For a research-paper PDF, default to one substantive paper note plus links into existing navigation. Follow [Paper Notes](references/modes.md#paper-notes); course overviews and paired review pages apply only to courseware or explicit user requests. For each course directory, prefer this structure:

- `00_课程总览.md`, `00_学习地图.md`, or a local `00_*总览.md` or `00_*学习地图.md` variant as the navigation entry. A reading series with paired reviews can keep its `00_*精读地图.md` entry.
- Numbered chapter notes such as `01_绪论.md`, `02_知识表示.md`.
- `知识点详细版_含公式.md` as the full review page.
- `知识点精简复习版_含公式.md` as the fast review page.
- A self-contained `source_manifest.md` when multiple source files are involved or extraction order could be disputed. For Solvenotes, this is an external provenance deliverable, never a file in the course/topic note directory.
- For non-Solvenotes vaults only, an existing `99_内容覆盖审查.md` when local guidance or a validator requires that legacy artifact, following Audit Output Placement.

Keep the detailed review and concise review as two separate files. Do not replace the detailed version with the concise version. When an existing vault uses course-prefixed review pages, preserve that convention, for example `游戏数值策划知识点详细版_含公式.md` and `游戏数值策划知识点精简复习版_含公式.md`.
If the user explicitly asks for one exam review file instead of two review pages, keep the single file but make the overview link it and validate with `--allow-exam-review`.

## Workflow

1. Inventory files and existing notes; choose paper, course, or exam-review mode with `references/modes.md`.
2. Extract into external staging with the appropriate bundled extractor or `scripts/ppt_to_obsidian_pipeline.py`; preserve backend and page/slide coverage. Inspect figures, tables, and noisy or blank text separately.
3. Map source content to the intended notes. Check source facts and distinguish derived explanations and self-written examples.
4. Write complete explanations with defined symbols, assumptions, followable examples, and source locators. Use the chosen output profile for links and navigation.
5. Update course overviews and detailed/concise review pages when those outputs are in scope. A standalone paper note does not require course scaffolding.
6. Validate before finishing: run local or bundled link, structure, and source checks, then review semantic changes and synchronized copies. Adapt any generated wiki links to the selected output profile and check the final deliverable after the last edit.

Use the complete procedure in `references/source-workflow.md` for backend fallbacks, coverage ownership, source-root constraints, and validation flags. Passing structural checks does not establish visual coverage or correct scientific claims.

## Conversion Modes

Choose one mode before rewriting:

- Course notes: numbered chapters, course overview, detailed and concise review pages; paper notes: bibliographic identity, research gap, method, evidence, reproducibility, and paper-specific failure boundaries.
- Research group presentation: problem, method, experiment, limitation, and discussion.
- Exam review material: concept map, formula table, typical question patterns, and common mistakes.

See `references/modes.md` when the mode is ambiguous or the user asks for a specific output style.

## Configuration

Use `skill-config.example.yaml` as a starting point for repeatable conversions. It defines the source directory, output directory, mode, cleanup settings, LibreOffice conversion path, and Obsidian naming preferences.

## Quality Bar

Good notes should answer:

- What problem does this slide/topic solve?
- What are the core concepts and how do they relate?
- Which formula matters, and what does each variable mean here?
- What assumptions or failure cases should the learner remember?
- Which nearby notes should be linked for cross-course recall?
- Which source pages/slides supplied the topic, and where did the final note cover it?

Poor notes usually look like:

- direct slide dumps or long bullet lists without explanation,
- formulas without variable meaning or duplicated link blocks,
- course overviews that become too long to navigate,
- exam review pages that contain only generic answer patterns instead of course-specific derivations, examples, and decisions.

## Output Contract

Name the selected output profile and any import/rendering checks actually completed. Distinguish generated files from files imported into an application.

The final response should include:

- output folder, main note files created or updated, and source coverage by PPT/PPTX/PDF file, including extraction gaps,
- for courseware, detailed/concise review-page status and strict-depth thresholds; for paper notes, bibliographic verification and claim/source coverage,
- validation performed, including link, formula-fence, keyword, and applicable course-structure or paper-note checks, plus whether requested audit artifacts followed local guidance,
- repository/upload status when commit, push, or PR work was requested, and unresolved assumptions, noisy formulas, missing slides, or source files needing manual review.

If only a dry run or audit was requested, report planned changes and validation commands without writing notes.

## Bundled Resources

- `references/source-workflow.md`: extraction fallbacks, semantic correctness, coverage ownership, and detailed checks.
- `references/platform-workflow.md`: host-independent execution, output profiles, and portable export preparation.
- `scripts/extract_pptx_text.py`: extract ordered text, tables, and notes from `.pptx` files. Check the listed slides for OLE objects whose contents need separate inspection.
- `scripts/convert_ppt_to_pptx.py`: convert legacy `.ppt` files to `.pptx` with LibreOffice.
- `scripts/extract_legacy_ppt_text.py`: extract best-effort OLE/CFB text records from legacy `.ppt` files when LibreOffice conversion is unavailable or fails.
- `scripts/extract_pdf_text.py`: extract raw text from `.pdf` courseware or papers with backend fallback and extraction metadata.
- `scripts/check_obsidian_links.py`: check Markdown and Obsidian wiki links while ignoring fenced and inline code.
- `scripts/check_course_notes.py`: check course overview, review pages, empty files, conflict markers, template residue, and formula fences.
- `scripts/check_source_coverage.py`: check PPT/PDF source-file mapping, separate manifest/audit/note ownership evidence, sibling source parts, source-directory reconciliation, paper-note source ownership, page-level supplement index fields, source/generated example evidence, canonical source refs, chapter ownership, and hidden residue. Use `--strict` when the source root is available; it discovers same-name courses such as `cs231n` and reports unmapped source directories instead of silently omitting them.
- `scripts/clean_latex_from_ppt.py`: normalize formula and Unicode noise from slide extraction.
- `scripts/ppt_to_obsidian_pipeline.py`: run conversion, extraction, cleanup, and manifest creation.
- `references/obsidian-style.md`: local style guide for note writing and cross-linking.
- `references/validation.md`: lightweight validation checks for Obsidian Markdown outputs.
- `references/modes.md`: conversion mode guidance for paper notes, course notes, group presentations, and exam review.
- `references/solvenotes-profile.md`: optional solvenotes-style validation and generated-artifact rules.
