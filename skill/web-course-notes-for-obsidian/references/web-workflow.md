# Web source collection and drafting

Read before collecting sources or publishing a completed collection. Resolve all `scripts/` paths from the skill directory; choose the destination format with `platform-workflow.md`.

## Contents

- [Workflow](#workflow)

## Workflow

1. Clarify source boundaries.
   - Identify whether each URL is a video page, course index, slides/PPT/PDF page, book/chapter page, or mixed catalog.
   - Reuse a user-authorized connection when the host supports it. Ask only for missing access or a required manual sign-in; never extract cookies, invent credentials, or claim unread content was accessed.
   - Do not download or mirror large source collections unless the user explicitly asks and the source allows it.

2. Build a source manifest.
   - Use `scripts/collect_web_sources.py` when a deterministic URL inventory helps.
   - Record direct documents and spreadsheets alongside PDF, slide, transcript and book links. The collector recognizes common file extensions in URL paths. A label such as `xls` can point to an XLSX file. Check the actual format before using a reader. Use a read-only tool to inspect permitted attachments and keep macros disabled.
   - Capture titles, canonical URLs, descriptions, source type, and links to slides, videos, transcripts, chapters, and PDFs.
   - Process sources independently. If one URL or local HTML file fails, keep it in `source_manifest.md` with `access_status`, source type guess, and a concise error instead of dropping the source or failing the whole manifest.
   - For client-rendered pages, record the visible page URL and any legitimate public data endpoint used only to locate the endpoint. Mark helper URLs as provenance, not learning material; do not publish raw API responses or frontend bundles as study notes.
   - Record inaccessible or ambiguous sources instead of silently skipping them.
   - Keep the actual fetch location separate from a page's canonical URL. For a supplied local HTML file, inspect its original relative links against the local file directory; a canonical online alias does not prove that online content was fetched or that local attachments exist.
   - The collector records discovered links as `listed`; reconcile their manifest rows with any later direct reads or failures before delivery. Keep access/status fields consistent across repeated URLs and distinguish inaccessible content from an unattempted link.

3. Place notes in the vault.
   - If the user provides a notes directory, inspect existing top-level folders and classify the collection into the closest existing folder.
   - If no existing folder fits, create a language-specific fallback folder under the notes directory: `网络资源/<collection-title>/` for Chinese scaffolds or `Web Resources/<collection-title>/` for English scaffolds.
   - Use `scripts/create_web_notes.py <url...>` to create an external staging collection by default. Read the sources, replace the scaffold content, run the source, copyright, and note checks, then publish the completed learning notes into the chosen vault category. For Solvenotes, move the manifest separately to the external manifest store, preserving its source-to-note mapping; never copy the whole staging collection into Notes.
   - The compatibility form `--publish --notes-dir <notes-dir>` writes a newly generated scaffold directly into the vault. This compatibility path assumes a collection-local manifest and must not be used for Solvenotes. In other vaults, use it only when the user explicitly requests an in-vault draft, and keep its scaffold status until the content passes the completion gate.
   - When a stable external staging path is useful, pass it with `--staging-dir` and place it under the task's approved temporary root (for example, `$RUN_TMP` when defined); never hard-code `/tmp` or stage inside the Notes vault.
   - Use `--category <folder>` when the user or context clearly identifies the destination category.
   - Use `--language auto` by default. Read `references/note-output.md` for its detection, placement, and naming rules; use `--language zh|en`, `--root-folder-name`, or `--map-note-name` for explicit overrides.
   - Follow the scaffold lifecycle in `references/note-output.md`; do not deliver unfinished scaffolds. The builder retains Obsidian-oriented link defaults. After completing the notes, use the selected export profile for portable Markdown, GitHub, or Notion-import delivery and validate the final copy. Preserve existing Logseq page/block identities rather than treating it as a fresh database graph.

4. Extract only appropriate content.
   - Read the body before drafting a chapter. If the available material consists only of a catalog, title, or placeholder, deliver a concise source inventory and name the missing input. Keep the learning-content goal explicitly incomplete; do not inflate a placeholder into a chapter that repeats the absence of definitions, formulas, and examples. Passing link or coverage checks does not supply missing teaching content.
   - When a notice links to a rule or a data table, read both. Check the exact paragraph, effective date, exceptions and later amendments against the question's date and audience. A notice may defer a single paragraph even while the rest of the attachment takes effect. If the attachment moved, follow the issuer's current index and match the edition or reporting period. Cite the evidence for each version next to the decision.
   - Prefer official transcripts/captions for videos when available.
   - Prefer page headings, abstracts, tables of contents, slide titles, and user-provided excerpts for books.
   - For direct PDF/PPT URLs, record the URL first, then extract the accessible content when allowed. If the source becomes a local courseware file, hand off to `$ppt-to-md-for-obsidian`.
   - If the user supplies an existing note collection, use `$obsidian-vault-organizer` after drafting.

5. Generate notes.
   - Match the final-note language to the user and source context: Chinese for Chinese input, English for English input, unless the user requests otherwise.
   - Inspect 1-3 nearby notes in the target category before writing final notes, then match their density, navigation style, formula treatment, and review style.
   - Convert fragments into explanations, not web-page dumps.
   - Add formulas, variable meanings, examples, assumptions, and failure cases when present.
   - For reading lists and paper lists, create one independent note per source link when the user asks for detailed organization or when the list is the main artifact. Each per-link note should include source role, problem addressed, method or content mechanism, connection to the topic, limitations, and what to inspect when reading or reproducing. Do not stop at a table of links.
   - For paper-like resources, include problem background, method overview, mechanism details, formulas and variables, experiments or evidence, comparison with related methods, advantages, limits, open questions, reproduction/application notes, and a concise review section.
   - Link concepts where they first become relevant.
   - Cite source URLs near the sections they support.
   - Apply the scaffold completion gate in `references/note-output.md`. Report any unresolved scaffold markers as unfinished.
   - Avoid templated per-link notes. Repeated headings are acceptable only if the body contains source-specific mechanisms, formulas, datasets, risks, or reading questions. Replace phrases like "important", "valuable", and "helpful" with concrete reasons and checks.

6. Validate before finishing.
   - Check local Markdown and supported wiki links with `$obsidian-vault-organizer`.
   - Run `scripts/check_web_notes.py <collection-dir> --source <user-url>` with every user-supplied URL or local source, and add `--per-link-notes` when the user requested per-link notes. For Solvenotes, run this collection-local check in external staging, then validate the final notes and external manifest with the project maintainer. A staging PASS alone does not verify the final external mapping.
   - When detail notes declare `source_url`, prefer `--per-link-source-url` with PyYAML and a populated `Learning Resources` table. Keep the list page as the index's source. Check each detail note against the paper or lesson it explains. See `references/note-output.md` for source changes.
   - Before comparing a forecast with an outcome, align the target period, units, population and adjustment method. Check what was available on the forecast date. Compare against the requested release, identifying any revision. State the sign convention for the error. A forecast can predict the right direction and miss the amount.
   - Before comparing two reported scores, check sample IDs, exclusions, aggregation weights and any use of a reference at evaluation time. Recompute one row from the published inputs when possible. Keep the published value separate from a reconstruction based on rounded figures.
   - Check that `source_manifest.md` covers every URL the user supplied, including inaccessible or failed sources.
   - For each URL under `Learning Resources` in `source_manifest.md`, verify there is a corresponding per-link note when per-link notes were requested or the source is a reading list. Keep non-learning endpoints and static bundles under `Provenance Helpers`; they document collection provenance and do not require separate study notes.
   - Check that generated notes do not contain long copied passages from books or web pages.
   - Check that final notes are comparable in detail to existing notes in the destination folder.
   - Run an anti-template audit on per-link notes: flag very short notes, identical heading patterns, vague "value/importance" language without concrete mechanisms, and notes that lack limitations or reading/reproduction checks.
   - If a quality issue is found late, fix it before delivery when possible. If it remains unresolved, state the limitation and next action in the final response or an explicitly requested external review; do not create a quality-review note inside the vault.
