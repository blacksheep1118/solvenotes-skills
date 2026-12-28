# Note Output Patterns

## Contents

- [Vault Placement](#vault-placement)
- [Scaffold Lifecycle](#scaffold-lifecycle)
- [Detailed Note Standard](#detailed-note-standard)
- [Video Course Site](#video-course-site)
- [PPT Or Slide Website](#ppt-or-slide-website)
- [Book Or Chapter Website](#book-or-chapter-website)
- [Mixed Learning Resource List](#mixed-learning-resource-list)
- [Career lessons and playable examples](#career-lessons-and-playable-examples)
- [Web citations in mixed lessons](#web-citations-in-mixed-lessons)

## Vault Placement

Resolve syntax and delivery through `platform-workflow.md`. The scaffold builder supplies a working note layout; its wiki-link defaults do not establish compatibility with another platform. Complete source-backed content first, then adapt and validate the final output. For an existing Logseq file graph, preserve its list indentation and page/block identities.

Mirror the final vault layout while working in external staging. Reuse an existing top-level category when the source clearly matches it, such as `计算机视觉` for CVPR/image papers. If no category fits, use the resolved scaffold language: Chinese creates `网络资源/<collection-title>/`, and English creates `Web Resources/<collection-title>/`. Publish a completed learning collection only after the completion checks pass, unless the user explicitly requested an in-vault draft. In the current Solvenotes workspace, publish only learning notes into Notes. Put any task manifest under `RUN_TMP`, set `SOLVENOTES_MANIFEST_ROOT` explicitly, and remove it at handoff; do not create or reuse sibling `vault_sources`. Reject a root inside Notes, including symlink resolutions; do not use the collection-local `--publish` path. Keep private mappings out of the public Skills repository and preserve note `source_files`, URLs, and page/slide markers.

Each external staging collection (or a generic vault whose local contract permits it) should contain:

- `source_manifest.md`,
- `00_学习地图.md` for Chinese or `00_Learning_Map.md` for English,
- one or more numbered source or chapter notes.

`scripts/create_web_notes.py` defaults to `--language auto`. Chinese inputs, titles, or descriptions produce Chinese scaffolds under `网络资源/` with `00_学习地图.md`; English-only inputs produce English scaffolds under `Web Resources/` with `00_Learning_Map.md`. Use `--language zh|en`, `--root-folder-name`, or `--map-note-name` when the user or vault requires explicit language, placement, or entry-note naming.

## Scaffold Lifecycle

A source inventory is a valid partial handoff when teaching content is unavailable. Keep it concise and label the learning goal incomplete. Deliver it in external staging or the requested output directory where project guidance permits; Solvenotes manifests still remain outside Notes. Check the inventory's source identities, format and links, and retain any `MISSING_DETAIL_NOTE` or `MISSING_PER_LINK_NOTE` findings as unmet completion requirements. Do not invent teaching content or mark a readable placeholder inaccessible just to make the completed-collection checker pass.

Treat script-created notes as work in progress until all five steps are complete:

1. Read or extract the accessible source content.
2. Replace placeholders with source-linked explanations that match nearby notes.
3. Run `scripts/check_web_notes.py` with every required `--source` and, when applicable, `--per-link-notes` argument.
4. Resolve scaffold residue and validation errors before reporting the collection as complete.
5. Publish the validated learning notes into the chosen vault category, then run the vault link checker on the final path. For Solvenotes, place the manifest in its mapped external directory and validate it with the project maintainer; a missing required manifest is FAIL/unavailable, never an empty PASS. Do not copy the staging manifest into Notes.

## Detailed Note Standard

A final note should be comparable to nearby notes in the destination vault folder and should not contain `status: scaffold`, `待补充`, `To complete`, or TODO placeholders.

Before final delivery, run:

```bash
python3 /absolute/skill/scripts/check_web_notes.py <collection-dir> --source <user-url-or-local-source>
```

For Solvenotes, run this collection-local command in external staging, then verify the final notes and external manifest using the project maintainer; staging success alone is not final provenance validation. Repeat `--source` for every user-supplied URL or local HTML file. Add `--per-link-notes` when the source is a reading list, paper list, syllabus, bibliography, or the user asked for per-link notes.

Before finalizing, inspect 1-3 existing notes in the target category and match the local style for:

- navigation links and backlinks,
- section depth,
- formula formatting and variable explanations,
- examples, experiments, or application notes,
- concise review summaries.

For paper-like, PDF, or single-resource notes, prefer this structure:

- `相关` and `导航`,
- `来源` and `材料定位`,
- `问题背景`,
- `方法总览`,
- `关键机制`,
- `关键公式与变量`,
- `实验与案例` or `证据`,
- `方法比较`,
- `优点`,
- `缺点`,
- `未解决的问题`,
- `复现或应用要点`,
- `精简复习`.

Use source URLs for provenance, but rewrite explanations in your own words. Do not copy long source passages.

## Video Course Site

Prefer:

- `00_课程总览.md`
- one note per lecture or module,
- timestamped source references when transcripts are available,
- formula and concept explanations near the relevant lecture section,
- `知识点详细版_含公式.md`,
- `知识点精简复习版_含公式.md`.

Each lecture note should include source URL, lecture title, prerequisites, key concepts, mechanism, examples, formulas, and follow-up links.

## PPT Or Slide Website

Prefer a structure close to the slide order:

- overview page,
- numbered chapter notes,
- source manifest linking each slide deck, placed externally for Solvenotes,
- extraction-noise findings in external staging or the applicable formal manifest.

If the site provides local `.ppt`, `.pptx`, or `.pdf` files, use `$ppt-to-md-for-obsidian` for extraction.

## Book Or Chapter Website

Prefer:

- `00_阅读地图.md`,
- one note per chapter or concept cluster,
- concept glossary,
- theorem/formula notes when relevant,
- `快速复习.md`.

Summarize and explain. Do not copy long passages.

## Mixed Learning Resource List

Create `source_manifest.md` first, then group notes by topic rather than by URL unless the user asks for per-link notes. The manifest should preserve inaccessible sources with access status and error summaries instead of dropping them. Use URL-level provenance under each section so later edits can trace where each claim came from.

When per-link notes are required, each learning resource in `source_manifest.md` needs either a corresponding note that cites the URL or an explicit skipped/inaccessible status.

Choose how to match each reading to a note.

- Use `--per-link-notes` for collections that identify their readings through visible citations. An index and a paper that cite each other’s sources can satisfy this check even if one study note is missing.
- Prefer `--per-link-source-url` when notes declare one primary URL in YAML. This option implies `--per-link-notes`. It requires PyYAML and at least one row in `Learning Resources`. Only a detail note with a matching top-level `source_url` string counts for that reading. Preserve query parameters, fragments and encoded separators. Links in the body remain useful citations and cannot fill gaps in primary coverage.

If a resource moved, verify the replacement against the title, authors and edition. Record the original address and access result alongside the verified URL in staging. Use the verified URL consistently in the learning row and the note's primary field. Keep each user-supplied source in `Pages`.

After matching, open each note and check that it explains the source. A successful match establishes which reading a note names. It cannot establish whether a formula, quotation or result is accurate.

Keep the `Pages` and `Learning Resources` tables well formed, even when the resource table is empty: retain headers and separators, consistent cell counts, and nonempty source identities. Escape backslashes before pipes in cell text. The checker rejects malformed rows instead of omitting them from coverage. A free-text `Error` alone does not waive a resource note; record an explicit unavailable state in `Access` or `Status`, such as `blocked`, `skipped`, `login_required`, or `http_403`, without an accessible state in the other field. Conflicting access states fail validation.

Keep URLs used only to discover or verify a client-rendered page under `Provenance Helpers`, not `Learning Resources`. API endpoints, static bundles, and ordinary navigation pages do not require per-link study notes unless they independently contain learning material.

## Career lessons and playable examples

When a lesson compares advertised roles, keep the reader's first decision small. Can they apply, what would they work on, and which task could they demonstrate?

1. Open the employer's vacancy, including its rendered description and application instructions. Record the exact role, location, intake, posting ID when present and date read. Keep graduation window, minimum attendance, preferred experience and mandatory attachments distinct. Missing hours are an open question. A sample from another team or country cannot fill them in.
2. Follow a redirect and compare the actual role and intake. A successful HTTP response can display a closed vacancy or a search screen. An unsuccessful HEAD request can coexist with readable public content. Check the public page normally when permitted. Mark closed samples as historical and keep inaccessible pages out of current eligibility claims. Never publish personal tokens or application links tied to a session.
3. Put each claim next to its own source. Use the employer for duties, the relevant technical reference for behavior, and actual outputs for what the example did. Label a made-up task as practice. An exercise, a company interview guide and a candidate's personal experience have different authors and cannot stand in for one another.
4. Define the first unfamiliar term at the point of use. Give one starting state, an action and an observable result before introducing automation. Include file names, working directory, versions, run command, expected output and the first place to look if it differs. Keep the example beside the rule. A short follow-up should change one condition and show why the answer changes.
5. Keep an unmodified baseline. Run the smallest safe example from the published blocks in a fresh temporary directory. Deliberately break one condition in a scratch copy, check that the test detects it, restore and rerun. If execution is unavailable, distinguish manual reasoning from measured results. Respect resource limits even when running a suite.
6. Validate the exercise on its own, without assuming that another page already created a file or changed a setting. If a project spans lessons, link the exact prerequisite and name the version to start from. Recheck the map and both reviews with those same inputs.

**Worked handoff.** A fictional studio asks for four days on site and lists engine experience as preferred. A candidate available three days has a scheduling conflict. A polished prototype can illustrate experience, while the availability question still needs an answer from the studio.

For a playable exercise, try a gate with two keys. Opening spends both keys. Trying again must leave the balance at zero. Undo returns to two keys and a closed gate. Give the reader a drawing or trace before code, then ask them to start with just one key. The gate must stay closed and the key must remain.

- A gameplay programmer can show the input, before/after state and actual display. Check held input, repeat, restart, undo and the first action following a terminal state if supported. A rules-only test covers the state transition. Check controls and feedback separately.
- A designer can specify when payment and opening occur, sketch an alternative and predict a boundary result. A tester can replay both versions, report the first divergence and repeat the same steps after the fix.
- An artist or sound designer can pair the action with the resulting image or sound. A calculation of texture bytes and a count of trigger messages each cover only one part of the work. Name what was viewed or heard.
- An analyst should identify the unit, observation window and denominator. Two attempts by one player are two actions and one person. A count of possible solutions says nothing about how many people solved the puzzle unaided.

Ask what the learner can show, what they personally changed, which material came from the lesson and which result would change their recommendation. Attribute team work and assets, test access to the intended version, and keep mock outcomes out of a personal employment history.

## Web citations in mixed lessons

Use `--check-source-files` in external staging for a web-only collection where a lesson may cite several sources and a source may support several lessons. It requires PyYAML and can be combined with either per-link mode when independent ownership is also required.

- Declare a top-level YAML `source_files` list of distinct HTTP(S) URLs per learning page. Preserve query parameters, fragments and encoded separators. An entry map, `navigation`, `review_compact` or `review_detailed` page without external citations may use `[]`. Support files such as a README are outside this check.
- Put a labeled Markdown link to each declared URL beside the supported text. The checker compares inline links and used reference links in both directions on the same page. Use `[guide](https://example.org/guide)`. Bare text, autolinks, code, comments, image links and unused reference definitions do not count as this form of evidence.
- In `Learning Resources` use a positive value in both `Access` and `Status` after inspecting the source. The accepted values are `ok`, `accessible` and `available`. A listed link or recorded download still needs inspection. Keep unavailable items with explicit unavailable states, resolve conflicting rows and retain requested inputs in `Pages`. Put discovery-only entries in `Provenance Helpers`.
- At least one confirmed resource is required. Each confirmed URL must be declared and linked by a substantive detail note. A map or compact review cannot take its place. A detailed review may introduce a new source. An unrelated chapter cannot supply a citation missing from another chapter.

This is an offline consistency check. It cannot verify a posting's current availability, prove that the text supports the sentence or assess whether a new learner understands the example. Reopen the relevant section and try the exercise before reporting those results.
