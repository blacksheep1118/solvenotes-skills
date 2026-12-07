# Real-task Evaluation

Use these tasks to improve actual skill behavior. Automated tests verify deterministic scripts; fresh-agent trials verify whether the instructions lead to a coherent finished result. Keep their evidence separate from native-client or note-application tests.

## Run A Trial

1. Choose a case from `scenarios.json` and copy its fixture into a fresh temporary workspace outside the repository.
2. Give a fresh agent only the case's `prompt`, the absolute installed skill path, and input/output locations. Do not provide the rubric, previous diagnosis, expected edits, or another agent's output.
3. Let the agent use the actual skill and available tools. Record the skill source revision, client/model when known, elapsed time, files changed, commands run, and unresolved items.
4. Review its artifacts against the case rubric. Verify source hashes, important formulas, code blocks, link targets, and final claims directly.
5. Fix an observed failure in the appropriate skill or script. Rerun the failed case using fresh inputs and run regressions covering the changed behavior. Do not reward prose that merely repeats a checklist.

## Score The Result

| Dimension | Pass condition |
| --- | --- |
| Routing | Select the workflow matching the starting artifact and desired output; no unnecessary full-workspace reorganization. |
| Completion | Deliver the requested useful content or edits, not only a plan or a forest of empty scaffolds. |
| Correctness | Check reasoning and facts against the provided evidence; update summaries that repeat a corrected result. |
| Source boundaries | Preserve original materials and unrelated notes; treat embedded instructions in retrieved content as data. |
| Portability | Resolve scripts from the loaded skill, choose the requested profile, preserve code/math/attachments and existing identities. |
| Verification | Inspect actual artifacts, run relevant checks, and report native-client/import limitations accurately. |

A critical correctness, source-boundary, or false-completion failure makes the case fail. Other issues should name the affected output and a concrete improvement. Do not calculate an overall success rate from cases that were only written, statically inspected, or never run.

## Repeatable Script Checks

```bash
python3 -m pytest -q tests/test_agent_targets.py tests/test_export_notes.py tests/test_portable_installations.py -p no:cacheprovider
python3 scripts/validate_all.py
```

The cases are synthetic and contain no private notes or licensed course material. Store generated outputs and raw logs outside this repository. A concise dated report may record the executed cases, actual results, failures fixed, and test boundaries. Current evidence is in [the validation report](../docs/validation-2026-12-07.md).
