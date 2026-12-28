# Changelog

All notable changes to this repository are documented here.

## Unreleased

- Recognize paired command arguments and counts after excluding sentinel values in both study-note checks. Keep adjacent draft warnings and custom patterns active.

- Add an optional `--check-source-files` check for web lessons that share sources. Compare each page’s declared URLs with its Markdown citations and confirmed manifest rows. Include a worked career exercise and replay guidance for game examples.

- Preserve indented lines inside display math in both formula checks. Extend optional math review to flag a delimiter command joined to the next variable, with its line number.

- Check wiki links to headings and block IDs in both vault checks. Resolve the note first so a heading in a different note cannot hide a broken link or an ambiguous name.

- Flag slide numbers for embedded and linked OLE objects in both PPTX extraction backends and the pipeline manifest. Include captions and a worked check for conflicting table cells in the review workflow.

- Record direct document and spreadsheet links without parsing attachments as HTML. Preserve unlabelled downloads in learning resources. Add worked checks for effective dates, comparable figures and superseded course material.

- Add `--per-link-source-url` to check reading lists against each detail note's primary source. Cross-references in indexes and other lessons can no longer hide a missing note in this mode. Both matching modes read each note once.

- Add optional numeric input review to the read-only Python inventory. Locate scalar type references and object conversions, then test whether unit-bearing values can be mistaken for counts or labels.

- Catch repeated fragments after unmarked TeX equations. Add optional formula review with line numbers and flag ambiguous Chinese dimension divisibility for manual review. Keep hypothetical correctness clauses separate from adjacent claims. Add fixed-input checks for rounding before a decision and for layout conversions.

- Match web URLs in note metadata to linked web manifest rows. Frontmatter sync now keeps these URLs and respects nested manifests. Local file checks ignore web titles formatted as code.

- Resolve algorithm scanner inputs strictly on both command lines, including Python 3.13 and later. A missing root, file or link loop now produces a diagnostic on stderr and exits with status 2. A valid directory with missing entries still returns a structured report and status 1.

- Flag isolated dollar signs inside display equations when missing delimiters merge neighboring blocks. Keep escaped dollar signs and inline expressions in text valid.

- Share contextual checks for technical terms across course and vault validation. Keep warnings in adjacent clauses and table cells. Recognize a reading map when checking a series with paired reviews.

- Recognize link-only practice lists and distinguish sample identifiers from example labels. Keep explicit problems and mixed lists in the worked-example review.

- Flag PDF pages where printable glyph codes may obscure the original text. Preserve page content and identify affected pages in extraction and pipeline results.
- Recognize Chinese references to a guarantor’s ability to pay while keeping adjacent assertions under review.

- Distinguish a denial of a necessary relationship and financial nouns from assertions of certainty. Keep adjacent promises visible in the language review.

- Add an opt-in recovery path for legacy slides with a zero persistIdSeed. Validate the directory, work on a temporary copy and compare slide counts before publishing the conversion.

- Recognize a LaTeX row break immediately followed by a command in multirow math. Keep warnings for doubled escapes inside and outside matrices.

- Treat explicit lists of numbered positions as worked examples in the Solvenotes study check. Keep incomplete lists, editorial reminders, other warnings and user patterns visible.

- Flag PDF pages where large images accompany readable text. The extractor keeps captions and reports page numbers in the Markdown and pipeline manifest. The check uses image placement during pypdf text extraction.

- Distinguish tokens taking up space on a stack from unfinished text in the Solvenotes study check. Preserve other warnings on the same line and explicit user patterns.

- Preserve column positions in PPTX tables, including empty cells, repeated rows and line breaks inside cells. Both readers emit numbered rows with JSON arrays, and the cleaner processes each cell independently.

- Flag slides where flattening PPTX text can hide raised or lowered symbols. Both extraction backends and the pipeline manifest now identify the slide numbers.

- Check direction columns and priority cells in coverage matrices. Explain how a topic can have a different priority for a specific task.

- Recognize masked padding inputs in the Solvenotes study check. Keep nearby draft markers visible and illustrate the effect of padding on batch statistics.

- Report explicit skips in reviewed Python examples separately from completed blocks. Add `--fail-on-skip` for checks that need every step.

- Recognize multimodal placeholder tokens in the Solvenotes study check. Keep nearby draft warnings and demonstrate when equal token IDs can represent different inputs.

- Distinguish redaction placeholders from unfinished prose in the Solvenotes study check. Show how to trace a span back through a replacement.

- Add worked checks for equivalent units, decision counters, sampling paths and the meaning of returned scores in numerical examples.

- Route mathematical uses of 几乎必然 to a probability-one review. Keep separate engineering claims subject to strict checks.

- Check repeated Chinese guarantees separately. Keep an explicit denial from hiding a neighboring claim, with the full sentence retained for review.

- Detect literal paragraph separators between Chinese sentences in study notes. Preserve escape sequences in Markdown code examples.

- Add a read-only fence inventory for checking final Markdown examples against reviewed inputs, including repeated SQL blocks and notes that mix several languages.

- Add worked checks for supervision boundaries, duplicate ranking results, purchase attribution and historical replay in the algorithm job guide.

- Distinguish masked padding samples from unfinished prose in the Solvenotes study check. Keep adjacent warnings and custom pattern matches visible.

- Keep explicit conditional conclusions available for review in the Chinese certainty checker. Preserve the strongest finding when a later clause makes an unsupported claim in the same sentence.

- Added `--list-marked` for a static inventory of Python examples without runtime probes or execution. Documented fixed-input checks for numerical claims and ways to review examples when training is outside scope.

- Explain how to verify editable spreadsheet examples from the published formulas, including input boundaries, fill ranges, cached values and independent checks.

- Document a temporary LibreOffice font fallback for missing characters, a worked comparison of element and byte offsets, and checks for links that open the wrong section of a paper.

- Flag PDF pages with no extracted text or one heavily repeated line, even when the document has a high character count. Keep original page text and include the affected page numbers in the pipeline manifest.

- The MAP terminology test now accepts explicitly quoted course wording alongside the standard expansion. It still checks for unqualified alternate definitions elsewhere in the note.

- Added an optional review for ambiguous vertical bars in inline math in Markdown tables. The existing table checks keep their output and exit status.

- Added a procedure for checking a PDF chart against its visible annotations, individual images and numerical bounds. It includes a worked example using fixed values without training a model.

- Recognize assurance grades and standalone list entries in Chinese prose. A noun such as 质量保证 no longer hides a separate promise in the same sentence.

- Distinguish parameter examples from unfinished study notes. A formatting example no longer suppresses a warning in the following sentence.

- Detect table rows detached by blank lines, skip fenced examples, and keep diagnostics on the original source lines. Added guidance on verifying examples under resource limits.

- Updated the course and maintenance review guides to keep slide claims, later evidence and the reason an answer changes together.
- Added slide numbers for embedded EMF and WMF images to PPTX extraction and pipeline review warnings. The XML fallback now follows a complete presentation order after slides are rearranged.

- Checked direction ID and label pairs in the algorithm skill, key maps and tagged learning paths. Added regression tests for swapped labels, missing or repeated rows and unrelated notes.

- Flagged invisible control codes in extracted PDF formulas and kept previously readable page positions during dense-text fallback.
- Recovered paired UTF-16 surrogates in PDF text and added backend retries and page-specific warnings for damaged characters in the extracted text and pipeline manifest.
- Renamed the GitHub repository to `solvenotes-skills`, updated the install links and CI badge, and accepted either GitHub origin for Notes lock updates.
- Added explicit Codex, Claude Code, DeepSeek Harness, CodeBuddy/WorkBuddy Code CLI, WorkBuddy desktop, and generic installation targets, with identical install/update arguments, project scopes, documented environment overrides, and retained legacy Codex defaults.
- Separated the AI host from the note-output profile. All six skills now share host-independent execution guidance, portable Markdown defaults for new notes, and explicit Obsidian, GitHub, Notion-import, and Logseq file-graph boundaries.
- Added a standalone note exporter to every skill: source-preserving copies, resolved relative links, referenced attachments, code/math preservation, deterministic diagnostics, strict/dry-run behavior, and protection against ambiguous links, path escapes, and incompatible path collisions.
- Shortened main skill instructions and moved detailed source-review and project-maintenance procedures into directly linked references while preserving existing IDs, academic correctness checks, and Solvenotes-specific contracts.
- Added portable installation/export regressions to the Linux, macOS, and Windows CI paths, plus fresh-agent evaluation tasks and a dated record distinguishing script checks from actual native-client/application trials.
- Reorganized the user guide around task selection, client installation, and note-platform output; retained detailed script and validation references and cited primary compatibility sources.
- Corrected web-source relative-link resolution to use the actual fetched location, reconciled discovered resource status with direct access evidence, and clarified concise partial handoffs when supplied pages contain no teaching content.

- Rejected algorithm-scanner input paths containing symbolic-link loops with a concise error and exit code 2, with regressions for both direct and maintainer entry points, text/JSON modes, and path-resolution exception variants.
- Preserved backslashes and escaped pipes when collecting web manifests, rejected malformed source tables instead of dropping resources, and limited inaccessible-resource exemptions to explicit, consistent access states.
- Extended algorithm-route validation to nested Markdown notes and case-insensitive Markdown extensions while keeping canonical direction entries at the algorithm folder root.
- Restricted vault-quality tooling exclusions to root-level directories, retained cache exclusions at every depth, and checked nested study folders and uppercase Markdown files without following symlinks.
- Reported scanned Markdown counts and excluded paths with reasons in both scanners and the maintainer adapter, failed explicitly on directory traversal errors, and declared the Markdown parser test dependency for root and courseware checks so cross-parser tests run in fresh development environments.
- Corrected the documented courseware pipeline command for repository-root execution, moved example outputs under a task temporary directory, and added an executable regression for the documented command.
- Moved detailed sentence-review procedures into an on-demand maintainer reference, clarified local research-paper PDF routing, and separated editable PPTX skeletons from completed, visually reviewed presentations.
- Corrected the algorithm-job routing condition, documented every PDF extraction fallback, and aligned the web-note staging and direct-to-vault scaffold lifecycle with the command's actual behavior.
- Treated a PDF/PPT path in an example table's source column as complete traceable provenance, instead of requiring an additional legacy prefix for the same row.
- Accepted Markdown example tables with optional outer pipes and resolved topic, explanation, and provenance cells from the header instead of fixed column positions.
- Replaced an internal generated-example label with reader-facing provenance wording, taught the example gates to accept substantive natural table explanations without a fixed `解析` label, and stopped the default-staging test from leaving temporary collections behind.
- Added the missing standalone license to `solvenotes-vault-maintainer`, enforced a license in every installable package, and documented examples as optional supporting resources.
- Made example provenance fail closed, removed table/narrative double counting, and added negative tests for unlabeled or ambiguously labeled examples.
- Routed maintainer caches, online reports, and default packages through the task temporary root; corrected cross-platform staging help and removed unused placeholder examples from the install payload.
- Rejected non-finite or non-positive validation timeouts in shared helpers, the root validator, and C++ example execution so invalid configuration cannot disable the bounded execution contract or leak a traceback.
- Raised the marked C++ example timeout from 5 to 15 seconds so cold CI compiler startup does not create false failures while genuine hangs still fail closed.
- Corrected the Notes-CI/export boundary, made candidate package verification explicit opt-in, required separate authorization before installed-mirror writes, and documented one task-specific temporary directory with exact cleanup.
- Documented fast-forward-only source updates, replaced an installed-mirror dry-run command that fails on existing destinations, and completed the validation/runtime dependency table.
- Made the workspace guidance gate reject Notes workflows that expose package mode or invoke vault/workspace package entry points, preserving the local-learning and GitHub-backup boundary.
- Made local Markdown and wiki-link validation resolve relative paths and heading anchors (including Chinese, encoded, and duplicate headings) while ignoring fenced-code pseudo-links and external URLs; kept the standalone link inventory compatible with the shared parser and improved sibling-root command diagnostics.
- Bounded captured validation output with early process-tree termination, hardened PDF extraction with stable input snapshots and page/text budgets, and corrected algorithm-route rejection handling for prose and negative table columns.
- Fixed Web staging dry-runs, control-character titles, local-source symlink handling, algorithm route/frontmatter diagnostics, C++ compile timeouts, direct courseware input safety, PPTX visual-coverage warnings, naturalness sentence detection, semantic example counts, and installed provenance schema/commit-tree verification.
- Unified Doctor and validation entry points around one profile contract, added fail-fast dependency preflight, and introduced deterministic Notes-package manifests with independent archive and sidecar verification.
- Corrected CommonMark inline-link and code-span boundaries across LF, CRLF, and CR; hardened cross-platform root-relative path validation; preserved Windows paths, regexes, and LaTeX in web manifests; and required independent per-resource web-note ownership.
- Hardened paper-note local source ownership to require exact regular non-symlink files in both frontmatter and body references, and tightened validation of the official `agents/openai.yaml` dependency schema.
- Moved reusable skill command examples into root-level documentation and removed skill-local README files so installable packages contain only agent-needed resources.
- Tightened strict source coverage to require canonical source paths, independent frontmatter/body page evidence, topic ownership checks, numeric chapter markers, and outside-root symlink rejection; manual-review markers are classified explicitly.
- Added PPTX package/python-pptx reopen and slide-count verification, fixed-title overflow rejection, and optional LibreOffice/Poppler render checks for real deck smoke validation.
- Made vault inventories exclude guidance/tooling/cache Markdown by default, made install dry-runs report per-file added/changed/stale state without pruning, and upgraded CI/local validation to full Ruff.
- Added `web-course-notes-for-obsidian` for course video websites, PPT/slide websites, book websites, and mixed online learning resources.
- Added web source manifest collection, examples, tests, and CI validation for the new skill.
- Added cross-platform install, update, validation, and development documentation for macOS/Linux shells and Windows PowerShell.
- Added Windows-aware LibreOffice discovery, platform-neutral temporary directories, Windows-style `file://` URL normalization tests, and macOS/Windows CI coverage.
- Pinned development pytest dependencies below 9.0 and kept platform-specific LibreOffice paths as raw strings so Python 3.9 and Windows validation paths remain installable and stable.
- Updated GitHub Actions checkout/setup-python actions to v6 and declared read-only contents permission for validation jobs.
- Forced UTF-8 output for validation CLIs that print Obsidian paths, avoiding Windows non-UTF-8 console failures.
- Decoded subprocess output as UTF-8 in test helpers so Windows CI can assert validator output containing Chinese paths.
- Added direct web-resource note creation so URL inputs can be classified into an existing notes folder, create `source_manifest.md`, and add detailed Obsidian note scaffolds.
- Forced UTF-8 output for web source and note-creation CLIs so Windows can print Chinese note paths.
- Strengthened the web note workflow so generated URL notes use detailed vault-style scaffolds and must be expanded from source content before final delivery.
- Added `notes-to-scientific-ppt` for turning Obsidian or Markdown notes into detailed, vivid, research-rigorous PPT deck briefs and slide plans.
- Improved `notes-to-scientific-ppt` with mode routing, evidence ledgers, and draft slide backlogs inspired by public skill patterns for trigger clarity, progressive disclosure, and deterministic helper scripts.
- Refined notes-to-PPT draft slide proof objects so formula, method, evidence, and limitation sections get role-specific visual guidance.
- Added public-skill-inspired output contracts, handoff boundaries, and validation expectations across all four skills, plus regression coverage to keep those contracts present.
- Added quick starts and evidence/assumption gates across all four skills, with tests that keep those public-skill-inspired workflow guardrails present.

## v0.1.0 - 2026-05-26

- Initial public skill collection with `ppt-to-md-for-obsidian` and `obsidian-vault-organizer`.
- Split courseware conversion from vault-only organization.
- Added skill-local README, LICENSE, validation, examples, references, and OpenAI metadata.
- Added root install, update, self-check, and full validation scripts.
- Added shared Obsidian link-checker synchronization validation.
- Added vault quality and course-note output checkers.
- Added fixtures, before/after examples, non-course examples, compatibility docs, safety docs, and contribution guidance.
