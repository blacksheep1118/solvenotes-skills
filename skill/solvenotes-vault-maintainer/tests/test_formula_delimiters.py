"""Check display delimiters and LaTeX row breaks independently."""

import json
import sys
from types import SimpleNamespace

import check_all_notes
import check_formulas
import pytest
from notes_utils import split_block_math

STACK_TABLE = r"""| Input | Stack | Action |
| --- | --- | --- |
| `aab` | $S\$$ | Start |
| `aab` | $aTb\$$ | Expand |
| `ab` | $Tb\$$ | Match |
| `ab` | $Tab\$$ | Expand |
| `ab` | $ab\$$ | Expand |
| `b` | $b\$$ | Match |
| $\varepsilon$ | $\$$ | Match |
"""


@pytest.mark.parametrize("slashes", range(6))
def test_backslash_parity_preserves_prose_and_formula_content(slashes):
    prefix = "prefix " + "\\" * slashes
    text = prefix + "$$x$$ suffix"
    expected = [prefix, "x", " suffix"] if slashes % 2 == 0 else [prefix + "$$x", " suffix"]
    assert split_block_math(text) == expected


def test_escaped_dollar_does_not_consume_following_display_delimiter():
    assert split_block_math(r"\$$$x$$") == [r"\$", "x", ""]


def test_inline_stack_dollars_are_not_formula_blocks():
    assert check_formulas.block_formulas(STACK_TABLE) == []
    assert check_formulas.block_formulas(STACK_TABLE + "\n$$\nx=1\n$$\n") == ["\nx=1\n"]


def test_code_is_still_excluded_from_formula_blocks():
    text = "`$$`\n~~~latex\n$$\n~~~\n    $$\n\n$$x$$\n"
    assert check_formulas.block_formulas(text) == ["x"]


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        (r"\begin{pmatrix}a\\\frac{b}{2}\end{pmatrix}", []),
        (r"\begin{bmatrix}\sum_i a_i\\\sum_j b_j\end{bmatrix}", []),
        (r"\begin{aligned}a&=1\\\theta&=\begin{matrix}x\\\alpha\end{matrix}\end{aligned}", []),
        (r"\begin{cases}a&x<0\\\beta&x\ge0\end{cases}", []),
        (r"\begin{array}{c}a\\ \lambda\end{array}", []),
        (r"\begin{align*}a &= 1\\\prod_i b_i &= 2\end{align*}", []),
        (r"\begin{matrix}a\\frac{1}{2}\end{matrix}", ["double-escaped"]),
        (r"\begin{matrix}a\\\\frac{1}{2}\end{matrix}", ["double-escaped"]),
        (r"\begin{matrix}a\\\theta\\alpha\end{matrix}", ["double-escaped"]),
        (r"\begin{matrix}a\\\theta\end{matrix}\\\beta", ["double-escaped"]),
        (r"\begin{matrix}a\\\theta\end{pmatrix}", ["double-escaped"]),
        (r"\begin{matrix}a\\\theta", ["double-escaped"]),
        (r"\\begin{matrix}a\\\theta\\end{matrix}", ["double-escaped"]),
        (r"x=\\frac{a}{b}", ["double-escaped"]),
        (r"x=\\\theta", ["double-escaped"]),
        ("x=\\", ["dangling"]),
        ("x\n    " + r"\\frac{1}{2}", ["double-escaped"]),
        ("x\n    $", ["standalone"]),
        ("x=1\n$\n\n$\ny=2", ["standalone $"]),
        ("x=1\n  $ \t\ny=2", ["standalone $"]),
        ("x=1\n\\$\ny=2", []),
        (r"\text{fee: \$5}", []),
        (r"\text{with $x$}", []),
        ("\ufffd" + r"\\alpha" + "\\", ["replacement", "double-escaped", "dangling"]),
    ],
)
def test_math_row_escapes(formula, expected, tmp_path, monkeypatch, capsys):
    note = tmp_path / "note.md"
    note.write_text("$$" + formula + "\n$$", encoding="utf-8")
    monkeypatch.setattr(check_formulas, "markdown_files", lambda: [note])
    monkeypatch.setattr(check_formulas, "rel", lambda path: path.name)
    monkeypatch.setattr(sys, "argv", [check_formulas.__file__, "--json"])
    status = check_formulas.main()
    report = json.loads(capsys.readouterr().out)
    assert report["formula_blocks"] == 1
    assert report["formula_issues"] == len(expected)
    assert all(label in issue for label, issue in zip(expected, report["issues"]))
    assert status == int(bool(expected))


@pytest.mark.parametrize("checker", [check_all_notes, check_formulas])
@pytest.mark.parametrize(
    "body, unbalanced",
    [
        (STACK_TABLE, False),
        ("$$\nx\n    $$\n\n    $$\n", False),
        ("~~~latex\n$$\n$\n$$\n~~~\n", False),
        (STACK_TABLE + "\n$$x$$\n", False),
        (STACK_TABLE + "\n$$x\n", True),
        (STACK_TABLE + "\n$$x$$\n$$y\n", True),
        (r"\$$", False),
        (r"\\$$", True),
        (r"\\\$$", False),
        (r"\\\\$$", True),
    ],
)
def test_both_checkers_report_only_real_unbalanced_display_pairs(
    checker, body, unbalanced, tmp_path, monkeypatch, capsys
):
    note = tmp_path / "note.md"
    note.write_text(body, encoding="utf-8")
    monkeypatch.setattr(checker, "markdown_files", lambda: [note])
    monkeypatch.setattr(checker, "rel", lambda path: path.name)
    monkeypatch.setattr(sys, "argv", [checker.__file__, "--json"])
    if checker is check_all_notes:
        monkeypatch.setattr(checker, "build_note_index", lambda: {})
        monkeypatch.setattr(checker, "infer_note_type", lambda path: "template")
        monkeypatch.setattr(checker.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(returncode=0))
    status = checker.main()
    payload = json.loads(capsys.readouterr().out)
    delimiter_issues = [issue for issue in payload["issues"] if "unbalanced" in issue]
    assert len(delimiter_issues) == int(unbalanced)
    assert status == int(unbalanced)


def test_repeated_fragment_of_an_unmarked_equation_is_an_issue(tmp_path, monkeypatch, capsys):
    note = tmp_path / "lesson.md"
    note.write_text(
        "Before\n$$\nx=1\n$$\n\n" + r"u'_i=k_i u_i,\qquad v'_i=k_i v_i+\beta_i." + "\nu'_i=k_i u_i,\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(check_formulas, "markdown_files", lambda: [note])
    monkeypatch.setattr(check_formulas, "rel", lambda path: path.name)
    monkeypatch.setattr(sys, "argv", [check_formulas.__file__, "--json"])
    assert check_formulas.main() == 1
    result = json.loads(capsys.readouterr().out)
    assert result["formula_blocks"] == 1
    assert result["formula_issues"] == 1
    assert "lesson.md:6" in result["issues"][0]
    assert "repeated" in result["issues"][0]


def test_unmarked_equations_are_reviewed_in_context(tmp_path, monkeypatch, capsys):
    note = tmp_path / "example.md"
    # Keep line numbers even across metadata, code, inline math and displays.
    equation = r"a_j=\frac{x_j}{2}"
    body = [
        "---", "title: Example", "---", "$" + equation + "$",
        "$$", equation, "$$", "`" + equation + "`", "~~~tex", equation, "~~~",
        "    " + equation, "$$" + equation + "$$", equation, "b=4",
        r"c=\sqrt{7}", r"d=\text{a path}", r"e=C:\scripts\frac.py",
        "$$", "e=f", "$$", r"$S\$$", "<!--", equation, "-->",
        r"\[", equation, r"\]", "y=2", "`command` and text",
    ]
    note.write_text("\n".join(body), encoding="utf-8")
    monkeypatch.setattr(check_formulas, "markdown_files", lambda: [note])
    monkeypatch.setattr(check_formulas, "rel", lambda path: path.name)
    monkeypatch.setattr(sys, "argv", [check_formulas.__file__, "--json", "--review-math"])
    assert check_formulas.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["formula_blocks"] == 3
    assert result["formula_issues"] == 0
    assert result["math_review_count"] == 2
    assert [line.split(":")[1] for line in result["math_reviews"]] == ["14", "16"]


def test_currency_and_display_boundaries_preserve_unrelated_candidates():
    reviews = []
    parts = split_block_math("$5 per month\n\ny=\\frac{1}{2}\n$$u=v$$\nx=\\sqrt{2}")
    check_formulas.check_unmarked_math(parts, "lesson.md", [], reviews)
    assert [line.split(":")[1] for line in reviews] == ["3", "5"]


def test_display_continuations_keep_indentation_but_ignore_code():
    sample = (
        "    $$not a display$$\n"
        + "`$$`\n"
        + r"\$$" + "\n"
        + "$$\n" + r"\left(a+" + "\n    " + r"b\right)" + "\n\t$$\n"
        + "\n    $$code$$\n"
        + "~~~tex\n$$ignored$$\n~~~\n"
        + "$$x+y$$\n"
    )
    assert check_formulas.block_formulas(sample) == [
        "\n" + r"\left(a+" + "\n    " + r"b\right)" + "\n\t", "x+y"
    ]


def test_review_joined_math_commands_with_line_numbers(tmp_path, monkeypatch, capsys):
    note = tmp_path / "example.md"
    lines = [
        "---", r'title: "$\rvertN$"', "---", r"$\lvert A\rvertN_i$",
        r"$\lvert A\rvert\, N_i$ and $\lVert z\rVert x$",
        "$$", r"\sqrt{x+", r"    \lceilM\rceil}", "$$",
        r"`$\lvertY$`", "~~~tex", r"$\rvertN$", "~~~",
        r"    $\rvertN$", r"\\rvertN", r"$\\rvertN$",
        r"<!-- $\rvertN$ -->", r"%% $\rvertN$ %%", r"\$5 and \rvertN",
        r"$a$ plus $\rVertZ$ and $\rvert{N}$",
        r"$$\lvert m\rvertP$$ and $\lfloor t\rfloor$",
    ]
    note.write_text("\n".join(lines), encoding="utf-8")
    monkeypatch.setattr(check_formulas, "markdown_files", lambda: [note])
    monkeypatch.setattr(check_formulas, "rel", lambda path: path.name)
    monkeypatch.setattr(sys, "argv", [check_formulas.__file__, "--json"])
    assert check_formulas.main() == 0
    assert "math_reviews" not in json.loads(capsys.readouterr().out)
    monkeypatch.setattr(sys, "argv", [check_formulas.__file__, "--json", "--review-math"])
    assert check_formulas.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["formula_issues"] == 0
    assert result["math_review_count"] == 4
    assert [line.split(":")[1] for line in result["math_reviews"]] == ["4", "8", "20", "21"]
    assert all(token in line for token, line in zip(
        (r"\rvertN", r"\lceilM", r"\rVertZ", r"\rvertP"), result["math_reviews"]
    ))
