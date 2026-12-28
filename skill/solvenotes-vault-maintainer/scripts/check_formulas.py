#!/usr/bin/env python3
"""Check formula blocks for structural and extraction-quality problems."""

from __future__ import annotations

import argparse
import json
import re
import sys

from check_naturalness import mask_frontmatter
from check_obsidian_links import _mask_comment_spans
from notes_utils import markdown_files, read_text, rel, split_block_math, text_without_code

# Read the entire run so the last two slashes of a row break followed by
# a command cannot be mistaken for a doubled escape.
MATH_TOKEN = re.compile(
    r"(?<!\\)(?P<slashes>\\+)"
    r"(?:(?P<boundary>begin|end)\s*\{(?P<env>[pbBvV]?matrix|smallmatrix|array|cases|"
    r"aligned|alignedat|gathered|split|(?:align|alignat|gather|multline)\*?)\}"
    r"|(?P<command>theta|frac|top|rightarrow|nabla|sum|prod|alpha|beta|lambda))"
)


def has_double_escape(formula: str) -> bool:
    """Allow exactly a row break plus one command in a paired row environment."""
    rows: list[str] = []
    compact_row = False
    mismatched = False
    for token in MATH_TOKEN.finditer(formula):
        count = len(token["slashes"])
        if token["boundary"]:
            if count % 2 == 0:
                continue
            if token["boundary"] == "begin":
                rows.append(token["env"])
            elif not rows or rows.pop() != token["env"]:
                mismatched = True
        elif count > 1:
            if count != 3 or not rows:
                return True
            compact_row = True
    return compact_row and (mismatched or bool(rows))


def block_formulas(text: str) -> list[str]:
    parts = split_block_math(text_without_code(text, preserve_display_math=True))
    return parts[1::2] if len(parts) > 1 else []


# Restrict review to simple assignments with a recognisable TeX command.
# A plain expression such as x=3 can be intentional Markdown.
ASSIGNMENT = re.compile(r"^[A-Za-z][A-Za-z0-9_{}^'()*+-]*\s*=(?!=)")
TEX_MATH = re.compile(
    r"(?<!\\)\\(?:(?:[dt]?frac|sqrt|binom)\s*\{|(?:sum|prod|int|q?quad)(?![a-zA-Z]))"
)


# TeX consumes all consecutive ASCII letters after a command. A custom
# macro can share this prefix, so this is an opt-in review, not a hard error.
JOINED_DELIMITER = re.compile(r"\\[lr](?:[vV]ert|floor|ceil|angle|brace|brack)[A-Za-z]+")
INLINE_MATH = re.compile(r"\\.|\$((?:\\.|[^\\$])*)\$")


def review_joined_delimiters(text: str, name: str, reviews: list[str]) -> None:
    r"""Find commands like \rvertN in visible, dollar-delimited math only."""
    if not JOINED_DELIMITER.search(text):
        return
    first_line = 1
    for index, part in enumerate(split_block_math(_mask_comment_spans(mask_frontmatter(text)))):
        for number, line in enumerate(part.split("\n"), first_line):
            if not JOINED_DELIMITER.search(line):
                continue
            if index % 2:
                expressions = [line]
            else:
                expressions = [m[1] for m in INLINE_MATH.finditer(line) if m[1] is not None]
            for expression in expressions:
                for token in re.finditer(r"\\[A-Za-z]+|\\.", expression):
                    if JOINED_DELIMITER.fullmatch(token[0]):
                        reviews.append(f"{name}:{number}: check for a missing space in {token[0]}")
        first_line += part.count("\n")


def check_unmarked_math(
    parts: list[str], name: str, issues: list[str], reviews: list[str] | None
) -> None:
    """Inspect prose between displays while retaining physical line numbers."""
    if not any(TEX_MATH.search(part) for part in parts[::2]):
        return
    prose = "".join(part if i % 2 == 0 else "\n" * part.count("\n") for i, part in enumerate(parts))
    lines = mask_frontmatter(prose).splitlines()
    closing = ""
    for number, line in enumerate(lines, 1):
        value = line.strip()
        if closing == "$" and not value:
            closing = ""
        if closing:
            if closing in value:
                closing = ""
            continue
        # Also leave examples in alternative math delimiters and HTML comments alone.
        if value == "$":
            closing = "$"
            continue
        for opening, end in (("<!--", "-->"), (r"\[", r"\]"), (r"\(", r"\)")):
            if value.startswith(opening) and end not in value[len(opening):]:
                closing = end
                break
        if "$" in value or not ASSIGNMENT.match(value) or not TEX_MATH.search(value):
            continue
        following = lines[number].strip() if number < len(lines) else ""
        if following.endswith(",") and "=" in following and value.startswith(following) and value != following:
            issues.append(f"{name}:{number}: unmarked TeX equation with repeated prefix on line {number + 1}")
        elif reviews is not None:
            reviews.append(f"{name}:{number}: check delimiters around possible TeX equation")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument(
        "--review-math", action="store_true", help="review possible unmarked equations and joined delimiter commands"
    )
    args = parser.parse_args()
    reviews = [] if args.review_math else None

    issues: list[str] = []
    formula_blocks = 0
    files_with_formulas = 0
    for path in markdown_files():
        text = read_text(path)
        visible = text_without_code(text, preserve_display_math=True)
        parts = split_block_math(visible)
        if reviews is not None:
            review_joined_delimiters(visible, rel(path), reviews)
        formulas = parts[1::2]
        check_unmarked_math(parts, rel(path), issues, reviews)
        if formulas:
            files_with_formulas += 1
        formula_blocks += len(formulas)
        if (len(parts) - 1) % 2:
            issues.append(f"{rel(path)}: unbalanced $$ delimiters")
        for idx, formula in enumerate(formulas, 1):
            if "�" in formula:
                issues.append(f"{rel(path)}: formula block {idx} contains replacement character")
            # A single dollar on its own line can join neighboring displays
            # even when the outer delimiter count is balanced.
            if any(line.strip() == "$" for line in formula.splitlines()):
                issues.append(f"{rel(path)}: formula block {idx} contains a standalone $ line")
            if has_double_escape(formula):
                issues.append(f"{rel(path)}: formula block {idx} has double-escaped LaTeX command")
            if re.search(r"\\$", formula):
                issues.append(f"{rel(path)}: formula block {idx} has dangling backslash")

    payload = {
        "formula_files": files_with_formulas,
        "formula_blocks": formula_blocks,
        "formula_issues": len(issues),
        "issues": issues[:100],
    }
    if reviews is not None:
        payload.update(math_review_count=len(reviews), math_reviews=reviews[:100])
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"formula_files {files_with_formulas}")
        print(f"formula_blocks {formula_blocks}")
        print(f"formula_issues {len(issues)}")
        for issue in issues[:100]:
            print(f"ISSUE {issue}")
        if reviews is not None:
            print(f"math_review_count {len(reviews)}")
            for review in reviews[:100]:
                print(f"REVIEW {review}")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
