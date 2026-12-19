"""Table source structure and diagnostic positions."""

import json
import sys

import check_markdown_tables as checks
import pytest

HEAD = "| Topic | Evidence |\n| :--- | ---: |\n"
ROW = r"| Item | [[Place\|label]] |" + "\n"


def scan(text, tmp_path, monkeypatch, capsys):
    path = tmp_path / "example.md"
    path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(checks, "markdown_files", lambda: [path])
    monkeypatch.setattr(checks, "rel", lambda _: "example.md")
    monkeypatch.setattr(sys, "argv", ["check_markdown_tables.py", "--json"])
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
