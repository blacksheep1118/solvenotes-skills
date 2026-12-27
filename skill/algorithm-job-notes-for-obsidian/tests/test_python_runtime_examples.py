import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import check_python_runtime_examples as runtime_examples


def write_note(root: Path, body: str) -> Path:
    note = root / "example.md"
    note.write_text(body, encoding="utf-8")
    return note


def test_only_immediately_marked_python_blocks_are_selected() -> None:
    text = """\
```python
unmarked = True
```

<!-- runnable: python-e2e requires=python -->
```python
assert 2 + 2 == 4
```
"""

    blocks = runtime_examples.marked_blocks(text)

    assert len(blocks) == 1
    assert blocks[0][2] == ("python",)
    assert "2 + 2" in blocks[0][1]


def test_malformed_marker_is_reported() -> None:
    issues = runtime_examples.marker_issues(
        "<!-- runnable: python-e2e -->\n```python\npass\n```\n"
    )

    assert issues == [
        (
            1,
            "invalid python-e2e marker; expected "
            "<!-- runnable: python-e2e requires=name[,name...] -->",
        )
    ]


def test_marker_shown_inside_documentation_fence_is_not_executable() -> None:
    text = """\
````markdown
<!-- runnable: python-e2e requires=python -->
```python
raise AssertionError("documentation only")
```
````
"""

    issues, blocks = runtime_examples.parse_runtime_markdown(text)

    assert issues == []
    assert blocks == []


def test_marker_must_immediately_precede_a_closed_python_fence() -> None:
    separated = (
        "<!-- runnable: python-e2e requires=python -->\n\n```python\npass\n```\n"
    )
    unclosed = (
        "<!-- runnable: python-e2e requires=python -->\n```python\npass\n"
    )

    assert runtime_examples.marker_issues(separated) == [
        (1, "python-e2e marker must immediately precede a Python fence")
    ]
    assert runtime_examples.marker_issues(unclosed) == [
        (2, "marked Python fence is not closed")
    ]


@pytest.mark.parametrize("value", ["0", "-1", "nan", "inf"])
def test_timeout_must_be_positive(value: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError, match="finite number greater than zero"):
        runtime_examples.positive_timeout(value)


def test_exact_requirement_parser_accepts_plain_pins_and_rejects_other_forms(
    tmp_path: Path,
) -> None:
    valid = tmp_path / "valid.txt"
    valid.write_text("numpy==1.26.4\npyspark==4.2.0\n", encoding="utf-8")

    assert runtime_examples.exact_requirement_versions(valid) == {
        "numpy": "1.26.4",
        "pyspark": "4.2.0",
    }
    for index, invalid_line in enumerate(("numpy>=1.26.4", "pyspark[ml]==4.2.0")):
        invalid = tmp_path / f"invalid-{index}.txt"
        invalid.write_text(invalid_line + "\n", encoding="utf-8")
        with pytest.raises(ValueError, match="expected one exact plain"):
            runtime_examples.exact_requirement_versions(invalid)


def test_exact_public_pin_accepts_local_build_but_not_another_public_version() -> None:
    assert runtime_examples.exact_version_matches("2.11.0+cpu", "2.11.0")
    assert not runtime_examples.exact_version_matches("2.11.1+cpu", "2.11.0")
    assert not runtime_examples.exact_version_matches("2.11.0+cpu", "2.11.0+cu130")


def test_java_17_requirement_rejects_older_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(runtime_examples.shutil, "which", lambda _name: "/fake/java")
    monkeypatch.setattr(
        runtime_examples,
        "run_capture",
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=0,
            stdout=b"",
            stderr=b'openjdk version "11.0.24"\n',
        ),
    )

    version, issue = runtime_examples.java_version()

    assert version == "11.0.24"
    assert issue == "java17: Java >=17 required (found 11.0.24)"


def test_main_executes_marked_python_in_isolated_temp_directory(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    write_note(
        tmp_path,
        "<!-- runnable: python-e2e requires=python -->\n"
        "```python\n"
        "from pathlib import Path\n"
        "Path('runtime-output.txt').write_text('ok', encoding='utf-8')\n"
        "assert Path('runtime-output.txt').read_text(encoding='utf-8') == 'ok'\n"
        "```\n",
    )

    result = runtime_examples.main(
        [
            "--root",
            str(tmp_path),
            "--require-marked",
            "--reviewed-local-code",
            "--timeout",
            "5",
        ]
    )

    assert result == 0
    output = capsys.readouterr().out
    assert "marked_blocks=1 executed=1 failures=0" in output
    assert not (tmp_path / "runtime-output.txt").exists()


def test_main_fails_on_unknown_requirement_before_execution(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    write_note(
        tmp_path,
        "<!-- runnable: python-e2e requires=not-a-real-runtime -->\n"
        "```python\nraise AssertionError('must not run')\n```\n",
    )

    result = runtime_examples.main(["--root", str(tmp_path), "--require-marked"])

    assert result == 1
    output = capsys.readouterr().out
    assert "unknown runtime requirement: not-a-real-runtime" in output
    assert "executed=0" in output


def test_main_reports_runtime_timeout(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    write_note(
        tmp_path,
        "<!-- runnable: python-e2e requires=python -->\n"
        "```python\nimport time\ntime.sleep(10)\n```\n",
    )

    result = runtime_examples.main(
        [
            "--root",
            str(tmp_path),
            "--require-marked",
            "--reviewed-local-code",
            "--timeout",
            "0.05",
        ]
    )

    assert result == 1
    output = capsys.readouterr().out
    assert "runtime timeout" in output
    assert "executed=0" in output


def test_runtime_environment_does_not_forward_credentials(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "must-not-leak")
    monkeypatch.setenv("PYTHONPATH", "/untrusted/import/path")

    environment = runtime_examples.runtime_environment(tmp_path)

    assert "AWS_SECRET_ACCESS_KEY" not in environment
    assert "PYTHONPATH" not in environment
    assert environment["HOME"] == str(tmp_path / "home")
    assert environment["TMPDIR"] == str(tmp_path / "tmp")


def test_main_requires_explicit_review_confirmation(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_note(
        tmp_path,
        "<!-- runnable: python-e2e requires=python -->\n```python\npass\n```\n",
    )

    result = runtime_examples.main(["--root", str(tmp_path), "--require-marked"])

    assert result == 1
    output = capsys.readouterr().out
    assert "requires explicit --reviewed-local-code confirmation" in output
    assert "executed=0" in output


def test_numeric_input_review_reports_locations_without_imports_or_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def unexpected(*_args, **_kwargs):
        pytest.fail("a numeric review must not probe packages or execute note code")

    monkeypatch.setattr(runtime_examples, "probe_requirement", unexpected)
    monkeypatch.setattr(runtime_examples, "run_capture", unexpected)
    body = (
        "### Review\n"
        "<!-- runnable: python-e2e requires=python,numpy -->\n"
        "```python\n"
        "import numpy as xp\n"
        "from numbers import Real as Scalar\n"
        "from numpy import array as make, integer as Index\n"
        "raise AssertionError('private draft')\n"
        "types = (xp.integer, xp.signedinteger, Scalar)\n"
        "if isinstance(x, Index): pass\n"
        "labels = make(x, dtype=object)\n"
        "values = xp.asarray(\n"
        "    arr, xp.object_)\n"
        "copy = values.astype('O')\n"
        "regular = xp.array(arr, dtype=xp.int64)\n"
        "text = 'xp.asarray(arr, object), xp.integer'\n"
        "# xp.asarray(x, dtype=object)\n"
        "```\n"
        "```python\nxp.asarray(x, object)\n```\n"
    )
    write_note(tmp_path, body)
    args = ["--root", str(tmp_path), "--list-marked"]
    assert runtime_examples.main(args) == 0
    assert "INPUT " not in capsys.readouterr().out
    assert runtime_examples.main([*args, "--review-numeric-inputs"]) == 0
    output = capsys.readouterr().out
    assert [line for line in output.splitlines() if line.startswith("INPUT ")] == [
        "INPUT example.md:8 check=scalar-type",
        "INPUT example.md:9 check=scalar-type",
        "INPUT example.md:10 check=object-cast",
        "INPUT example.md:11 check=object-cast",
        "INPUT example.md:13 check=object-cast",
    ]
    assert "private draft" not in output
    assert "marked_blocks=1 executed=0 failures=0" in output


def test_numeric_input_review_keeps_failures_and_repeated_blocks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    marker = "<!-- runnable: python-e2e requires=python -->\n```py\n"
    block = marker + "import numbers\nassert isinstance(x, numbers.Integral)\n```\n"
    write_note(tmp_path, block * 2 + marker + "return 1\n```\n")
    args = ["--root", str(tmp_path), "--list-marked", "--review-numeric-inputs"]
    assert runtime_examples.main(args) == 1
    output = capsys.readouterr().out
    assert "INPUT example.md:4 check=scalar-type" in output
    assert "INPUT example.md:9 check=scalar-type" in output
    assert "marked_blocks=3 executed=0 failures=1" in output


@pytest.mark.parametrize("mode", [[], ["--reviewed-local-code"], ["--list-fences", "note.md"]])
def test_numeric_input_review_needs_inventory(tmp_path: Path, mode: list[str]) -> None:
    with pytest.raises(SystemExit) as error:
        runtime_examples.main(["--root", str(tmp_path), "--review-numeric-inputs", *mode])
    assert error.value.code == 2


def test_inventory_never_probes_or_executes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def unexpected(*_args, **_kwargs):
        pytest.fail("inventory must not check installed packages or start subprocesses")

    monkeypatch.setattr(runtime_examples, "probe_requirement", unexpected)
    monkeypatch.setattr(runtime_examples, "run_capture", unexpected)
    marked = (
        "<!-- runnable: python-e2e requires=python,java17,torch -->\n"
        "```python\nraise RuntimeError('review by hand')\n```\n"
    )
    write_note(tmp_path, "```python\nthis is invalid prose!\n```\n" + marked + marked)
    templates = tmp_path / ".obsidian" / "templates"
    templates.mkdir(parents=True)
    write_note(templates, marked)
    args = ["--root", str(tmp_path), "--list-marked", "--require-marked"]
    assert runtime_examples.main(args) == 0
    assert capsys.readouterr().out.splitlines() == [
        "REVIEW example.md:5 requirements=python,java17,torch",
        "REVIEW example.md:9 requirements=python,java17,torch",
        "python_runtime_inventory marked_blocks=2 executed=0 failures=0",
    ]


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("```python\npass\n```\n", "no explicitly marked"),
        ("<!-- runnable: python-e2e -->\n", "invalid python-e2e marker"),
        (
            "<!-- runnable: python-e2e requires=python,python -->\n```py\npass\n```\n",
            "duplicate runtime requirement",
        ),
        (
            "<!-- runnable: python-e2e requires=unknown -->\n```py\npass\n```\n",
            "unknown runtime requirement: unknown",
        ),
        (
            "<!-- runnable: python-e2e requires=python -->\n```py\nif\n```\n",
            "invalid syntax",
        ),
        (
            "<!-- runnable: python-e2e requires=python -->\n```py\nreturn 2\n```\n",
            "outside function",
        ),
    ],
)
def test_inventory_reports_invalid_inputs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], body: str, message: str
) -> None:
    write_note(tmp_path, body)
    args = ["--root", str(tmp_path), "--list-marked", "--require-marked"]
    assert runtime_examples.main(args) == 1
    output = capsys.readouterr().out
    assert message in output
    assert "python_runtime_inventory" in output
    assert "executed=0" in output and "PASS " not in output


def test_inventory_rejects_execution_and_missing_directories(tmp_path: Path) -> None:
    args = ["--list-marked", "--root", str(tmp_path)]
    with pytest.raises(SystemExit) as conflict:
        runtime_examples.main([*args, "--reviewed-local-code"])
    with pytest.raises(SystemExit) as missing:
        runtime_examples.main([*args[:-1], str(tmp_path / "missing")])
    assert conflict.value.code == missing.value.code == 2


def test_list_fences_keeps_all_languages_without_loading_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def unexpected(*_args, **_kwargs):
        pytest.fail("fence inventory must never inspect dependencies or run code")

    for name in ("probe_requirement", "run_capture", "parse_runtime_markdown"):
        monkeypatch.setattr(runtime_examples, name, unexpected)
    sql = "SELECT 7;\n"
    body = (
        f"```SQL title=example\n{sql}```\n"
        "<!-- runnable: python-e2e requires=python,java17 -->\n"
        "```python\nraise RuntimeError('private body')\n```\n"
        "  ~~~sql\nSELECT 7;\n  ~~~~\n"
        "````markdown\n```python\npass\n```\n    ````\n````\n"
        "```\n```"
    )
    folder = tmp_path / "course"
    folder.mkdir()
    note = folder / "mixed.MD"
    args = ["--root", str(tmp_path), "--list-fences", "course/mixed.MD"]
    for newline in ("\n", "\r\n", "\r"):
        note.write_bytes(body.replace("\n", newline).encode("utf-8-sig"))
        assert runtime_examples.main(args) == 0
        output = capsys.readouterr().out
        assert "private body" not in output and "SELECT 7" not in output
        report = json.loads(output)
        assert report["note"] == "course/mixed.MD"
        assert report["executed"] == 0 and not report["errors"]
        rows = report["fences"]
        assert [(r["language"], r["line"], r["end"]) for r in rows] == [
            ("sql", 1, 3), ("python", 5, 7), ("sql", 8, 10),
            ("markdown", 11, 16), ("", 17, 18),
        ]
        digest = hashlib.sha256(sql.encode()).hexdigest()
        assert rows[0]["body_sha256"] == rows[2]["body_sha256"] == digest
    note.write_text(body.replace("SELECT 7", "SELECT 8", 1), encoding="utf-8")
    assert runtime_examples.main(args) == 0
    rows = json.loads(capsys.readouterr().out)["fences"]
    assert rows[0]["body_sha256"] != rows[2]["body_sha256"]


def test_list_fences_rejects_unclosed_fences_and_conflicting_modes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    note = write_note(tmp_path, "```bad`info\n~~~~sql\n~~~\n")
    args = ["--root", str(tmp_path), "--list-fences", note.name]
    assert runtime_examples.main(args) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["errors"] == ["unclosed fence on line 2"]
    assert report["executed"] == 0 and not report["fences"]
    for flag in ("--list-marked", "--reviewed-local-code", "--require-marked"):
        with pytest.raises(SystemExit) as error:
            runtime_examples.main([*args, flag])
        assert error.value.code == 2


def test_list_fences_requires_one_safe_relative_note(tmp_path: Path) -> None:
    root = tmp_path / "notes"
    root.mkdir()
    outside = write_note(tmp_path, "```sql\nSELECT 2;\n```")
    args = ["--root", str(root), "--list-fences"]
    for path in (str(outside), "../example.md", "unknown.md", "example.py"):
        assert runtime_examples.main([*args, path]) == 2
    try:
        (root / "linked.md").symlink_to(outside)
    except OSError:
        return  # Some Windows runners do not grant symlink privileges.
    assert runtime_examples.main([*args, "linked.md"]) == 2


@pytest.mark.parametrize(
    ("output", "skipped"),
    [
        (b"SKIP: tool unavailable", True),
        (b"precheck\r\n  SKIP:\tnot installed\r\nnext", True),
        (b"SKIP\n", True),
        (b"\xff\r\tSKIP\r", True),
        (b"", False),
        (b"skip: example", False),
        (b"mention SKIP: in the middle", False),
        (b"SKIP_COUNT=1\nSKIPPED\nSKIP token", False),
    ],
)
def test_explicit_skip_status(output: bytes, skipped: bool) -> None:
    assert runtime_examples.reports_skip(output) is skipped


@pytest.mark.parametrize("strict", [False, True])
def test_partial_skip_is_reported_once_and_following_block_runs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], strict: bool
) -> None:
    marker = "<!-- runnable: python-e2e requires=python -->\n```python\n"
    write_note(
        tmp_path,
        marker
        + "print('PASS: precheck')\nprint('SKIP: private detail')\n"
        + "print('SKIP: second step')\n```\n"
        + marker
        + "print('SKIP tokenizer example')\n```\n",
    )
    args = ["--root", str(tmp_path), "--require-marked", "--reviewed-local-code"]
    if strict:
        args.append("--fail-on-skip")
    assert runtime_examples.main(args) == int(strict)
    output = capsys.readouterr().out
    assert output.splitlines()[-3:] == [
        "SKIP example.md:2 requirements=python",
        "PASS example.md:8 requirements=python",
        "python_runtime_examples marked_blocks=2 executed=1 failures=0 skipped=1",
    ]
    assert "private detail" not in output


def test_stderr_skip_and_failed_process_have_distinct_outcomes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    marker = "<!-- runnable: python-e2e requires=python -->\n```python\n"
    write_note(
        tmp_path,
        marker
        + "import sys\nprint('SKIP: unused', file=sys.stderr)\n```\n"
        + marker
        + "print('SKIP: earlier step')\nraise SystemExit(3)\n```\n",
    )
    args = ["--root", str(tmp_path), "--reviewed-local-code"]
    assert runtime_examples.main(args) == 1
    output = capsys.readouterr().out
    assert "SKIP example.md:2 requirements=python" in output
    assert "FAIL example.md:7: runtime exit 3" in output
    assert "marked_blocks=2 executed=0 failures=1 skipped=1" in output
    assert "PASS " not in output


@pytest.mark.parametrize("mode", [[], ["--list-marked"], ["--list-fences", "example.md"]])
def test_fail_on_skip_does_not_authorize_execution(tmp_path: Path, mode: list[str]) -> None:
    with pytest.raises(SystemExit) as error:
        runtime_examples.main(["--root", str(tmp_path), "--fail-on-skip", *mode])
    assert error.value.code == 2
