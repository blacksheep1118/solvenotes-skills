# Bundled Tools

For client-aware installation, use root `scripts/install_skill.py` and `scripts/update_installed_skills.py` with `--agent`; `--list-targets` lists the supported roots. For a source-preserving note copy, use `scripts/export_notes.py SOURCE --output DEST --profile markdown` (or another documented profile). Every installed skill includes the exporter and its parser dependencies. See [compatibility](compatibility.md) and [note platforms](note-platforms.md).


The web course notes skill includes:

- `collect_web_sources.py`: collect titles, descriptions, and learning-resource links from course video, slide, book, and mixed learning URLs.
- `create_web_notes.py`: classify URL collections in a temporary staging tree, write `source_manifest.md`, and create detailed note scaffolds for source-backed expansion; the collection-local `--publish` compatibility path is for other vaults. For Solvenotes, publish only completed notes and place the manifest in its external store.
- `check_web_notes.py`: validate source coverage, scaffold residue, entry/detail notes, and per-link note coverage.
- `validate_skill.py`: validate skill metadata and bundled-resource references.

The PPT skill includes deterministic helpers for the fragile parts of courseware conversion:

- `extract_pptx_text.py`: extract slide text, tables, and speaker notes from `.pptx`.
- `convert_ppt_to_pptx.py`: convert legacy `.ppt` with LibreOffice before extraction.
- `extract_pdf_text.py`: extract one stable PDF snapshot with `pypdf`, optional `pdfplumber`, and `pdftotext` fallback; reject oversized inputs, page counts, and extracted-text payloads.
- `clean_latex_from_ppt.py`: normalize formula and Unicode noise from extracted text.
- `ppt_to_obsidian_pipeline.py`: run source extraction, cleanup, and manifest creation.
- `check_obsidian_links.py`: validate Markdown and Obsidian wiki links.
- `check_course_notes.py`: validate expected course overview, review pages, template residue, and formula fences.
- `check_source_coverage.py`: enforce canonical source references and separate manifest, audit, frontmatter, and body page evidence in strict mode.

The vault organizer skill includes:

- `check_obsidian_links.py`: validate existing notes or vault directories.
- `link_inventory.py`: record per-file and per-directory Markdown, wiki, external, and unique-link counts for before/after comparison.
- `check_vault_quality.py`: report empty files, conflict markers, unbalanced fences/math, duplicate note stems, and leftover template text; repeatable `--skip-dir` excludes only an exact canonical root-relative nested directory subtree that is validated separately, rejecting symlink components and non-canonical spelling.
- `validate_skill.py`: validate skill metadata and bundled-resource references.

The notes-to-scientific-ppt skill includes:

- `outline_note_deck.py`: scan Markdown or Obsidian notes and create a source inventory, evidence ledger, mode-specific scientific deck spine, draft slide backlog, and coverage checklist before PPT construction.
- `verify_pptx.py`: reopen a generated PPTX, compare package and python-pptx slide counts, and optionally render PDF/PNG previews.
- `validate_skill.py`: validate skill metadata and bundled-resource references.

Root management tools include:

- `install_skill.py`: copy one or all skills into previously absent destination directories, refuse existing skills, report first-install dry-run differences, and run a self-check.
- `update_installed_skills.py`: refresh installed skill folders from this repository without backups; stale files are retained by the default synchronization and dry-run never writes.
- `validate_all.py`: run the full CI-style validation suite locally.
- `check_repo_hygiene.py`: fail if Git tracks cache files, macOS resource files, logs, scratch files, or generated outputs; use `--scan-worktree` for local ignored/untracked cleanup audits.
- `check_openai_yaml_sync.py`: check `SKILL.md` and `agents/openai.yaml` consistency.
- `sync_shared_resources.py`: check or rewrite skill-local copies generated from canonical shared scripts and templates.
- `check_shared_link_checker.py`: compatibility wrapper for the shared-resource synchronization check.
- `algorithm-job-notes-for-obsidian`: uses the repository validators plus its isolated `scripts/validate_skill.py` to enforce the closed nine-direction contract.

The repository is a source tree rather than an installable Python package. Its
single execution-profile contract is
`skill/solvenotes-vault-maintainer/references/validation-profiles.json`.
That file records the validated Python versions, Python package ranges, system
tools, network policy, and path requirements for every gate. Run the project
Doctor against the intended profile before a long gate:

```bash
# Routine local validation does not require a source manifest.
python3 skill/solvenotes-vault-maintainer/scripts/doctor.py \
  --notes-root /path/to/solvenotes/notes \
  --skills-root /path/to/solvenotes/skills \
  --profile vault-basic --strict

# For source coverage, prepare a manifest under the task's RUN_TMP and set it explicitly.
SOLVENOTES_MANIFEST_ROOT="$RUN_TMP/source-manifests" \
python3 skill/solvenotes-vault-maintainer/scripts/doctor.py \
  --notes-root /path/to/solvenotes/notes \
  --skills-root /path/to/solvenotes/skills \
  --profile vault-full --strict
```
