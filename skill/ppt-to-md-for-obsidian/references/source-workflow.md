# Source extraction and semantic review

Read before extracting or drafting source-backed notes. This procedure supplements the main skill; use `platform-workflow.md` for runtime paths and output syntax, and `solvenotes-profile.md` only for the named workspace.

## Contents

- [Source Ownership And Repair Protocol](#source-ownership-and-repair-protocol)
- [Semantic Correctness Gate](#semantic-correctness-gate)
- [Audit Output Placement](#audit-output-placement)
- [Workflow](#workflow)

## Source Ownership And Repair Protocol

- In frontmatter, keep the note's own primary source explicit. Add another PDF/PPTX only when the note body explicitly cites, compares, or uses that source; do not build `source_files` or `source_manifest.md` by keyword similarity alone.
- When chapter numbering or source names have shifted, repair the existing frontmatter and manifest target rather than adding a second mapping, audit paragraph, or reviewer note. A manifest row must point to the note that owns the source's subject.
- Separate source fact, course-era convention, empirical observation, and generated teaching example. Put the scope beside the claim: dataset, metric, hardware, market/board, clinical population, date, software version, or tokenizer version.
- Replace unsupported absolutes (`首次`, `完全解决`, `必然`, `保证`, `最强`) with the narrowest source-backed statement. Preserve a priority claim only when the cited paper or official record supports it at a locatable passage.
- Treat high-risk domains as date/versioned content. Verify medical thresholds and medication routes, financial settlement and trading rules, and API/DBMS behavior against an authoritative source before presenting them as current.
## Semantic Correctness Gate

Treat formulas, definitions, algorithms, examples, and paper conclusions as claims that need semantic review, not just Markdown or LaTeX syntax checks.

- Teach from the problem first. Use primary sources to check and extend the explanation. If a slide and an external source differ, preserve the slide's claim and number beside the independently verified account and its date or version. Show what changes the answer. For example, a slide might give a forecast while a later report records the outcome. Keep both dates and check that they measure the same quantity before comparing. Never present a slide error as an equally valid answer.
- For every nontrivial formula, define symbols, domains, signs, shapes, and boundary conditions next to it. Check dimensions, limiting cases, and whether a floor/ceiling or divisibility condition is part of the convention. Distinguish a Lipschitz function from a Lipschitz gradient, a necessary condition from a sufficient condition, and a model assumption from an empirical observation.
- For definitions, state the scope: API/DBMS version, hardware model, course convention, market/board, or other operating assumptions. Replace universal wording with the narrowest statement supported by the source.
- For algorithms and proofs, make the construction, invariant, answer mapping, stopping condition, and failure case explicit. Check that every worked example's answer actually matches its question; use symbolic calculation or randomized tests when a deterministic check is practical. For a replacement construction meant to overturn a theory result, see [Replacement constructions](validation.md#replacement-constructions).
- For current rules and paper results, record the applicable object, date/version, metric, dataset, and source. A reported table or ablation supports a scoped experimental claim; it is not automatically a theorem, necessity claim, or first-in-field claim.
- When a semantic repair affects a repeated concept, update the chapter note and the detailed/concise review copies together, or state why a copy is intentionally scoped differently.
- For computability reductions, write the reduction direction and any complement explicitly, then verify both cases of the constructed machine. Do not replace a proof obligation with a memorized problem-name pairing.
- For condition-bearing theory such as A*, KKT, Slater, complexity bounds, or universal approximation, put the search mode, sign convention, constraint qualification, domain, activation, or asymptotic assumptions next to the conclusion. Separate necessity, sufficiency, strong duality, and empirical evidence.
- For medicine, finance, and other high-stakes notes, state units, population/product/market, and applicable date. Verify diagnostic thresholds, medication examples, fees, taxes, settlement/trading rules, and board-specific rules against an authoritative source; if the source is course-era or incomplete, label it as historical/course scope instead of guessing a current rule.

Before handing off a standalone note, hide the slides, links and answer. Try the calculation or decision from the page alone. Supply the first missing premise and show why the rule applies. Check a changed input or boundary that distinguishes plausible wrong answers. For example, for a rate increase from 20% to 25%, subtract to get 5 percentage points and divide that difference by the original 20% to get 25% relative growth. At a zero baseline only the point difference remains defined. Present such examples as teaching illustrations and retain the original units and protocol when interpreting a paper.

## Audit Output Placement

Write corrected explanations and traceable source markers into the notes. Keep temporary issue ledgers, machine-readable audit data, intermediate reports, and reviewer-facing prose outside the vault by default. Create or update an in-vault coverage page only when the user explicitly requests it or local guidance or a validator requires the named artifact. Do not recreate a removed quality directory merely to hold audit output.

For Solvenotes, local guidance is definitive: update the applicable self-contained `source_manifest.md` in the external manifest store; never place it in Notes. Do not create or update `99_内容覆盖审查.md` or a `coverage_audit` note. Record blank-text, OCR, visual-only, extraction, mapping, and semantic-verification limits honestly in the manifest, without treating aggregate ranges as per-unit semantic proof.

Resolve `TODO`, `待核实`, and other placeholders before delivery. If evidence remains unavailable, state its bounded source status directly in the note. Replace review labels such as `不能泛化`, `这不是对所有任务的保证`, and `证据边界` with the supported dataset, metric, model configuration, market, date, or clinical setting.
## Workflow

1. Inventory the source files and existing notes first.
   - Identify PPT/PPTX/PDF/DOCX source files, their course or paper structure, and whether matching notes already exist.
   - Treat source files as read-only unless the user explicitly asks to rename, move, or delete them.

2. Extract source text while preserving slide/page order.
   - For `.pptx`, use `scripts/extract_pptx_text.py` when a deterministic text dump helps. A successful `python-pptx` backend does not prove visual coverage: blank-text slides and media objects still require visual inspection.
   - In a PPTX table, count the header and every empty cell before reading a value. The raw and cleaned files use one JSON array per `Table row N`, restarting at 1 for each table. Given `["", "open", "close"]` above `["ready", "", "move"]`, the action belongs to `close`. Check both the occupied cell and the empty neighbor. Quoted pipes and escaped line breaks stay inside the cell. A covered position in a merged region may be empty. Check spans on the slide before assigning a header. All-blank tables, pictures of tables and grids made of separate text boxes still need visual inspection. If a worked example contradicts a cell, retain its original coordinates, show the alternative and test an input that distinguishes them.
   - On slides flagged for raised or lowered text, compare the plain text with the original layout. For example, a flattened `42` might mean forty-two, `4²` or an indexed term. Identify the base and the scope of the raised or lowered part. Recalculate a small case, then compare with any speaker notes. If the readings disagree, retain the slide's version and explain the evidence for the other reading. The warning checks explicit offsets in slide text runs, fields and paragraph defaults. Master styles, equations in pictures and separately positioned shapes can still escape detection.
   - Check the slide numbers in any EMF/WMF warning against the original presentation. Converting to PDF can preserve the caption and page count while dropping an entire graph. Inspect the original image or another rendering. For a chart, verify both axes, units, dates and denominators against the source data. An amount, a share of a total and a share of the change answer different questions. If the image is unavailable, limit the claim to the readable evidence.
   - This warning uses local slide references ending in `.emf` or `.wmf`. It does not test whether the graphics rendered. Inspect other media too. The partial XML backend uses the presentation order when the slide list accounts for every numbered slide part once. With incomplete relationships, match by title and content before citing a slide number.
   - For legacy `.ppt`, use `scripts/convert_ppt_to_pptx.py` to convert with LibreOffice first, then extract. If LibreOffice is unavailable or conversion fails, use the bundled `scripts/extract_legacy_ppt_text.py` OLE/CFB text-record fallback, count text records, and mark fallback or 0-record files as partial text/OCR-limited extraction rather than claimed full coverage. The pipeline performs this fallback automatically and records it in `pipeline_manifest.md`.
   - Recheck the legend on each panel. If a chart's labels, units or values disagree with the text, compare the whole rendered page with the relevant embedded image when available. An overlay can replace an axis label. Follow [the chart checks](validation.md#checking-a-chart-with-layered-labels) and keep the displayed convention separate from any conflicting source values. Use fixed inputs and analytical checks when the user rules out training. Do not run fitting, parameter updates or model selection experiments in that case.
   - Inspect each page flagged for no extracted text or a dominant repeated line. A watermark can make a page look dense while the formula itself is an image. The repeated-line check looks for the same trimmed line at least 12 times on a single page, accounting for at least 60% of its text by character count. Repeated table entries can also trigger it. Headers repeated once per page do not count. A split or merged watermark may escape detection. Keep the original extraction, check the rendered page and record what the figure or equation actually says. If you temporarily filter repeated lines for reading, keep the page boundaries and compare the result with the original before using it.
   - Check page-specific warnings even when the PDF has high text coverage. The extractor retries other backends for replacement characters, unpaired UTF-16 surrogates, and non-layout ASCII control codes. When retrying a dense result, check that every previously readable page remains readable. A missing bracket can change which terms a square root or expectation covers. When a warning remains, compare the affected symbols with the rendered page, including subscripts and operators. Preserve uncertainty if the original is illegible. A clean extraction can still contain incorrect formulas.
   - For `.pdf` courseware or papers, use `scripts/extract_pdf_text.py`; it reads one stable input snapshot, tries `pypdf`, `pdfplumber`, and `pdftotext`, and continues when a backend returns all-empty pages or very low text coverage. The helper rejects inputs above 256 MiB, more than 10,000 pages, or more than 64 Mi characters of extracted text; the external `pdftotext` call also has a 60-second timeout. Preserve the reported backend, page count, empty-page count, and low-coverage warning in coverage notes when relevant. If the final backend still reports low text coverage, treat the PDF as likely scanned/image-only until OCR or manual inspection confirms coverage; the in-process Python parsers have size budgets but are not a separate OCR or visual pass.
   - If the extracted text contains formula noise, run `scripts/clean_latex_from_ppt.py` before rewriting.
   - For repeatable runs, use `scripts/ppt_to_obsidian_pipeline.py` to extract, clean, and write a manifest. The pipeline keeps a basename when it is unique and adds a stable source-path hash when same-named files would otherwise overwrite one another. Run extraction and its `pipeline_manifest.md` in external staging; they are intermediate artifacts, not the formal Solvenotes manifest or learning notes.
   - If extraction is noisy, use slide titles, visible bullets, formulas, filenames, and course order together instead of trusting raw text blindly.
   - If conversion fails, glyphs are missing, or visual review is needed, see [Conversion failures and derived copies](validation.md#conversion-failures-and-derived-copies) and [Rendered text and fonts](validation.md#rendered-text-and-fonts); inspect rendered pages for full coverage, treat QuickLook as a cover preview only, and keep repairs task-local with the source read-only.

3. Do a source coverage pass before writing the final notes.
   - Build a source-to-output map by file, chapter, slide/page range, and major headings.
   - Pull out formulas, algorithms, examples, derivation steps, definitions, assumptions, and warnings from each source file.
   - Every source-derived example must carry a traceable marker such as `（/课程/文件或章节 p.N）`. For courseware without standalone examples, add an auxiliary question and identify it naturally as a self-written teaching example; paper notes need no artificial exercise. A compact table cell may use `自拟教学例；背景见 课程/文件.pptx slide N` without explaining differences from the original page. The older label `自拟教学例：源课件未提供可独立还原的对应例题` remains accepted for compatibility; it is optional.
   - Every example must include a detailed explanation, not just an answer. Include the tested concept, known conditions, formula or rule choice, substitution or reasoning steps, conclusion, and the common mistake or boundary condition to avoid.
   - Write auxiliary questions in natural prose while keeping the givens, rule or formula, reasoning steps, conclusion, common pitfall, and provenance easy to find. Use labels such as `题目`, `解法`, `关键陷阱`, and `来源说明` only when they improve readability, not as repeated boilerplate.
   - Keep source-derived examples and generated auxiliary questions visibly distinct. Never relabel a generated question as a PPT/PDF example. If examples are graded or reviewed by project scripts, improve low-grade rows by adding analysis, steps, conclusion, and pitfalls while preserving the original source marker.
   - Resolve `需复核`, `人工确认`, and `open the slides manually` states before delivery. If evidence remains unavailable, use the bounded source-status rule under Audit Output Placement. A non-Solvenotes vault may update a locally required legacy audit artifact; Solvenotes records the formal coverage boundary in its external `source_manifest.md` while preserving claim-specific source scope in notes.
   - If extracted PDF/OCR cells are obvious noise, mark them as extraction noise while preserving file/page mapping. Do not turn garbled strings into invented topics, examples, or formulas.
   - For exam-review requests, treat the exam outline or teacher-provided scope as a first-class source alongside PPT/PDF files. Preserve exact outline terms and common compact/space variants in the coverage map, for example `CPU性能公式` and `CPU 性能公式`.
   - Compare the source map with the requested exam scope. Mark topics as `included`, `out of scope by user`, `source noisy`, or `missing`.
   - If the material is long or the user asks for strict checking, write or update a self-contained `source_manifest.md`. Follow Audit Output Placement for temporary audit output; Solvenotes stores the manifest externally and has no in-vault coverage page.
   - Keep coverage statuses internally consistent. Distinguish image-only/unreadable visual pages from real content gaps, and do not describe a single unresolved example as the only uncertainty when separate visual pages still need confirmation.
   - Do not claim completion from a short outline. If the notes do not yet explain the mechanisms, formulas, and examples from the source, keep expanding them.
   - If a keyword sweep reports a missing topic, verify whether the miss is caused by wording variation before treating it as absent; then add the source wording near the relevant concept or document why it is out of scope.

4. Rewrite into primary notes.
   - Match the user or collection language; in Chinese notes keep standard English terms such as `Transformer`, `BERT`, `CLIP`, `SVM`.
   - Convert bullet fragments into continuous explanations.
   - Add variables and assumptions directly after formulas.
   - Use `$$ ... $$` for block formulas.
   - For exam material, include definitions, formula meanings, derivation logic, calculation examples, decision rules, common traps, and boundary conditions.
   - If the user asks for `（简答）` marks, place the mark on the local heading or bullet where the answer should be memorized; do not create a detached list of brief-answer topics.
   - Write worked examples as followable calculations: known conditions, formula choice, substitution, intermediate value, conclusion, and the common mistake to avoid. Before delivery, re-evaluate the answer against the question and record the acceptance/stop condition. When the source only gives the final answer, reconstruct the missing steps from the surrounding formula and state any assumption.
   - For zero-base standalone review files, do not write `see PPT`, `as above`, or source-dependent shortcuts. Include the definition, formula variables, decision rule, and example steps in the file itself.
   - For probability/statistics, write the likelihood, posterior, risk, estimator bias, or gradient formula before explaining it in words.
   - For algorithms, include the update rule, stopping condition, convergence intuition, and at least one failure case when relevant.
   - For algorithm-heavy notes, include pseudocode or a structured procedure with input, loop/recurrence, update, stopping condition, and output.
   - For complex calculation examples, include intermediate values or a small step table, especially for probability, optimization, numerical planning, and AI algorithm questions.
   - For paper notes, add a compact `## 论文信息` section near the title with the full paper title, year, venue or explicit preprint status, and a traceable source link/file. Then cover problem gap, core method, experiment conclusion, failure boundary, and reproducibility notes. If the project has a paper-note review checklist, use it to drive revisions.
   - Treat priority and universal-success language such as `首次`, `第一种`, `完全解决`, and `保证优于` as evidence-bearing claims. Keep it only when the paper or an official record supports the claim at a locatable passage; otherwise attribute the narrower claim to the authors or rewrite it as a scoped experimental result.
   - For paper notes in Chinese vaults, prefer explicit sections named `## 可复现要点` and `## 失败边界` when the local checklist expects them. State the paper-specific reproduction obstacle—such as an unavailable training split, missing checkpoint, unstated preprocessing, absent evaluation script, or unpinned dependency—instead of repeating a generic code/checkpoint disclaimer; do not invent availability.
   - Avoid generic study plans, empty templates, and repeated bridge sentences.
   - Avoid headings or filler such as `例题模板`, `高频答题模板`, `套话`, `空话`, or placeholder-like wording. Write the actual question-solving rule instead.
   - Reduce repeated contrast frames such as `不是...而是...`; use direct definitions, conditions, and consequences instead.

5. Build navigation in the selected output profile.
   - For courseware, add or update the course overview; for a paper note, link it from the existing paper/topic navigation when available.
   - Link concepts where they first become relevant.
   - For cross-course concept pages, build reciprocal navigation when practical: concept pages link to concrete chapters, and chapter notes link back to the concept page at the first relevant occurrence.
   - Avoid dumping large link lists at the end of every note.
   - Use relative Markdown links for portable outputs; use wiki links such as `[[课程目录/文件名|显示文本]]` only for the Obsidian profile or the existing collection's convention.
   - Inside Markdown tables, avoid wiki-link aliases such as `[[课程目录/文件名|显示文本]]` because the alias pipe can split the table cell. Prefer `[[课程目录/文件名]]` in tables, or put the alias link outside the table.
   - Escape literal pipes in table cells, including regular expressions such as `` `a\|b` ``.

6. For courseware or an explicit review request, add review pages; skip this step for standalone paper notes.
   - The detailed version should retain the full course mechanism and formulas.
   - The concise version should keep the main chain, core formulas, and common mistakes.
   - If the user says a long review page must not be split, keep it as one file.
   - A single exam review page still needs full derivations, examples, and comparison tables when those are in scope. It should not collapse into a formula list.

7. Validate before finishing.
   - Prefer equivalent validators named by the active project guidance. If the project follows a known profile such as solvenotes, load its bundled reference before choosing checks.
   - If the project has no equivalent validators, check broken links and self-links with `scripts/check_obsidian_links.py`.
   - Keep the editable note root distinct from the link-resolution root. A legitimate `../sources/file.pptx` link can remain inside the authorized course workspace. Validate against that common root while restricting checked files to the notes (the checker API accepts `check_links(root, files=...)`); do not move or copy the source just to satisfy a narrower link scan.
   - For courseware without equivalent project validators, check output structure with `scripts/check_course_notes.py`; it also catches unbalanced fences/math, stale residue, and malformed Markdown tables. For paper notes, use link/source checks and the paper checklist in `references/modes.md`; do not impose the course checker or review-page requirements.
   - For strict PPT/PDF coverage audits, run the project-local source coverage checker first. If only the bundled `scripts/check_source_coverage.py` is available, run it with explicit source-to-notes mappings.
   - The bundled strict source checker implements a particular manifest/audit layout. When a different project keeps coverage records outside notes, use its explicit source-to-note evidence and compatible checks; record that narrower validation rather than adding unwanted report pages or claiming the incompatible strict gate passed.
   - Treat the selected source and notes roots as trust boundaries: reject absolute paths, `../` escapes, and mappings that resolve outside those roots. A local paper-note `source_files` entry or body source reference must use the exact root-relative spelling of an existing regular file; reject directory targets and every leaf or ancestor symlink, including broken links. Provide complete mappings for renamed directories, and keep standalone systems such as `概念索引`, `模板`, `游戏数值策划`, `科研方法论`, `算法岗学习笔记`, and `学习路径` outside course reconciliation.
   - The course-note checker accepts either exact review filenames or local course-prefixed review filenames; do not rename working review pages only to satisfy a generic template.
   - For a generic vault whose local contract requires a separate coverage audit, run `scripts/check_course_notes.py --strict-depth --require-coverage-audit`; add `--allow-exam-review` when using one exam review file instead of the two default review pages. Never pass `--require-coverage-audit` for Solvenotes; use its external maintainer coverage checker and strict source-file checker with the resolved manifest root.
   - If a vault contains non-course generated index or audit folders, run this checker per course directory or pass repeated `--skip-dir <name>` values for directories such as `概念索引`. Report the thresholds and skipped directory names used.
   - Check empty files, conflict markers, and leftover template phrases such as `相关知识链接`; check review-page coverage only when review pages are in scope.
   - Run a direct keyword/formula sweep against source-derived terms before the final response. Missing hits should be explained as out of scope, noisy extraction, or corrected before delivery.
   - For paper-note work, also check that each actual paper note records title, year, venue/status, source evidence, contribution, and failure boundary. Read strong-claim keyword hits in context; negated boundary statements are not errors.
   - Add targeted semantic regression checks for every repaired formula, example, or scope-sensitive claim (for example, evaluate the worked assignment, verify a construction's two cases, or assert that the corrected floor/sign/condition is present). If Ruff is unavailable, activate an existing project environment or install it only when the package is within the user's stated size budget; report that environment choice.
   - After repairs, sweep affected notes and any existing synchronized chapter, review, or summary copies for the old claim and the new scoped wording. Check that no reviewer-language residue, stale numeric rule, or unmarked generated example remains.
   - Keep source-fidelity status separate from note-quality status. If `SOLVENOTES_SOURCE_ROOT` or another source root is unavailable, report the strict source check as blocked rather than treating a passing local note check as source verification.
   - When the user requests multiple strict check rounds, make them distinct: file quality, outline/source coverage, and vault/navigation checks. Rerun affected checks after the last edit.
   - For residue scans, read each hit in context before deleting it. Avoid false positives such as `指令系统的使用方法` being treated as generic `使用方法` filler.
   - When writing a validation report, state that the residue scan passed without repeating blocked marker words in the report itself; otherwise the report can create the next residue hit.
   - Before committing or uploading, run Git status in the target repository, stage only the intended files, and report unrelated dirty files without modifying them.
