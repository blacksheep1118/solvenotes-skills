#!/usr/bin/env python3
"""Check Markdown table structure without altering note content."""

from __future__ import annotations

import argparse
import json
import re
import sys

from notes_utils import (
    is_table_separator,
    markdown_files,
    read_text,
    rel,
    remove_fenced_code,
    remove_inline_code,
    split_table_row,
    strip_frontmatter,
    table_split_unescaped,
)


def table_lines(text: str) -> list[str]:
    """Keep source positions. Only actual whitespace can separate two rows."""
    body = strip_frontmatter(text)
    lines = [""] * (text.count("\n") - body.count("\n"))
    visible = remove_fenced_code(body).split("\n")
    for raw, line in zip(body.splitlines(), visible):
        if not raw.strip():
            lines.append("")
        elif not line or line.startswith(("    ", "\t")):
            lines.append("<code>")
        else:
            lines.append(line.strip())
    return lines


def table_cells(line: str) -> list[str]:
    # The delimiter row may omit its outer pipes in an otherwise bordered table.
    if line.startswith("|") and line.endswith("|"):
        return table_split_unescaped(line)
    if "-" in line and "|" in line and is_table_separator(line):
        return split_table_row(line)
    return []


def separator(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-+:?", value) for value in cells)


def ambiguous_math_pipes(cell: str) -> bool:
    """Look for paired escaped pipes within a single inline math span."""
    if cell.count(r"\|") < 2 or "$" not in cell:
        return False
    prose = remove_inline_code(cell)
    spans = re.finditer(r"(?<![\\$])\$(?![\s$])((?:\\.|[^$\\])+?)\$(?!\$)", prose)
    return any(match[1].count(r"\|") >= 2 for match in spans)


def check_tables(
    text: str, name: str, *, math_reviews: list[str] | None = None
) -> tuple[int, list[str]]:
    lines = table_lines(text)
    rows = [table_cells(line) for line in lines]
    count = 0
    issues = []
    active_cols = None
    previous_row = False
    gap = False
    for i, cells in enumerate(rows):
        if not lines[i]:
            gap = True
            continue
        if not cells:
            active_cols = None
            previous_row = gap = False
            continue
        where = f"{name}:{i + 1}"
        if (gap or not active_cols) and i + 1 < len(rows) and separator(rows[i + 1]):
            # A fresh header after a gap starts an independent table.
            count += 1
            active_cols = len(cells)
        elif gap:
            if separator(cells) and previous_row:
                issues.append(f"{where}: blank line before table separator")
            elif active_cols and (len(cells) > 1 or active_cols == 1):
                issues.append(f"{where}: blank line detached a table row. Remove the gap or add a new header")
            active_cols = None
        elif active_cols and len(cells) != active_cols:
            if separator(cells):
                issues.append(f"{where}: separator column count mismatch")
            else:
                issues.append(f"{where}: table row has {len(cells)} columns, expected {active_cols}")
        if math_reviews is not None and active_cols and any(ambiguous_math_pipes(cell) for cell in cells):
            math_reviews.append(
                rf"{where}: check escaped pipes in table math. For a norm, use \lVert and \rVert."
            )
        previous_row = True
        gap = False
    return count, issues


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument(
        "--review-math", action="store_true", help="list possible norm rendering issues without failing the check"
    )
    args = parser.parse_args()
    reviews = [] if args.review_math else None

    issues: list[str] = []
    table_count = 0
    for path in markdown_files():
        count, problems = check_tables(read_text(path), rel(path), math_reviews=reviews)
        table_count += count
        issues.extend(problems)

    payload = {"tables_checked": table_count, "table_issues": len(issues), "issues": issues[:100]}
    if reviews is not None:
        payload.update(math_review_count=len(reviews), math_reviews=reviews[:100])
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"tables_checked {table_count}")
        print(f"table_issues {len(issues)}")
        for issue in issues[:100]:
            print(f"ISSUE {issue}")
        if reviews is not None:
            print(f"math_review_count {len(reviews)}")
            for review in reviews[:100]:
                print(f"REVIEW {review}")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
