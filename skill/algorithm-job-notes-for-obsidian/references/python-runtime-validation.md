# Dependency-backed Python note validation

## Contents

- [Reviewing examples in multiple languages](#reviewing-examples-in-multiple-languages)
- [Inventory before execution](#inventory-before-execution)
- [Checking numeric inputs](#checking-numeric-inputs)
- [Reading a partial run](#reading-a-partial-run)
- [Trust boundary](#trust-boundary)
- [Validated direct-dependency baseline](#validated-direct-dependency-baseline)

Use the execution mode only when the user asks to execute dependency-backed Python
examples or to close a previously reported runtime gap. It is deliberately
separate from root `pytest`, `scripts/validate_all.py`, and `vault-full` so the
public Skill CI remains small, offline, and self-contained.

## Reviewing examples in multiple languages

For one final Markdown file, reconcile the saved examples with the checks
you actually performed. Set `SKILL_ROOT` to the folder containing `SKILL.md`.
Pass a path relative to the review root.

```bash
python3 "$SKILL_ROOT/scripts/check_python_runtime_examples.py" \
  --root /absolute/path/to/notes --list-fences "course/mixed.md"
```

This read-only mode prints JSON with one entry per closed fence recognized
by the line scanner, in source order and including duplicates.
`line` and `end` are the one-based opening and closing lines.
`language` is the lowercased first info word,
empty for a bare fence and `other` for a nonstandard label.
`body_sha256` hashes the UTF-8 body with line endings normalized to LF,
including the newline before the closing line when the body is nonempty.
It excludes both delimiters and leaves indentation intact.

The scanner covers literal backtick and tilde fences with up to three
leading spaces. It treats a longer outer fence containing shorter examples
as one block. Review quoted blocks, lists and other Markdown containers
by hand. Their indentation may cause missed or extra matches. An unclosed
fence produces an error and a nonzero exit. Check
the exit status, `errors` and the expected languages and counts. An empty
inventory has no examples to verify. Keep file names and hashes private.

For example, suppose a lesson contains two SQL queries and a Python fit.
A temporary test built from the draft might cover only the first query.
Compare the two final SQL bodies with the exact inputs you checked, in
order and including repeats. If either changed, revisit that example.
With training excluded, leave the fit unexecuted and check its stated
arithmetic on fixed numbers. Record which blocks were inspected, which
were executed and what each test asserted. This inventory does not parse
SQL, check Python markers, probe dependencies or run any note code.
Use `--list-marked` separately for the static Python checks.

## Inventory before execution

For static review, set `SKILL_ROOT` to the directory containing `SKILL.md`.
The following command only reads Markdown and checks marked examples.
It does not run note code, probe installed packages or start Java.

```bash
python3 "$SKILL_ROOT/scripts/check_python_runtime_examples.py" \
  --root /absolute/path/to/notes --list-marked --require-marked
```

Each `REVIEW` line identifies the opening fence and declared requirements.
The checker validates markers, known requirement names and Python syntax
with the current interpreter. `--require-marked` makes an empty inventory
fail. A clean inventory ends with
`python_runtime_inventory marked_blocks=N executed=0 failures=0`.
This leaves dependency versions, behavior, resource use and permission to
execute unverified. The list cannot distinguish arithmetic from training.

Read each block and its callees before choosing any execution. Check for
parameter updates even in a plain Python loop. If a page mixes allowed
checks with excluded work, keep that page static. Check the mathematics
separately using fixed inputs. For an authorized subset of complete pages,
copy only the reviewed, unchanged pages into a fresh temporary directory,
verify the copies and list the directory again. Confirm all locations and
dependencies before substituting `--reviewed-local-code` for `--list-marked`.
Report the exact subset and counts. Only the full reviewed runtime profile
below can establish a whole-vault runtime result.

## Checking numeric inputs

To find examples where a value can lose its units, request line numbers
during the static inventory.

```bash
python3 "$SKILL_ROOT/scripts/check_python_runtime_examples.py" \
  --root /absolute/path/to/notes --list-marked --review-numeric-inputs
```

An `INPUT` line gives the file, one-based Markdown line and a check to make.
For a multiline conversion the line points to the start of the call.

- `scalar-type` locates references to broad NumPy integer or number types
  and abstract numeric classes such as `numbers.Real`. For a count, try `np.int64(1)`,
  `True` and `np.timedelta64(1, "ns")`. Only the first denotes one item.
  In NumPy 1.26.4 the duration passes an `np.integer` check at runtime.
  [Static typing](https://numpy.org/doc/stable/reference/typing.html)
  treats this hierarchy differently.
- `object-cast` locates explicit object dtypes in `np.array`, `np.asarray`,
  `np.asanyarray` and `.astype`. In NumPy 1.26.4 a list containing a NumPy
  duration keeps its scalar when converted to an object array. A
  `timedelta64[ns]` array converted to object can yield Python integers.
  Check the original dtype before conversion. Compare the NumPy
  [conversion table](https://numpy.org/doc/stable/reference/arrays.datetime.html)
  for other units.

Review each site's input contract. For an integer array, dtype kinds `i`
and `u` identify signed and unsigned integers. For a mixed list, inspect
the individual values before coercion. Include the expected valid case
and the input that used to slip through in a regression test.

These hints include guarded uses. They leave the inventory exit status
unchanged. The scan recognizes simple import aliases within a fence.
It does not resolve scope, shadowed names, computed dtypes or wrapper
calls. It cannot certify an input check or authorize execution.

## Reading a partial run

Suppose the first example checks a local array. The next checks a file
format, then finds that an optional conversion tool is unavailable. Have
the second example print `SKIP: converter unavailable` on its own line.
The runner reports the block location and keeps the reason local.

```text
PASS example.md:2 requirements=python
SKIP example.md:8 requirements=python
python_runtime_examples marked_blocks=2 executed=1 failures=0 skipped=1
```

Only one block completed all its checks. The second process ran and exited
normally, but one step was skipped. Count that block once under `skipped`,
even if it printed several skip lines. Check which step was missing before
describing the result. To verify conversion, rerun the reviewed example with
a trusted tool and compare the converted output with an independent reference.

Use a standalone uppercase `SKIP` or start a line with `SKIP:` on standard
output or standard error. Leading spaces and tabs are allowed. The checker
does not infer skips from general prose or detect silent early returns.
Timeouts, excessive output and nonzero exits take priority over a skip.
A missing declared requirement still fails preflight.

By default an optional skip alone leaves the exit status at zero. For a
reviewed subset that must have at least one example and no skipped steps,
pass `--require-marked --reviewed-local-code --fail-on-skip` to the Python
checker. An explicit skip then gives exit status 1 after the remaining
examples have been checked. Both inventory modes stay read-only.

## Trust boundary

Only execute a Python fence when all of the following hold:

- the code block is self-contained and has been read in full;
- it is immediately preceded by one exact marker;
- the marker lists every non-stdlib runtime dependency;
- inputs are synthetic or explicitly authorized;
- files, Spark local storage, and intermediate models stay in a temporary
  directory.

This is a trusted-local-code gate, not an operating-system sandbox. The
checker strips credential-like inherited environment state, uses isolated
Python mode, and gives each block a temporary home and working directory, but
it cannot prevent an intentionally hostile block from reading an absolute
path, opening a network connection, or detaching a process on every supported
platform. Review every marked block in full. Never invoke this gate for an
untrusted pull request or as ordinary public CI.

Marker syntax:

````markdown
<!-- runnable: python-e2e requires=python,numpy,torch,onnx,onnxscript,onnxruntime -->
```python
# reviewed self-contained example
```
````

Supported requirement names are `python`, `numpy`, `torch`, `onnx`,
`onnxruntime`, `onnxscript`, `pyspark`, and `java17`. An unknown name, malformed
marker, missing package, old Java runtime, syntax error, timeout, nonzero exit,
or excessive output is a hard failure. The checker never turns missing
dependencies into a passing skip.

## Validated direct-dependency baseline

Install the known-good Python set with Python 3.10 or newer into a dedicated
environment outside the Notes and Skills repositories. From a Skills source
checkout, use:

```bash
python3 -m venv /absolute/path/to/solvenotes-runtime
/absolute/path/to/solvenotes-runtime/bin/python -m pip install \
  -r skill/algorithm-job-notes-for-obsidian/requirements-runtime.txt
```

From a synchronized installed mirror, the equivalent requirements path is
`/absolute/path/to/.codex/skills/algorithm-job-notes-for-obsidian/requirements-runtime.txt`.

PySpark 4.2 requires Java 17 or newer. Set `JAVA_HOME` and put its `bin`
directory first on `PATH`; do not rely on a GUI application's inherited shell
state. The runtime gate itself is offline and never installs or downloads
packages.

This file pins the direct packages exercised by the marked examples; it is not
a hash-locked transitive dependency lockfile. Preserve the validated
interpreter/platform details in the test report, run `python -m pip check`, and
rerun the authorized marked examples after a fresh resolution or platform change.
Report any exclusions when describing the result.

Run from the Skills source repository:

```bash
SOLVENOTES_VAULT_ROOT=/absolute/path/to/notes \
SOLVENOTES_PYTHON_BIN=/absolute/path/to/solvenotes-runtime/bin/python \
SOLVENOTES_RUNTIME_REVIEWED=1 \
JAVA_HOME=/absolute/path/to/jdk-17 \
PATH="/absolute/path/to/jdk-17/bin:$PATH" \
  bash skill/solvenotes-vault-maintainer/scripts/dev_check.sh vault-runtime
```

For a synchronized installed mirror, keep the same environment variables but
use its flat entry point instead:

```bash
bash /absolute/path/to/.codex/skills/solvenotes-vault-maintainer/scripts/dev_check.sh \
  vault-runtime
```

The preflight reports the selected interpreter and package versions. The
runtime checker then executes each marked block in its own temporary working
directory with a bounded process tree. Each block defaults to 180 seconds via
`SOLVENOTES_RUNTIME_EXAMPLE_TIMEOUT`; the complete runtime step has a separate
3600-second default via `SOLVENOTES_RUNTIME_GATE_TIMEOUT`. Both must be finite
positive numbers, and the complete-gate budget must not be smaller than the
per-example budget. The complete budget is still an aggregate safety cutoff;
if it expires, the outer runner reports `TIMEOUT` and may stop the checker
before its summary line. Set either only to a reviewed value. A complete run
with no reported skips or failures includes one `PASS` line per block and
ends with the following summary.

```text
python_runtime_examples marked_blocks=N executed=N failures=0
```

PySpark local mode starts a Java gateway that binds a loopback socket. If a
host sandbox rejects that bind with `java.net.SocketException: Operation not
permitted` followed by `JAVA_GATEWAY_EXITED`, the packages have not thereby
failed validation: rerun the same reviewed command with explicit permission
for local loopback execution. Do not weaken the dependency gate or relabel the
failure as a missing PySpark/Java installation.

The current dependency baseline follows the official
[PyTorch ONNX exporter](https://docs.pytorch.org/docs/stable/onnx.html),
[ONNX Runtime CPU install](https://onnxruntime.ai/docs/install/), and
[PySpark installation](https://spark.apache.org/docs/latest/api/python/getting_started/install.html)
contracts. Refresh the pinned file intentionally and rerun both the Skill tests
and real marked examples before changing it.
