---
name: web-course-notes-for-obsidian
description: Use when a URL, local HTML, webpage course, online book, or reading list needs source-linked Markdown or Obsidian notes, a source manifest, or per-link notes for GitHub, Notion import, or Logseq; Chinese triggers include 网页课程, 在线书籍, PDF链接整理, 招聘原文对照, 开发与游戏求职笔记. Keep URL-based collection here, including a direct PDF/PPT/transcript URL; hand off permitted local courseware or research-paper PDFs that need extraction to $ppt-to-md-for-obsidian. Use $obsidian-vault-organizer for vault-only cleanup.
---

# Web Course Notes

## Runtime And Output Profile

Read `references/platform-workflow.md` before choosing tools, paths, or output syntax. Resolve `SKILL_ROOT` from this `SKILL.md`; execute bundled scripts by absolute path with the available Python interpreter. Treat `$skill-name` references as skill identifiers and use the active host's supported invocation or file-reading mechanism.

Preserve an existing collection's conventions. For a new collection without a requested platform, use portable Markdown; support Obsidian, GitHub Markdown, Notion import preparation, and Logseq Markdown preparation through the documented profile. Resolve platform-specific links and attachments explicitly. A prepared import is not a completed upload or native synchronization.

## Goal

Turn user-provided learning websites into a source-linked note collection in the selected platform format. The input may be a course video page, course index, PPT/slide page, book or chapter site, public reading list, or a mix of URLs.

Use only sources the user can legitimately access. Do not bypass logins, paywalls, DRM, robots restrictions, anti-bot controls, or platform terms. For copyrighted books, produce study notes, outlines, citations, and short summaries rather than reconstructing or copying the text.

## Default Outputs

For each course, book, or topic collection, prefer:

- A topic folder inside the user's notes directory. Reuse an existing category folder when the source clearly belongs there; otherwise create a language-specific fallback folder such as `网络资源/<collection-title>/` or `Web Resources/<collection-title>/`.
- `00_学习地图.md`, `00_Learning_Map.md`, or `00_课程总览.md` as the entry point.
- Numbered detailed notes such as `01_导论.md`, `02_核心概念.md`, paper notes, or chapter-based names.
- `source_manifest.md` with URLs, titles, source types, access status, and what each source contributed.
- Per-link notes such as `L01_<title>.md` when the source is a reading list, topic preview, paper list, syllabus, bibliography, or the user asks for each link to be handled separately.
- `知识点详细版_含公式.md` when the material is course-like.
- `知识点精简复习版_含公式.md` or `快速复习.md` for review.

Keep source URLs in notes or frontmatter so provenance stays visible. For the current Solvenotes workspace, prepare any required `source_manifest.md` under the task's `RUN_TMP`, set `SOLVENOTES_MANIFEST_ROOT` explicitly, and remove it at handoff; do not create or reuse sibling `vault_sources`. Preserve `source_files`, URLs, and source markers in notes. Missing required manifests are FAIL/unavailable, never an empty PASS. Other vaults retain their local provenance layout.

## Handoff Boundaries

Use this skill when the starting point is a URL, web source, or local HTML. Keep URL-based course and paper collection here even when a direct PDF is involved. If a permitted source becomes a local courseware or research-paper PDF that needs text extraction and source-backed note drafting, hand it to `$ppt-to-md-for-obsidian`. If the user asks for vault-only cleanup, broken-link repair, or duplicate-note merging after notes exist, use `$obsidian-vault-organizer`.

## Quick Start

1. Classify each source, including linked documents and spreadsheets. A recorded attachment needs a separate content check. Compare a notice with its attachments before explaining when a rule applies.
2. Build `source_manifest.md` before drafting notes, including access status and what each source contributes.
3. Choose the target category by inspecting nearby folders and notes when a notes directory is provided.
4. Expand scaffolds into detailed source-linked notes only after accessible content has been read or extracted.
5. Run source-coverage, scaffold-residue, link, and anti-template checks before the final response.

For reading lists with a primary `source_url` in each note, run `scripts/check_web_notes.py` with `--per-link-source-url`. This catches a missing paper even when other notes cite it. Use the matching rules in `references/note-output.md`.

For a career lesson that combines job postings and technical documentation, read [career lessons and playable examples](references/note-output.md#career-lessons-and-playable-examples). Verify the role and intake in the rendered posting, place a small worked example beside the rule and replay a failure after the fix. For web-only notes with YAML `source_files`, use `--check-source-files` to match each page's list to its own Markdown citations and the confirmed learning resources in staging.

## Evidence And Assumption Gate

Treat page titles, canonical URLs, abstracts, transcripts, tables of contents, PDFs, slides, and user-provided excerpts as evidence. Mark inaccessible, authenticated, paywalled, ambiguous, or client-rendered helper URLs separately. Do not infer detailed claims from a URL title alone; report remaining source gaps when full reading or login access is required. For a paper, verify its full title, author list, year, DOI when assigned, and venue or publication status from the paper itself or an official bibliographic record; search snippets and citations in another work’s bibliography can help locate it, but do not establish access to the cited paper or support its claims.

## Workflow

Read `references/web-workflow.md` for collection, staging, and publishing details; read `references/note-output.md` before expanding a scaffold.

1. Inventory every requested source; keep access failures visible and process the remaining sources.
2. Read or extract accessible content, then write source-specific explanations, formulas, examples, and limitations.
3. Draft in external staging. For an existing collection, match nearby notes and preserve its naming and navigation.
4. Complete per-link notes when requested; a URL list, template, or unread scaffold is unfinished.
5. Validate before finishing: check every supplied source, source-to-note coverage, links, scaffold residue, and substantive detail. For non-Obsidian delivery, adapt generated wiki links with the profile exporter and validate the final copy before publishing.

## Source Policy

Read `references/source-policy.md` when a source is authenticated, paywalled, copyrighted, robots-restricted, or ambiguous.

## Output Style

Read `references/note-output.md` when deciding how to structure notes for course videos, slide sites, book sites, or mixed web resources.

## Output Contract

Name the selected output profile and any import/rendering checks actually completed. Distinguish generated files from files imported into an application.

The final response should include:

- collection folder path and whether it reused an existing category or created a new one,
- `source_manifest.md` path and source coverage summary for every user-supplied URL,
- note files created or updated, including per-link notes when required,
- inaccessible, authenticated, paywalled, ambiguous, or copyright-limited sources,
- validation performed, including source coverage, scaffold residue, link checks, and anti-template review when applicable,
- remaining source gaps that would require full reading, login access, or user-provided material.

If the run only produced scaffolds, report it as unfinished under the scaffold lifecycle in `references/note-output.md`.

## Bundled Resources

- `references/web-workflow.md`: source collection, external staging, completion, and publishing decisions.
- `references/platform-workflow.md`: host-independent execution, output profiles, and portable export preparation.
- `scripts/collect_web_sources.py`: collect titles, descriptions, access status, errors, and learning-resource links from URL or local HTML inputs.
- `scripts/create_web_notes.py`: classify sources into external staging by default and write `source_manifest.md`, a language-specific entry map note, and detailed note scaffolds for the lifecycle in `references/note-output.md`; the explicit `--publish` compatibility path writes those scaffolds directly into a notes directory and is not suitable for Solvenotes' external-manifest contract.
- `scripts/check_web_notes.py`: validate finalized web-note collections for source coverage, scaffold residue, and per-link note coverage when required.
- `references/source-policy.md`: source access, copyright, attribution, and safety rules.
- `references/note-output.md`: note structures for video courses, PPT sites, book sites, and mixed web learning resources.
