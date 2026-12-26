# Solvenotes maintenance operations

Read before running a maintenance profile, changing a Notes lock, or building a requested export. The command examples explicitly assume the source repository root and Bash; installed bundles require resolved absolute paths. Keep the original Solvenotes layout while exporting separate portable copies.

## Contents

- [Required environment](#required-environment)
- [Main commands](#main-commands)
- [Editing and deletion rules](#editing-and-deletion-rules)
- [Review worked examples in context](#review-worked-examples-in-context)

## Required environment

Set the vault explicitly before invoking a maintenance command:

```bash
export SOLVENOTES_VAULT_ROOT=/absolute/path/to/solvenotes/notes
RUN_TMP="$(mktemp -d)"
export RUN_TMP TMPDIR="$RUN_TMP" SOLVENOTES_TMP_ROOT="$RUN_TMP"
# Only after preparing a manifest here, when source coverage is needed:
export SOLVENOTES_MANIFEST_ROOT="$RUN_TMP/source-manifests"
```

Each maintenance subprocess is bounded by `SOLVENOTES_STEP_TIMEOUT` seconds
(180 by default). The timeout wrapper reports the command, elapsed time, and
stdout/stderr tails, and terminates the child process group where the platform
supports it.

The scripts accept `--root` where documented, but the environment variable is
the stable interface used by the full gate and by agents. The skill must fail
clearly rather than silently treating its own `skill/` directory as a vault.
Run `scripts/doctor.py --profile PROFILE --strict` before a long gate when the
environment is uncertain. It reads the shared validation-profile contract and
reports the selected interpreter, dependency versions, system tools, vault
path, and Skills path without using machine-specific fallbacks.

## Main commands

When a display equation contains a line consisting of a single `$`, inspect
the rendered equation and the neighboring lines. A missing second dollar at
two adjacent boundaries can turn separate equations into one block. Use
`$$` on both sides of each display. Keep literal dollar signs escaped as
`\$` inside math. The formula check does not typeset the result.

From the Skills repository. The package and verification commands in this block
are conditional: use them only when the user requests an export and local
guidance permits package mode.

```bash
SOLVENOTES_VAULT_ROOT=/absolute/path/to/notes \
  bash skill/solvenotes-vault-maintainer/scripts/dev_check.sh vault-basic

# Run source coverage only when a task manifest is prepared under RUN_TMP.
SOLVENOTES_VAULT_ROOT=/absolute/path/to/notes \
SOLVENOTES_MANIFEST_ROOT="$RUN_TMP/source-manifests" \
  bash skill/solvenotes-vault-maintainer/scripts/dev_check.sh vault-full

SOLVENOTES_VAULT_ROOT=/absolute/path/to/notes \
SOLVENOTES_PYTHON_BIN=/absolute/path/to/solvenotes-runtime/bin/python \
SOLVENOTES_RUNTIME_REVIEWED=1 \
JAVA_HOME=/absolute/path/to/jdk-17 \
PATH="/absolute/path/to/jdk-17/bin:$PATH" \
  bash skill/solvenotes-vault-maintainer/scripts/dev_check.sh vault-runtime

SOLVENOTES_VAULT_ROOT=/absolute/path/to/notes \
  bash skill/solvenotes-vault-maintainer/scripts/dev_check.sh online \
  --changed-only --max-urls 100 --timeout 10 --total-timeout 300

python3 skill/solvenotes-vault-maintainer/scripts/package_vault.py \
  --root /absolute/path/to/notes \
  --output "$RUN_TMP/solvenotes-notes-clean.zip" \
  --manifest-output "$RUN_TMP/solvenotes-notes-PACKAGE-MANIFEST.json"

python3 skill/solvenotes-vault-maintainer/scripts/verify_vault_package.py \
  "$RUN_TMP/solvenotes-notes-clean.zip" \
  --sidecar "$RUN_TMP/solvenotes-notes-PACKAGE-MANIFEST.json"

python3 skill/solvenotes-vault-maintainer/scripts/package_workspace.py \
  --root /path/to/solvenotes \
  --output "$RUN_TMP/solvenotes-workspace.zip" \
  --manifest-output "$RUN_TMP/solvenotes-workspace-BUILD-MANIFEST.json"

python3 skill/solvenotes-vault-maintainer/scripts/verify_workspace_package.py \
  "$RUN_TMP/solvenotes-workspace.zip" \
  --sidecar "$RUN_TMP/solvenotes-workspace-BUILD-MANIFEST.json"
```

Before changing the formal Notes lock, run
`validate_notes_candidate.py --notes-root ... --skills-root ... --skills-ref ...`.
It creates a temporary detached worktree for the target commit and installs its
dependency closure there, then validates the real Notes vault through an
override lock without changing the formal lock. Use this helper only where local
workspace rules permit temporary worktrees; otherwise validate the committed
checkout with the approved temporary install and override-lock process.
Candidate validation defaults to `vault-full`, which
requires an explicit `SOLVENOTES_MANIFEST_ROOT` and reports `source_audit: PASS`
only after the full gate succeeds. This status covers automated manifest and
source-coverage checks, not semantic or visual review. For the current source-independent local
release check, pass `--validation-profile vault-basic`; its report must say
`source_audit: NOT_RUN` and does not establish source coverage. Package
construction is not part of the default candidate gate. Add `--verify-package`
only when the user requests an export and local guidance permits package mode.
Only after the applicable candidate checks pass should
`update_notes_skill_lock.py --write` be used.

```bash
python3 skill/solvenotes-vault-maintainer/scripts/validate_notes_candidate.py \
  --notes-root /absolute/path/to/notes \
  --skills-root /absolute/path/to/skills \
  --skills-ref "$SKILLS_SHA" \
  --validation-profile vault-basic
```

The default candidate profile remains `vault-full`; selecting `vault-basic` is
explicit and records that source audit was not run. A full candidate gate must
use the task's prepared temporary manifest root. When a release closes a
dependency-backed execution gap, update the formal lock after candidate
validation, then run `vault-runtime` against the clean Skills commit and updated
lock before committing Notes. Report the selected profile and runtime gate
separately; neither a passing candidate gate nor an optional package check
implies ONNX or Spark execution.

The Notes learning package embeds a deterministic file manifest and excludes
Git metadata, macOS sidecar files, Obsidian local workspace/graph state, hidden
CI infrastructure, caches, compiled files, and previous exports. Verify it
without extraction before delivery. The workspace diagnostic package
intentionally keeps only the necessary hidden CI files under `notes/.github/`.
It must not write an archive into the vault by default.

`package_workspace.py` is a separate maintainer diagnostic package for the
four-part workspace (`AGENT.md`, `agent/`, `notes/`, and `skills/`). It keeps
source files but excludes Git history, local Obsidian state, caches, archives,
local configuration, and machine-specific metadata. It writes a non-secret
`BUILD-MANIFEST.json` into the ZIP and to the explicitly selected sidecar
path; both outputs should remain outside the workspace.

`online` is an explicit, read-only external URL audit. It is separate from
`quick`, `full`, and ordinary CI. It deduplicates HTTP(S) URLs from Markdown,
stores response records under `$SOLVENOTES_TMP_ROOT/solvenotes-web-cache` by default, and
distinguishes redirects, authentication/paywalls, robots or rate limits,
temporary failures, and confirmed missing resources. Use
`--offline-cache-only` for a repeatable cache-only report. Unit tests use
mocked responses; transport status alone is not a semantic or visual review.
`--timeout` bounds one request and `--total-timeout` bounds the whole scan.

`vault-runtime` is likewise explicit and separate from `vault-full` and
ordinary public CI. It first checks the pinned optional environment, then
executes only Python fences immediately preceded by an exact `python-e2e`
marker. Missing dependencies, unsupported Java, no marked coverage, timeout,
excessive output, or a nonzero example exit must fail; none may be reported as
a passing skip. It is a reviewed-local-code gate rather than an OS sandbox and
must not run on untrusted pull requests. Read the algorithm skill's
`references/python-runtime-validation.md` before using this mode.

For the complete workspace surface, run
`check_workspace_guidance.py --workspace-root /path/to/solvenotes`. It checks
the singular `agent/` boundary, portable guidance paths, the Notes lock, and
that the Notes workflow does not carry a second Skills SHA. It is a local
guidance check, not a replacement for Notes content validation.
The companion `check_documented_commands.py` checks script paths named by the
workspace guidance and Skill documentation without executing arbitrary shell
blocks; only paths that resolve to real files are accepted.
## Editing and deletion rules

The maintenance gate must check, as applicable:

- links, ambiguous links, frontmatter, formulas, headings, tables, special
  directories, source coverage, and repository hygiene;
- high-confidence template residue, duplicate paragraphs, placeholder text,
  and empty notes;
- the nine-direction algorithm contract, DSA/C++ entry points, and explicit
  runnable C++17 blocks;
- Ordinary Python fenced examples are parsed with `ast` without executing
  them; the separate `vault-runtime` gate may execute only reviewed
  `python-e2e` blocks and must fail if declared dependencies are unavailable;
- context-sensitive naturalness candidates, high-confidence placeholders, and
  exact repeated paragraphs, sentences, and language-like list items without
  mechanically rewriting formal prose;
- clean export contents and absence of local Obsidian state.

Checks should report context and confidence. A checker may fail on a confirmed
structural violation, but it must not rewrite a note or classify every mention
of a word such as “保证” or “解决” as a factual error.

The strict naturalness check reports `literal_paragraph_break` when Chinese
sentence punctuation is immediately followed by the literal characters `\n\n`
or `\r\n\r\n` and another Han character. Inspect the reported line in the saved
file. If the two sentences belong in separate paragraphs, insert a real blank
line. If the lesson discusses the literal text, use a code span or fenced
example. Never replace escape sequences across an entire file.

For example, in `不保证时限，但服务保证所有订单成功`, the denial concerns
timing. The second clause makes a claim about every order. Ask which failures
were covered and whether a counterexample exists. Check the displayed sentence
in context, including adjacent lines. The checker looks for repeated uses of
“保证” on one line and uses punctuation, table cells and contrastive words
to separate them. It cannot infer every omitted subject or qualifier.

Read word boundaries before treating a match as an assertion. In `担保证券`,
the characters 保 and 证 belong to separate words. A list of credit support
arrangements may include `第三方保证`, while `第三方保证所有订单送达` makes
a promise. The person in `保证人的偿付能力` is a guarantor. A sentence
such as `系统保证人员到位` still needs evidence. In `两项指标无必然联系`, identify the proposed implication
and test it with a counterexample. Keep any separate claim of success
in the same sentence under review.

For 几乎必然, check what probability model the author has in mind. Two
independent draws from a continuous distribution coincide with probability
zero. Rounding both values to whole numbers can give them a positive
chance of matching. Identify the distribution, any independence assumption
and how the observations are represented. Keep the distinction between
probability one and a claim about every possible outcome. The checker
recognizes a limited set of nearby mathematical subjects and leaves the
proof to the reviewer. A separate prediction about a service still needs
evidence.

Check each condition against the conclusion it governs. For example,
`若整数为偶数，且大于二，则它必然是合数` follows by factoring out
two. At the boundary, two itself is prime. An explicit premise can still
be insufficient, so check the proof and try a boundary case. A later
unconditional claim in the same sentence needs its own evidence. The
language checker keeps the strongest finding for each repeated term in
a sentence.

## Review worked examples in context

Read the question and work it once without the surrounding page. In a table
use an explicit topic, worked explanation and source header. Put the givens
and the reasoning in the explanation cell. Name the local file and slide or
mark an original exercise in the source cell. If the answer changes at a
boundary, show the changed input and its effect.

A practice section can direct the reader to other notes. A short navigation
heading followed only by a list of links can count as a reference. A prompt
beside a link or inside its label still needs an answer. For code, check
whether a label deliberately introduces an example. Strings such as
`sample-42` and `case_demo` inside code can be data or identifiers.
Read the inputs and expected output together before deciding whether an
exercise is complete.
