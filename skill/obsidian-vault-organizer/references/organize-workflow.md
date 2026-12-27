# Note collection organization

Read before changing links, moving notes, merging topics, or performing a broad audit. Resolve all `scripts/` paths from the skill directory; keep the target format chosen in `platform-workflow.md`.

## Contents

- [Workflow](#workflow)
- [Common Tasks](#common-tasks)
- [Study review](#study-review)

## Workflow

1. Resolve the project, vault, and source boundaries.
   - Identify the vault from explicit paths, `.obsidian`, notes-like directories, or dense Markdown collections.
   - Identify source materials separately from notes.
   - Treat source files as read-only unless the user explicitly asks to rename, move, delete, or reorganize them.
   - For source-consistency claims, build a source-to-note map first. Do not claim a note is source-consistent unless its corresponding source file has been opened or extracted in the current task. If local courseware or its manifest is absent, report source coverage as unavailable and continue independent factual checks against suitable authoritative sources; keep those conclusions separate from source fidelity.
   - When course-note source checking requires PPT/PPTX text and no dedicated converter skill/tool is available, use `scripts/extract_presentation_text.py` to create temporary source text for comparison. Its output begins with extraction metadata and is only partial text evidence: it performs no OCR or complete visual/layout inspection, and speaker-note coverage is absent or unreliable. Keep the metadata separate from source text, and use the extracted hints for manual note repair, not as an automatic note generator or a complete-coverage claim.

2. Load local guidance before editing.
   - Read the active host/project instructions and referenced rules. Read a custom `AGENT.md`/`agent.md` only when the user or workspace explicitly designates it; do not assume another host uses Codex instruction discovery.
   - Read relevant files under `agent/` when local guidance points to them.
   - Read nearby overview pages, indexes, and existing note examples.
   - Apply the user request and active project guidance before generic defaults.
   - See `references/project-vault-workflow.md` for path resolution and editing boundaries.

3. Audit the current vault shape.
   - Find navigation pages, orphan notes, broken links, self-links, duplicate topics, empty files, conflict markers, and leftover template phrases.
   - For broad cleanup, capture a pre-edit link inventory with `scripts/link_inventory.py --format json` or `--format markdown` so link coverage can be compared after edits.
   - Identify naming and numbering conventions before creating files.
   - Prefer updating an existing note over creating a duplicate.

4. Organize content.
   - Create or update overview/index notes only where they are useful.
   - Merge duplicate same-topic notes when the target is clear.
   - Keep course order, paper sequence, and concept hierarchy consistent with neighboring notes.
   - Put links where concepts first become relevant rather than dumping large link lists at the end.
   - When adding templates, learning paths, Bases instructions, or quality entry pages, treat them as navigation or workflow aids rather than course content.

5. Improve note quality. For strict or standalone study edits, use [Study review](#study-review) below.
   - Rewrite rough notes into explanations, not source dumps.
   - Preserve Chinese as the default language when the vault uses Chinese.
   - Keep standard English technical terms where appropriate.
   - Add formula variable meanings, assumptions, examples, failure cases, and boundaries when useful.
   - Preserve frontmatter fields that local scripts or Obsidian Properties rely on.
   - For course notes, process one source or one chapter at a time when the user requests strict checking; avoid broad mechanical rewrites that hide source-consistency errors.
   - When checking all courses, finish and validate one course directory before moving to the next. If a course lacks source materials, say that directly; do not claim source fidelity, but continue independent correctness checks where authoritative evidence is available.
   - Treat project-local standalone systems, such as concept indexes, research-method notes, or job-prep/topic notes, as independent note systems when local guidance says they do not mirror a source directory. Do not invent a source map for them; validate internal consistency, link integrity, and concrete explanations instead.
   - Keep generated review pages clearly labeled as review pages when they do not correspond to a single source file.
   - For paper notes, normalize substantial existing content into `## 可复现要点` and `## 失败边界` when the local review checklist expects those headings. Do not add empty headings. If code or checkpoint availability is not recorded in the note, state that limitation rather than guessing.
   - Remove generic filler, repeated section templates, stale cross-course links, and report-style audit prose from study notes.
   - Before and after broad cleanup, compare link coverage against a saved inventory when available. Treat unexplained large link loss as a regression even when broken links are zero.
   - When removing stale navigation/report links, preserve concept links that still support prerequisites, follow-up topics, formulas, examples, sources, or comparisons.
   - After rewriting chapter notes, update overview, review pages, and local navigation that repeat changed titles or scope. Before carrying a numerical result across versions or into review pages, confirm that the problem statement, data, symbols, and source version match; a shared heading does not establish that the results are interchangeable.
   - If a note or directory is renamed for clarity, preserve old wiki-link entry points with short bridge notes when the old path may still be referenced. Bridge notes must be explicit redirects to the new note, not duplicate content.
   - Treat unrelated-domain formula explanations as source-mismatch residues. Replace them only after checking the corresponding source.
   - See `references/obsidian-style.md` for style guidance.

6. Validate before finishing.
   - Prefer equivalent project-local validators; otherwise run `scripts/check_obsidian_links.py` for Markdown and Obsidian wiki links when the vault is local.
   - The bundled link checker masks fenced and inline code before scanning. Code-like double brackets outside code spans, such as R `x[[1]]` in prose, still need escaping/rephrasing. Run code-block regression tests when modifying the checker; ordinary vault edits require the selected link validation to pass.
   - Without equivalent project-local checks, run `scripts/check_vault_quality.py` for conflict markers, empty files, unbalanced block math, duplicate note stems, and leftover template text.
   - For strict cleanup, also run `scripts/check_vault_quality.py --strict-study --forbid-report-notes` on the affected note directory. Use `--profile solvenotes` only after reading `references/solvenotes-profile.md`, and use `--pattern-file` for project-specific residue lists.
   - Under `--profile solvenotes`, `99_内容覆盖审查.md` and `coverage_audit` report pages fail closed. The generic profile may use `--allow-formal-coverage-audits` for a different vault's typed legacy contract.
   - If a checked course contains an independently validated nested topic, pass its exact root-relative path with repeatable `--skip-dir` and validate that topic separately. Read `references/solvenotes-profile.md` for the exact-path and fail-closed rules.
   - Run the targeted residue scan over chapter notes, overviews, and generated review pages together. Review pages often preserve old formula snippets and cross-course links after chapters have been fixed.
   - Classify residue-scan hits before editing. Words such as "report", "audit", "review", or "template" can be legitimate course terms in software engineering, databases, security, CS231n, or project courses; remove them only when they are stale note scaffolding, not when they are part of the taught concept.
   - See `references/validation.md` for lightweight checks.
   - In repositories with local validators, prefer the local suite over bundled generic scripts.
   - Before upload, run `git status` in each affected repository, stage only intended files, and leave unrelated dirty files untouched. If both a notes repository and a skill repository changed, validate, commit, and push them separately.

## Common Tasks

- Merge newly written notes into an existing vault.
- Repair broken `[[wiki]]` and Markdown links.
- Build or update `00_课程总览.md`, `00_学习地图.md`, concept indexes, and review pages.
- Clean duplicated topic notes while preserving the better content.
- Reconcile note names, numbering, and cross-links after a course or project update.
- Audit a vault and report safe edits separately from source-file findings.

## Study review

Use this procedure when editing explanations for independent study or checking sentences against sources. Preserve the role of each page. A map should help someone choose where to begin, a chapter should teach a decision or mechanism, and a short review should retain the condition that makes a shortcut valid.

1. **Read the whole page, then check individual assertions.** Include factual headings, table cells, captions, formulas, commands and answer keys. Split a sentence if a fact, an inference and an instruction need different support. Keep literal code, source identifiers and math intact. For example, “the command exited successfully, so the output is correct” needs separate checks of the exit status and the requested result.
2. **Choose evidence for each assertion.** Check the original passage for attribution. For a disputed or consequential step, independently recompute the result, inspect the matching implementation and tests, or consult a second authoritative source. Compare versions, units, inputs and assumptions first. For a numerical table, read the caption, footnotes and dataset split alongside the row. Verify a suspicious superscript on the rendered page. A footnote number can merge with a sample count during text extraction. A summary derived from the chapter is not independent evidence. When a source is missing, retain the justified scope and name the remaining uncertainty.
   - For dated rules, compare the issuing notice, attached text and later changes. Identify the event that selects a version, such as the purchase date, and test the day before and the day a change applies. A deferred exception can have its own start date.
   - For forecasts, separate when the prediction was published, what period it describes, and which release supplies the outcome. Keep the original forecast visible. Align units and definitions before calculating the error.
3. **Read without following links.** Hide the solution and solve from the givens on this page. Restore the first missing definition, prerequisite, intermediate step or observable check where the reader needs it. Break long derivations into steps and protect bracketed arrays with math or code delimiters so they cannot turn into wiki links. Change one condition that could alter the answer and explain what changes and why. Distinguish self-written examples from the original. For procedures, include where to start, what success looks like and how to distinguish a plausible failure. Label predicted results separately from observed runs. Avoid inserting a stock exercise or a new heading into every page.
4. **Check the edited version.** Recompute from the final text, compare dependent examples, overview and review copies, and inspect links in context. Report what was read, what evidence was actually checked and which results remain untested. Counts of links, characters or headings cannot establish comprehension or factual coverage.
