# Solvenotes Profile

Use this reference only when the target vault or repository clearly follows solvenotes-style conventions, for example local guidance names solvenotes or project validators define the profile.

## Guidance Boundary

- Inside the Solvenotes vault, the established local convention designates root `AGENT.md` as the project guidance file. Detailed project rules live in `solvenotes/agent/`, alongside the vault rather than inside it. Codex does not automatically load `AGENT.md` by that filename unless configured as a fallback; do not create `AGENTS.md` just to make this convention load automatically.
- Do not create `notes/agent/`, treat it as note content, or add ordinary Obsidian navigation links to project-rule pages.
- Read applicable `AGENTS.md` and `AGENTS.override.md` files, then follow their references. Also read the vault-root `AGENT.md` as required by the Solvenotes convention, then follow any repository-level rule files it explicitly points to.

## Quality Checks

- Keep backups, temporary audit ledgers, machine-readable audit output, and reviewer reports outside the vault.
- In the current Solvenotes workspace, prepare any needed `source_manifest.md` under the task's `RUN_TMP`, set `SOLVENOTES_MANIFEST_ROOT` explicitly, and remove it at handoff; do not create or reuse sibling `vault_sources`. Use `vault-basic` for routine local checks and `vault-full` only with that temporary manifest. Other vaults follow local policy. Reject roots inside Notes, including symlink resolutions. Synthetic public fixtures may use `fixtures/vault_sources`.
- Resolve manifest note targets against the corresponding Notes directory. Preserve source paths and types, extraction methods, unit counts, mapping targets, status, dates, example evidence, and OCR/blank/visual limits. Keep `source_files`, source URLs, and page/slide markers in the learning notes.
- Missing, unreadable, or empty required external manifests make provenance and source-coverage status FAIL/unavailable, never an empty PASS. They do not prevent independent factual verification against adequate authoritative evidence; report source fidelity and correctness separately. Mapping ranges do not prove per-unit semantic or visual verification.
- Do not create or update `99_内容覆盖审查.md`, `coverage_audit`, `vault_audit`, or other audit/report notes in Solvenotes. Remove stale navigation to legacy audit pages when cleaning them up.
- Generated review pages, example indexes, and concept indexes should follow the project’s existing filenames and validators; temporary coverage ledgers remain outside the vault.
- Do not place page-level coverage dump sections into ordinary study notes.

## Frontmatter And Local Scripts

- Preserve required solvenotes frontmatter fields such as `course`, `note_type`, `source_files`, `coverage`, and `last_checked`.
- Preserve special paper/link fields such as `title`, `source_url`, `source_type`, `created`, and `status`.
- Add `aliases` and `tags` only through local sync scripts when they exist.

## Link Coverage During Cleanup

- In strict study-note cleanup, do not delete `相关：`, `关联阅读`, `## 相关导航`, or similar link blocks until useful wiki links have been migrated inline or into a short explained `知识链接` section.
- Before and after broad note cleanup, compare wiki-link coverage against a baseline from Git history or `scripts/link_inventory.py`.
- Report total link count, per-directory link deltas, and the files with the largest losses.
- Treat unexplained large link loss as a regression even when `broken_links` is zero.
- When removing a stale navigation/report link, classify it as stale, unrelated, duplicate, or replaced.
- Preserve links to prerequisite concepts, follow-up chapters, source chapters, concept indexes, formulas, examples, or comparison methods.
- Avoid tail `## 知识链接` dumps and large one-line related-link clusters. A `关联阅读` link should sit near the paragraph that mentions the same concept, formula, method, dataset, metric, or failure mode.

## Course And Review Repair

- Finish and validate one course directory before moving to the next.
- If a course lacks source materials, report source fidelity/coverage as unavailable, but continue independent factual checks against suitable authoritative sources when available.
- After rewriting chapter notes from sources, rebuild course overview and review pages from repaired chapter content.
- For software examples, show the data layout and one concrete input. Compare the slide's shorthand with the documented signature, including default settings, return values and units. Check whether a second column holds a total or a remainder, and whether an interval output is an endpoint or a distance. Use the same fixed example for comparisons across tools.
- When a strict check flags a technical term, read its sentence before editing. Keep meaningful terms such as parameter placeholders with a concrete example. Retain warnings about unfinished prose elsewhere on that line and respect custom patterns.
- When a command has two named arguments, pair each one with a concrete value. For `scene load <user> <zone>`, substituting `alex` and `harbor` gives `scene load alex harbor`. In a count, show the value being filtered and the unit. Excluding the sentinel −1 from `[4, 4, −1, 9]` leaves three rows and two distinct IDs. Preserve the distinction and review any unfinished illustration on the same line.
- In a mask or sequence example, label the first position and name the selected indices before giving a score. With one-based indexing, “前景占位置 2、4” corresponds to `[0, 1, 0, 1]`. Predicting positions 1 and 4 gives one match in a union of three positions. Specify what happens if both selections are empty. A reminder such as “插图先占位置” still needs review.
- For a stack trace, state which symbols take up slots and whether each one carries a value. With `[left, item, right]` on a symbol stack, replacing three entries with a single group moves the top back by two. The value comes from the middle entry. Check both the new top and the copied value. Preserve technical wording such as “分隔符也占位置” while keeping a nearby “图先占位” visible to the reviewer.
- In multimodal examples, identify the data behind each placeholder token. Two clips can have identical prompt IDs while supplying different audio features. Ask which part of the model first reads those features. Before reusing a prefix, verify all inputs that can affect its cached states. Keep technical terms such as “音频占位词元” and check adjoining prose for unfinished content.
- Trace text spans through normalization and redaction. Give the unit, indexing origin and end convention. In the synthetic string `AB runs`, replacing `AB` with `*` moves `runs` from `[3,7)` to `[2,6)` in zero-based code points. Map the result back and compare the original slice. If an interior boundary was lost, say so. Use fictional inputs and keep private mappings out of shared examples.
- Trace a padded input through both the forward computation and the loss. For instance, centering 1 and 5 on their mean gives −2 and 2. Include a padded zero in the mean and the same two rows become −1 and 3. Excluding the extra loss later leaves those changed values in place. Ask which statistic first saw the extra row. Keep terms such as “屏蔽占位输入” where the masking operation is explicit.
- In an evaluation example, show which rows are synthetic and when a mask excludes them. For example, adding a zero to the valid values 3 and 5 changes the unmasked mean from 4 to 8/3. Keep the technical term in “屏蔽占位样本” and still flag an unfinished “图先占位” in the same sentence.
- Before copying a numerical result across source versions, chapters, or review pages, verify that the problem statement, data, symbols, and source version match. A shared heading or topic name is not evidence that the result is the same.
- When a chapter title, source boundary, or scope changes, update the course overview, short review page, detailed review page, and local navigation that repeats that title.
- Preserve old wiki-link entry points with short bridge notes when a renamed note may still be referenced.
- Treat unrelated-domain formula explanations, such as project earned-value terms in architecture notes or transaction/deadlock text outside database/OS context, as source-mismatch residues and replace them only after checking source material.

## Solvenotes Validation

- For strict cleanup, run `scripts/check_vault_quality.py --strict-study --profile solvenotes --forbid-report-notes` separately on each affected course directory, not on the vault root where legitimate course pages reuse filenames.
  - Solvenotes rejects legacy `99_内容覆盖审查.md` and audit/report note types even if the generic `--allow-formal-coverage-audits` flag is supplied. A typed sibling manifest does not create an exception.
- A course may contain a nested topic that local guidance treats as an independent validation root. Pass repeatable `--skip-dir` values for those exact root-relative directories, then validate each nested directory separately.
  - Use the canonical directory-entry spelling for every path component.
  - Reject absolute paths, parent traversal, missing paths, non-directories, internal or external symlink components, and non-canonical letter case or spelling.
  - Never canonicalize an alias or use substring or basename matching.

  For the independently validated `计算机视觉/图像Raw域去噪` topic, run both commands:

  ```bash
  python3 scripts/check_vault_quality.py --strict-study --profile solvenotes --forbid-report-notes --skip-dir 图像Raw域去噪 /path/to/notes/计算机视觉
  python3 scripts/check_vault_quality.py --strict-study --profile solvenotes --forbid-report-notes /path/to/notes/计算机视觉/图像Raw域去噪
  ```

- Prefer local project validators over bundled generic scripts. A typical solvenotes-style subset may include `check_links.py`, `check_frontmatter.py`, `check_headings.py`, `check_markdown_tables.py`, `check_all_notes.py`, the external maintainer `check_source_coverage.py` using the resolved manifest root, strict source-file checks, and repository hygiene/package checks.
- Before upload, run `git status`, stage only intended files, and leave unrelated dirty files untouched.
