# Solvenotes semantic review

Read before a semantic correction, content migration, or claim-level audit. Refer directly to `sentence-review.md` for detailed evidence ledger work; ordinary note maintenance does not require that ledger.

## Contents

- [Ordered study review](#ordered-study-review)
- [Career and game lessons](#career-and-game-lessons)
- [Spreadsheet examples](#spreadsheet-examples)
- [Evidence And Assumption Gate](#evidence-and-assumption-gate)

## Ordered study review

- Preserve the requested order. If none is specified, state the stable ordering used. For Git path order, read `git ls-files -z -- '*.md'` as NUL-delimited paths. Distinguish tracked learning pages, local additions, rules and hidden templates. Do not silently include or discard local edits. Capture the starting list and pre-edit bytes for the current batch in `RUN_TMP`.
- Walk each main page in order and check dependent summaries against the same evidence. A targeted correction on a later page does not finish that page. Keep the next unread path separate from the last changed path. If a file changed or moved between batches, reconcile it against the earlier scope before advancing.
- Check the user's resource limits before running examples, including through test suites. When training is out of scope, skip all fitting and parameter updates, including small demonstrations. Use fixed inputs, hand calculations, source inspection or existing outputs with provenance. Report which checks ran and distinguish previously reported results from a new run.
- Keep each Markdown table header, delimiter and body contiguous. A blank line ends the table. Check that the rendered body contains each expected example and that its links reach the intended headings. Give a second table its own header and delimiter.
- After renaming a heading, check the landing point as well as the display text. For example, if `## Limits` becomes `## Boundary cases`, change `[[Topic#Limits\|Review]]` in the summary table to `[[Topic#Boundary cases\|Review]]`. Keep the table escape. Run `check_links.py` and follow the link to confirm the example is still there. For `[[#^result]]`, check for a block ending in `^result` in the same note.
- Read the text on both sides of an equation after moving it. A pair of missing delimiters can leave the total count even. Run `check_formulas.py --review-math` to locate simple assignments that contain TeX commands outside displays. Confirm each candidate against its source. An immediate repeat of the opening assignment through its comma is a structural error. Restore the complete equation and check the next line before removing a fragment.
- Check where each TeX command ends. In `$\lvert A\rvert n$` the space ends the closing bar command. Without it TeX reads `\rvertn` as one command. To show a thin space before the multiplier, use `$\lvert A\rvert\,n$`. The optional `--review-math` pass in `check_formulas.py` flags possible joins in single-line inline math and displays. Check custom macros before editing. When previewing an equation, keep its indented continuation lines and compare the whole expression with the source.
- Read division in both directions when comparing a formula with prose. “8 整除 24” and “24 能被 8 整除” both give three equal groups. In a tiling example, change the width to 25 and ask which edge is dropped or padded. The language checker marks a few potentially reversed phrases for review. Use the actual quantities to decide.
- Put the smallest worked example immediately after the rule it tests. Keep a contrasting example nearby if a slide and an implementation use different conventions. A single observation about missing evidence belongs next to the unsupported claim. Keep the rest of the lesson focused on what the reader can calculate or check.
- Preview every row when a matrix or aligned expression contains consecutive backslashes. In `\begin{pmatrix}a\\\frac{b}{2}\end{pmatrix}` the first two backslashes start a new row and the third introduces the fraction. Verify both entries and their order. A doubled escape such as `\\frac` still needs inspection. The structural check cannot verify the mathematical values.
- Inspect the math in rendered table cells too. A table parser can turn `$\|v\|$` into `$|v|$` before a math renderer sees it. For a vector norm, write `$\lVert v\rVert$`. Use `\lvert` and `\rvert` for absolute values and `\mid` for a condition such as `$P(A\mid B)$`. Keep the escape in a table link like `[[Topic\|label]]` and check code examples separately.
- For a list of candidates, run `check_markdown_tables.py --review-math` with the usual vault root. This optional pass flags paired escaped pipes within one inline math expression in a recognized table. It skips inline code. Inspect each flagged line against its source and preview. The pass does not change files or treat the candidates as structural errors.
- Test independent study with the source and neighboring tabs closed. Can the reader explain the first unfamiliar term, reconstruct the decisive step, check the answer and tell when it changes? Repair the first gap in place. For technical procedures, trace a success and a plausible failure from input through the configured service to the observed output. Distinguish a proposal from execution, execution from task success, and saved state from external effects.
- Compare baseline and final validation against the same version. Keep whole-vault structural findings, semantic review, original-source coverage and actual execution separate. On a partial handoff, give the completed range, gaps, denominator and next unread page in chat. Do not leave a progress page in the vault or infer semantic coverage from a scan.

## Career and game lessons

For a web-based career lesson, use the web course skill's guidance on career lessons and playable examples. Keep the recruiting page, the technical documentation and the learner's own experiment separate. Describe the role and the intake with their date. Preserve the difference between a requirement, a preference and a detail the employer did not specify. Keep course exercises out of employer quotations and personal project claims.

Trace one input through the material in reading order.

1. Start with what a beginner can see, do or count. Read the smallest worked example immediately after the rule. Change just one input and predict the new result before opening the answer.
2. Assemble the published files in an empty task directory. Record the version and environment. Run the original, expose one specific failure in a scratch copy, restore and replay. Compare displayed text, returned state and durable effects separately. If a dependency is missing, mark the unrun layer and continue with the checks that are possible.
3. In a game lesson, name the starting rules and the exact action sequence. Distinguish key presses from accepted moves. Check a tie between two end conditions, a blocked action, undo and reset where applicable. Check the picture or sound separately from the event that requested it. Count paths with a stated limit and distinguish them from human play outcomes.
4. For data exercises, identify which person or attempt enters the denominator. Change a boundary timestamp, repeat one event and include one person without a later event. Recompute from the row identifiers. Revisit the summary, interview answer and route with the same definition.
5. Close the source tabs and follow one route from the map to an exercise and back. A reader should find the prerequisite, the expected result and a useful first diagnostic without consulting an audit record. Keep access failures and execution limits beside the affected claim.

For staged web-only collections with `source_files`, run `check_web_notes.py --check-source-files` from the web course skill before the final external manifest check. The former checks visible citations page by page. The latter checks the mapping in the target vault. These checks use different manifest formats. Keep both temporary and never infer sentence-level support from either result.

## Spreadsheet examples

When a note teaches an editable calculation, start with the question and
work one row by hand. State the units, legal inputs, rounding step and
expected output. Give each block a starting cell and a separator. For
recurrences, separate the initial row from the row to copy and name the
last destination. Show which input stays fixed when a formula moves.

1. Read the formulas in the final note. When recalculation is in scope,
   rebuild the example in a fresh temporary workbook from those exact
   blocks. Check the first, middle and last references after filling.
   Use only reviewed, local arithmetic. Keep untrusted workbooks, macros,
   external links and data connections out of the run.
2. Change an input so the expected answer changes. Test a boundary and
   its two neighbors. Distinguish zero, blank, text and invalid numbers.
   Check the final summary as well as each row. An error message passed
   into a later subtraction can cause a second failure.
3. Compare with an independent calculation. If two items cost 0.6 units
   each and each charge rounds to a whole unit, the total is 2. Rounding
   the invoice once gives 1. Name the rule that selects the answer.
   A total of 1 alone cannot validate probabilities. The pair −0.1 and
   1.1 sums to 1, so check each term too.
4. Record the software, version, inputs and observed values. Distinguish
   a manual calculation, saved formula text, a cached value and a fresh
   recalculation. [openpyxl](https://openpyxl.readthedocs.io/en/stable/simple_formulae.html)
   writes formulas without evaluating them. Its
   [data_only option](https://openpyxl.readthedocs.io/en/stable/tutorial.html)
   can return a previous result or no value. Report which engine actually
   recalculated the sheet and whether the copy and paste steps were tested
   in the target app. If no engine ran, give the hand check and say so.

## Evidence And Assumption Gate

- Read the whole candidate note before changing or deleting it.
- Move unique learning value into the most appropriate note or shared
  foundation first; then update links, aliases, frontmatter, and manifests.
- Do not leave audit reports, deprecated stubs, redirect placeholders, or
  generated inventories in `/notes`.
- Do not use lexical keyword replacement to make prose appear natural. A
  language warning is a review candidate until its surrounding claim is read.
- Check repeated terms separately. A technical name, a list entry and a promise can share a sentence. Preserve the source term and test the promise against its stated conditions. For access rules, identify each actor and operation, compare the result with and without an independent grant and check the final state after rollback. Use isolated synthetic data for these tests.
- Formal guarantees, theorem statements, negated claims, questions, and
  quoted source language must not be weakened merely to satisfy a heuristic.
- When a correction or update changes a learner's answer, keep both accounts together. Give the slide or original source location and a faithful short paraphrase. Cite the independent evidence with its date or version. Explain whether the difference comes from assumptions, units, a later development or an error. Identify which answer follows under each applicable condition. For a typo, show the decisive check and label the corrected result. If the reason is unknown, keep it unresolved. Carry the distinction into reviews and worked answers.
- Before declaring numerical results conflicting, align model/configuration,
  dataset and split, metric/protocol, and version/time; matching names alone do
  not establish that they describe the same object. When transferring a result
  across chapters or versions, also verify the problem statement, data, and symbols.
- Missing courseware or manifests limits source-fidelity and coverage claims,
  not independent correctness checks. Verify against suitable authoritative
  sources when available and report the two kinds of evidence separately. A
  factual paraphrase remains a claim even when it is not verbatim or labeled
  author synthesis; that label is not evidence. A missing or mismatched
  evidence-index entry is a mapping gap, not proof the claim is false: locate
  and map support for that claim before deciding whether to retain or revise it.
- Resolve page numbers only from an explicit page/slide range or list in a locator;
  numbers in formulas, method names, or explanatory prose (for example, “11-point
  summary”) are not page identifiers. Preserve the locator and check the resolved
  page set against its explicit range or list.
- Treat browser or search-result line numbers as tool-local lookup offsets; cite the source’s own printed/physical page, section, paragraph, or stable anchor separately rather than presenting extraction offsets as source-native lines.
- Open cited sections in the exact edition or paper revision used. An HTML
  page may load even if the URL fragment is absent or points to a different
  section. Match the target id, visible heading and nearby claim. If the
  section has moved, link to the verified destination or cite the document
  with its section title. For a PDF, distinguish the physical page used by
  the viewer from the printed slide number.
- When an API formula and a fixed-version implementation disagree, trace the
  actual call path and normalization, clipping, or approximation conditions.
  Record the documented contract and implementation behavior separately;
  official docs alone do not prove the implementation's numerical output.
  Check final configuration composition too: service or library defaults do
  not establish what a release bundle or profile merges. For approximations,
  set error tolerance analytically or in advance; widening it after seeing a
  discrepancy supports only a finite numerical comparison, not a theoretical
  pass. For undefined source shorthand, test plausible readings and their
  preconditions before calling it an error.
- For sentence- or claim-level audits, or when maintaining audit units, evidence IDs/locators, hashes, or evidence-producing records, read [references/sentence-review.md](sentence-review.md) before writing or reconciling those records. Ordinary note maintenance does not require this detailed ledger procedure.
