# Solvenotes semantic review

Read before a semantic correction, content migration, or claim-level audit. Refer directly to `sentence-review.md` for detailed evidence ledger work; ordinary note maintenance does not require that ledger.

## Contents

- [Evidence And Assumption Gate](#evidence-and-assumption-gate)

## Evidence And Assumption Gate

- Read the whole candidate note before changing or deleting it.
- Move unique learning value into the most appropriate note or shared
  foundation first; then update links, aliases, frontmatter, and manifests.
- Do not leave audit reports, deprecated stubs, redirect placeholders, or
  generated inventories in `/notes`.
- Do not use lexical keyword replacement to make prose appear natural. A
  language warning is a review candidate until its surrounding claim is read.
- Formal guarantees, theorem statements, negated claims, questions, and
  quoted source language must not be weakened merely to satisfy a heuristic.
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
