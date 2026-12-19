"""Table source structure and diagnostic positions."""

import json
import sys

import check_markdown_tables as checks
import pytest

HEAD = "| Topic | Evidence |\n| :--- | ---: |\n"
ROW = r"| Item | [[Place\|label]] |" + "\n"


def scan(text, tmp_path, monkeypatch, capsys, *args):
    path = tmp_path / "example.md"
    path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(checks, "markdown_files", lambda: [path])
    monkeypatch.setattr(checks, "rel", lambda _: "example.md")
    monkeypatch.setattr(sys, "argv", ["check_markdown_tables.py", "--json", *args])
    status = checks.main()
    result = json.loads(capsys.readouterr().out)
    assert status == int(bool(result["table_issues"]))
    return result


@pytest.mark.parametrize(
    ("text", "line"),
    [
        (HEAD + "\n" + ROW * 3, 4),
        ("| A | B |\n--- | ---\n\n" + ROW, 4),
        (HEAD + ROW + " \t\n\n" + ROW * 2, 6),
        (HEAD + "\n| A | B | extra |\n", 4),
        ("---\nname: demo\n---\n\n" + HEAD + ROW + "\n" + ROW, 9),
        ("  | A | B |  \n  | --- | --- |  \n\n  | x | y |\n", 4),
        (HEAD + "\n" + ROW + "\n" + HEAD + ROW, 4),
        ("| A | B |\n\n| --- | --- |\n" + ROW, 3),
    ],
)
def test_rows_detached_by_blank_line(text, line, tmp_path, monkeypatch, capsys):
    result = scan(text, tmp_path, monkeypatch, capsys)
    assert result["table_issues"] == 1
    assert result["issues"][0].startswith(f"example.md:{line}:")
    assert "blank line" in result["issues"][0]


@pytest.mark.parametrize(
    ("text", "count"),
    [
        (HEAD, 1),
        (HEAD + ROW + "| - | - |\n" + ROW, 1),
        ("| A | B |\n--- | ---\n" + ROW, 1),
        ("| A | B |\n|-|-|\n" + ROW, 1),
        ("---\nexample: |\n  | A | B |\n  | --- | --- |\n---\n" + HEAD + ROW, 1),
        (HEAD + ROW + "\n" + HEAD + ROW, 2),
        (HEAD + ROW + "\n| One |\n| --- |\n| A |\n", 2),
        (HEAD + ROW + "\nText.\n\n" + ROW, 1),
        (HEAD + ROW + "\n|x|\n", 1),
        (HEAD + "\n~~~md\n" + HEAD + "\n" + ROW + "~~~\n", 1),
        ("````\n```\n" + HEAD + "\n" + ROW + "````\n", 0),
        ("    | A | B |\n    | --- | --- |\n\n    | a | b |\n", 0),
        (HEAD + ROW + "\n```text\nhello\n```\n\n" + ROW, 1),
        ("| Label | Link |\n| --- | --- |\n| a | [[Note\\|caption]] |\n", 1),
    ],
)
def test_distinct_or_non_table_content(text, count, tmp_path, monkeypatch, capsys):
    result = scan(text, tmp_path, monkeypatch, capsys)
    assert result == {"tables_checked": count, "table_issues": 0, "issues": []}


@pytest.mark.parametrize(
    ("text", "kind"),
    [(HEAD + "| A | B | C |\n", "table row"), ("| A | B |\n| --- |\n", "separator")],
)
def test_column_regressions(text, kind, tmp_path, monkeypatch, capsys):
    result = scan(text, tmp_path, monkeypatch, capsys)
    assert result["table_issues"] == 1
    assert result["issues"][0].startswith(f"example.md:{text.count(chr(10))}: {kind}")


@pytest.mark.parametrize(
    ("row", "flag"),
    [
        (r"| A | $\|u-v\|_2$ |", True),
        (r"| A | $s/\|w\|$ and $\|x\|$ |", True),
        (r"| $\|x\|_2$ | [[Note\|label]] |", True),
        (r"| A | $\lVert u-v\rVert$ |", False),
        (r"| A | $P(a\mid b)$ |", False),
        (r"| A | $a\|b$ and $b\|c$ |", False),
        (r"| A | [[X\|left]] and [[Y\|right]] |", False),
        (r"| A | `$\|x\|$` |", False),
        (r"| A | ```example `` $\|x\|$``` |", False),
        (r"| A | \$\|x\|\$ |", False),
    ],
)
def test_math_review_is_opt_in(row, flag, tmp_path, monkeypatch, capsys):
    text = "---\nname: example\n---\n\n" + HEAD + row + "\n"
    default = scan(text, tmp_path, monkeypatch, capsys)
    assert default == {"tables_checked": 1, "table_issues": 0, "issues": []}
    result = scan(text, tmp_path, monkeypatch, capsys, "--review-math")
    assert result["table_issues"] == 0
    assert result["math_review_count"] == int(flag)
    if flag:
        assert result["math_reviews"][0].startswith("example.md:7:")
        assert r"\lVert" in result["math_reviews"][0]
    else:
        assert result["math_reviews"] == []


def test_review_skips_code_and_preserves_structure_failures(tmp_path, monkeypatch, capsys):
    row = r"| A | $\|z\|$ |" + "\n"
    text = "~~~\n" + HEAD + row + "~~~\n" + row + "\n" + HEAD + row + "| A | B | C |\n"
    result = scan(text, tmp_path, monkeypatch, capsys, "--review-math")
    assert result["math_review_count"] == result["table_issues"] == 1
    assert result["math_reviews"][0].startswith("example.md:10:")
    assert result["issues"][0].startswith("example.md:11:")


def test_review_header_text_output(tmp_path, monkeypatch, capsys):
    source = r"| $\|z\|$ | units |" + "\n|---|---|\n" + ROW
    path = tmp_path / "header.md"
    path.write_text(source, encoding="utf-8")
    monkeypatch.setattr(checks, "markdown_files", lambda: [path])
    monkeypatch.setattr(checks, "rel", lambda _: "header.md")
    monkeypatch.setattr(sys, "argv", ["check_markdown_tables.py", "--review-math"])
    assert checks.main() == 0
    output = capsys.readouterr().out
    assert "math_review_count 1" in output
    assert "REVIEW header.md:1:" in output
    assert path.read_text(encoding="utf-8") == source
