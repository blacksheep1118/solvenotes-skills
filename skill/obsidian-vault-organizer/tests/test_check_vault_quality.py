from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
from typing import Optional

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import scripts.check_vault_quality as quality_scanner  # noqa: E402
from scripts.check_vault_quality import find_vault_issues, markdown_files  # noqa: E402
from scripts.safe_io import InputRootError  # noqa: E402


SCRIPT = ROOT / "scripts" / "check_vault_quality.py"
SUBPROCESS_TIMEOUT_SECONDS = 60


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def issue_kinds(issues) -> set[str]:
    return {issue.kind for issue in issues}


@pytest.mark.parametrize("kind", ("missing", "file", "symlink-dir"))
def test_find_vault_issues_api_rejects_invalid_root_shape(
    tmp_path: Path,
    kind: str,
) -> None:
    regular = tmp_path / "regular"
    write(regular / "note.md", "# Note\n")
    if kind == "missing":
        root = tmp_path / "missing"
    elif kind == "file":
        root = tmp_path / "root.md"
        write(root, "# File\n")
    else:
        root = tmp_path / "alias"
        root.symlink_to(regular, target_is_directory=True)

    with pytest.raises(InputRootError) as caught:
        find_vault_issues(root)

    assert str(caught.value) == (
        f"{root}: root must be an existing directory without symlink components"
    )


def test_vault_quality_reports_generic_issues_and_duplicate_stems(tmp_path: Path):
    vault = tmp_path / "vault"
    write(vault / "a" / "topic.md", "# Topic A\n")
    write(vault / "b" / "topic.md", "# Topic B\n")
    write(vault / "empty.md", "")
    write(vault / "conflict.md", "# Conflict\n\n<<<<<<< HEAD\nold\n=======\nnew\n>>>>>>> branch\n")
    write(vault / "template.md", "# Template\n\n相关知识链接：TODO\n")

    issues = find_vault_issues(vault)

    assert {"duplicate_stem", "empty_file", "conflict_marker", "template_residue"}.issubset(issue_kinds(issues))


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("Topic.md", "topic.md"),
        ("é.md", "e\N{COMBINING ACUTE ACCENT}.md"),
    ],
    ids=("case", "canonical-unicode"),
)
def test_vault_quality_reports_cross_platform_stem_collisions(
    tmp_path: Path,
    first: str,
    second: str,
) -> None:
    vault = tmp_path / "vault"
    write(vault / "a" / first, "# First\n")
    write(vault / "b" / second, "# Second\n")

    issues = find_vault_issues(vault)

    duplicates = [issue for issue in issues if issue.kind == "duplicate_stem"]
    assert len(duplicates) == 1
    assert "a/" in duplicates[0].message
    assert "b/" in duplicates[0].message


def test_vault_quality_does_not_double_report_one_hardlinked_note(
    tmp_path: Path,
) -> None:
    vault = tmp_path / "vault"
    original = vault / "a" / "Topic.md"
    alias = vault / "b" / "topic.md"
    write(original, "# Shared\n")
    alias.parent.mkdir(parents=True)
    try:
        os.link(original, alias)
    except OSError as exc:
        pytest.skip(f"hard links unavailable: {exc}")

    issues = find_vault_issues(vault)

    assert "duplicate_stem" not in issue_kinds(issues)


def test_vault_quality_ignores_todo_inside_balanced_fenced_code(tmp_path: Path):
    vault = tmp_path / "vault"
    write(vault / "example.md", "# Example\n\n```python\n# TODO: demonstrate placeholder syntax\n```\n")

    issues = find_vault_issues(vault)

    assert "template_residue" not in issue_kinds(issues)
    assert "unbalanced_fence" not in issue_kinds(issues)


@pytest.mark.parametrize(
    "body",
    [
        "Use `TODO = False` in this code example.",
        "    TODO = False",
        "> ```python\n> TODO = False\n> ```",
        "- example\n  ```python\n  TODO = False\n  ```",
    ],
    ids=("inline", "indented", "blockquote-fence", "list-fence"),
)
def test_vault_quality_ignores_template_markers_in_commonmark_code(
    tmp_path: Path,
    body: str,
) -> None:
    vault = tmp_path / "vault"
    write(vault / "example.md", f"# Example\n\n{body}\n")

    issues = find_vault_issues(vault)

    assert "template_residue" not in issue_kinds(issues)


@pytest.mark.parametrize(
    "body, expected_residue",
    (
        ("`code\nTODO mechanism\n`", False),
        ("``code `\nTODO mechanism\n``", False),
        ("`unclosed\n\nTODO mechanism\n`", True),
    ),
)
def test_vault_quality_multiline_code_span_residue_boundaries(
    tmp_path: Path,
    body: str,
    expected_residue: bool,
) -> None:
    vault = tmp_path / "vault"
    write(vault / "example.md", f"# Example\n\n{body}\n")

    issues = find_vault_issues(vault)

    assert ("template_residue" in issue_kinds(issues)) is expected_residue


@pytest.mark.parametrize(
    "body",
    [
        "```text\n$$\n```",
        "Inline code: `$$`.",
        "    $$",
        "~~~text\n$$\n~~~",
        "> ~~~text\n> $$\n> ~~~",
        "- item\n  ~~~text\n  $$\n  ~~~",
    ],
    ids=("backtick-fence", "inline", "indented", "tilde-fence", "blockquote-fence", "list-fence"),
)
def test_vault_quality_ignores_math_markers_in_commonmark_code(
    tmp_path: Path,
    body: str,
) -> None:
    vault = tmp_path / "vault"
    write(vault / "example.md", f"# Example\n\n{body}\n")

    issues = find_vault_issues(vault)

    assert "unbalanced_math" not in issue_kinds(issues)


def test_vault_quality_still_reports_unbalanced_math_outside_code(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    write(vault / "example.md", "# Example\n\n$$\nx + y\n")

    issues = find_vault_issues(vault)

    assert "unbalanced_math" in issue_kinds(issues)


@pytest.mark.parametrize(
    "body",
    [
        "<!--\n$$\n-->",
        "%%\n$$\n%%",
        r"\$\$",
        "The literal token $$ appears in this prose sentence.",
    ],
    ids=("html-comment", "obsidian-comment", "escaped-literal", "prose"),
)
def test_vault_quality_ignores_non_delimiter_math_text(tmp_path: Path, body: str) -> None:
    vault = tmp_path / "vault"
    write(vault / "example.md", f"# Example\n\n{body}\n")

    issues = find_vault_issues(vault)

    assert "unbalanced_math" not in issue_kinds(issues)


@pytest.mark.parametrize("body", ["> $$\n> x + y", "- item\n  $$\n  x + y"], ids=("blockquote", "list"))
def test_vault_quality_counts_unbalanced_math_in_containers(tmp_path: Path, body: str) -> None:
    vault = tmp_path / "vault"
    write(vault / "example.md", f"# Example\n\n{body}\n")

    issues = find_vault_issues(vault)

    assert "unbalanced_math" in issue_kinds(issues)


def test_vault_quality_keeps_conflict_and_unbalanced_fence_checks_inside_code(tmp_path: Path):
    vault = tmp_path / "vault"
    write(
        vault / "broken.md",
        "# Broken\n\n```text\n<<<<<<< HEAD\nold\n=======\nnew\n>>>>>>> branch\n",
    )

    issues = find_vault_issues(vault)

    assert "conflict_marker" in issue_kinds(issues)
    assert "unbalanced_fence" in issue_kinds(issues)
    assert "template_residue" not in issue_kinds(issues)


def test_bridge_notes_do_not_create_duplicate_stem_issues(tmp_path: Path):
    vault = tmp_path / "vault"
    write(vault / "current" / "legacy.md", "# Legacy\n\nCurrent content.\n")
    write(vault / "old" / "legacy.md", "# 旧入口\n\n本页保留旧路径，正文请读 [[current/legacy]]。\n")

    issues = find_vault_issues(vault)

    assert "duplicate_stem" not in issue_kinds(issues)


def test_solvenotes_profile_controls_project_specific_strict_residue(tmp_path: Path):
    vault = tmp_path / "vault"
    write(vault / "note.md", "# Note\n\n这句话包含神谕式残留。\n\n## 知识链接\n")

    generic_issues = find_vault_issues(vault, strict_study=True)
    solvenotes_issues = find_vault_issues(vault, strict_study=True, profile="solvenotes")

    assert "link_dump_section" in issue_kinds(generic_issues)
    assert "strict_study_residue" not in issue_kinds(generic_issues)
    assert "strict_study_residue" in issue_kinds(solvenotes_issues)


@pytest.mark.parametrize(
    ("sentence", "flagged"),
    [
        ("没有 `.format` 占位符时，给 `template.format(name=x)` 传参也不会插入姓名。", False),
        ("格式字符串中的占位符决定输出顺序。", False),
        ("例子 `draw(data, option)`，其中选项是占位符，要换成具体值。", False),
        ("`open_file(path)` 中的参数占位符对应文件路径。", False),
        ("用 `?` 作为 SQL 参数的占位符。", False),
        ("查询使用 `:city` 这样的参数占位符。", False),
        ("`$1` 是参数占位符，绑定的值另传。", False),
        ("`read(x)` 的参数占位符对应输入。结论段还留着占位符。", True),
        ("`read(x)` 的参数占位符对应输入，图先占位。", True),
        ("写好 `read(x)` 这段，结论是占位符。", True),
        ("`read(x)` 说明已写。这里仍是占位符，要换成正文。", True),
        ("`str.format` 使用占位符。结论仍是占位符。", True),
        ("`str.format` 使用占位符，结论仍是占位符。", True),
        ("| `str.format` 使用占位符 | 附录仍是占位符 |", True),
        ("`str.format` 使用占位符；另一段只有占位符。", True),
        ("`draw(x)` 的参数占位符对应输入，结论是占位符。", True),
        ("`read(x)` 已说明，结论是占位符，要换成正式结论。", True),
        ("`buffer.format(n)` 使用命名占位符。源码注释描述占位符的格式。", False),
        ("函数注释中提到了占位符。", False),
        ("注释说明占位符的含义，但文末还有占位符。", True),
        ("注释中只写了占位符。", True),
        ("把姓名替换成一个脱敏占位符，再比对原文。", False),
        ("将敏感字段替换为占位符，检查脱敏占位符的长度。", False),
        ("手机号换成单个占位符后，复核脱敏占位符偏移。", False),
        ("把人名换成占位符，`read(x)` 的参数占位符对应输入。", False),
        ("将敏感片段替换为占位符，结论仍是占位符。", True),
        ("先占位，把姓名换成一个脱敏占位符。", True),
        ("| 说明脱敏占位符的映射 | 图先占位 |", True),
        ("说明脱敏占位符边界，后面还有套话。", True),
        ("脱敏流程还留着占位符。", True),
        ("图注替换成一个占位符。", True),
        ("`手机号换成`占位符。", True),
        ("脱敏占位符", True),
        ("参数占位符", True),
        ("这是占位符，需换成正式结论。", True),
        ("`read(x)` 的参数占位符对应输入，后面是套话。", True),
        ("`lookup('？')` 的参数占位符对应输入。", False),
        ("`lookup(x)` 的参数占位符对应输入！此处还有占位符。", True),
        ("运行 `scene load --profile <id> <zone>` 试播。把两个占位符分别换成 profile 名和场景名。", False),
        ("`map --src=<file> <zone>` 中，将两处占位符依次替换为文件名与关卡编号。", False),
        ("`scene load <id> <zone>`，把两个占位符分别换成用户名和场景名，插图先占位。", True),
        ("图先占位。`scene load <id> <zone>`。把两个占位符分别换成用户名和场景名。", True),
        ("把两个占位符分别换成用户名和场景名。", True),
        ("`scene load <zone>`。把两个占位符分别换成用户名和场景名。", True),
        ("`scene load <a> <b> <c>`。把两个占位符分别换成用户名和场景名。", True),
        ("| `scene load <id> <zone>` | 把两个占位符分别换成用户名和场景名。 |", True),
        ("`scene load <id> <zone>`。说明结束。把两个占位符分别换成用户名和场景名。", True),
        ("`scene load <id> <zone>`。把两个占位符分别换成标题和正文。", True),
        ("剔除占位值后还剩 2,345 个不同的玩家编号。", False),
        ("排除占位值后有 7 条记录。", False),
        ("过滤掉占位值后，共有 0 个标签。", False),
        ("排除占位值后有 7 条记录，插图先占位。", True),
        ("| 排除占位值后有 7 条记录 | 结论是占位符 |", True),
        ("排除占位值后有 1,2 条记录。", True),
        ("排除占位值后有若干条记录。", True),
        ("排除占位值后有 7 条。", True),
        ("占位值后有 7 条记录。", True),
        ("排除占位值后有 `7` 条记录。", True),
        ("排除占位值后有 7 条记录。`load <a> <b>`。把两个占位符分别换成用户名和场景名。", False),
        ("此处占位", True),
        ("占位符", True),
        ("`str.format` 使用占位符。另一道题先占位。", True),
        ("`str.format` 使用占位符。后面还有套话。", True),
    ],
)
def test_format_fields_are_distinct_from_unfinished_notes(tmp_path: Path, sentence: str, flagged: bool):
    vault = tmp_path / "vault"
    write(vault / "note.md", f"# Note\n\n{sentence}\n")
    issues = find_vault_issues(vault, strict_study=True, profile="solvenotes")
    assert ("strict_study_residue" in issue_kinds(issues)) is flagged


@pytest.mark.parametrize(
    "sentence",
    [
        "`str.format` 中的占位符对应哪些参数？",
        "`f(arg)` 使用参数占位符。",
        "将姓名替换为一个脱敏占位符。",
        "核对脱敏占位符的边界。",
        "`scene load <id> <zone>`。把两个占位符分别换成用户名和场景名。",
    ],
)
def test_custom_pattern_can_still_flag_format_fields(tmp_path: Path, sentence: str):
    vault = tmp_path / "vault"
    write(vault / "note.md", f"# Note\n\n{sentence}\n")
    patterns = tmp_path / "patterns.txt"
    write(patterns, "text:占位符\n")
    issues = find_vault_issues(vault, profile="solvenotes", pattern_files=[patterns])
    assert "strict_study_residue" in issue_kinds(issues)


@pytest.mark.parametrize(
    ("sentence", "flagged"),
    [
        ("计算均值前剔除占位样本（sentinel）。", False),
        ("验证占位样本对真实预测的影响。", False),
        ("排除占位样本，再按有效计数求均值。", False),
        ("屏蔽占位样本后，用 `read(x)` 的参数占位符表示输入。", False),
        ("占位样本的有效掩码为零。", False),
        ("屏蔽占位样本，图先占位。", True),
        ("| 图先占位 | 用掩码过滤占位样本 |", True),
        ("占位样本(SENTINEL) 不能计入分母。下一节占位。", True),
        ("排除占位样本。应比较有无占位样本时真实行的输出。", False),
        ("比较有无占位样本时的输出。总结先占位。", True),
        ("先留占位样本供排版。", True),
        ("占位样本", True),
        ("排除占位错误。", True),
        ("`屏蔽`占位样本", True),
        ("屏蔽占位样本，正文还有套话。", True),
    ],
)
def test_padding_samples_preserve_other_warnings(tmp_path: Path, sentence: str, flagged: bool):
    vault = tmp_path / "vault"
    write(vault / "note.md", f"# Note\n\n{sentence}\n")
    issues = find_vault_issues(vault, strict_study=True, profile="solvenotes")
    assert ("strict_study_residue" in issue_kinds(issues)) is flagged


@pytest.mark.parametrize(
    ("sentence", "flagged"),
    [
        ("视频占位词元对应不同的帧序列。", False),
        ("图片占位词元编号相等，仍要核对视觉特征。", False),
        ("核对图像占位符的词元编号。", False),
        ("比较音频占位 token 与转写文本。", False),
        ("图像占位Token 与图片占位词元能否对齐？", False),
        ("图像占位词元，屏蔽占位样本后核对 `f(x)` 的参数占位符。", False),
        ("图像占位词元已说明，结尾还在占位。", True),
        ("| 图先占位 | 视频占位词元的数量 |", True),
        ("图像占位词元不能替代特征。图注只是占位符。", True),
        ("图片占位词元，正文还有套话。", True),
        ("图像占位，等排版。", True),
        ("图片占位符", True),
        ("先占位词元", True),
        ("视频占位 tokenization", True),
        ("`图像`占位词元", True),
        ("音频占位`注`token", True),
    ],
)
def test_media_tokens_preserve_other_warnings(tmp_path: Path, sentence: str, flagged: bool):
    vault = tmp_path / "vault"
    write(vault / "note.md", f"# Note\n\n{sentence}\n")
    issues = find_vault_issues(vault, strict_study=True, profile="solvenotes")
    assert ("strict_study_residue" in issue_kinds(issues)) is flagged


@pytest.mark.parametrize(
    ("sentence", "flagged"),
    [
        ("传入占位输入并屏蔽贡献。", False),
        ("增加占位输入后屏蔽其损失。", False),
        ("用掩码过滤占位输入，再统计有效行。", False),
        ("记录占位输入的有效掩码。", False),
        ("排除占位输入后，核对 `f(x)` 的参数占位符。", False),
        ("屏蔽占位输入并排除占位样本。", False),
        ("增加占位样本，再屏蔽梯度。", False),
        ("占位输入并屏蔽贡献，结尾先占位。", True),
        ("屏蔽占位输入，表中有套话。", True),
        ("| 图先占位 | 占位输入的有效掩码 |", True),
        ("屏蔽占位输入。占位输入", True),
        ("占位输入", True),
        ("先占位输入输出部分。", True),
        ("占位输入并屏蔽图。", True),
        ("占位输入|并屏蔽贡献", True),
        ("占位输入`示例`并屏蔽贡献。", True),
        ("`屏蔽`占位输入", True),
    ],
)
def test_masked_inputs_preserve_other_warnings(tmp_path: Path, sentence: str, flagged: bool):
    vault = tmp_path / "vault"
    write(vault / "note.md", f"# Note\n\n{sentence}\n")
    issues = find_vault_issues(vault, strict_study=True, profile="solvenotes")
    assert ("strict_study_residue" in issue_kinds(issues)) is flagged


@pytest.mark.parametrize(
    ("sentence", "flagged"),
    [
        ("分隔符也占位置，所以有效载荷在第二格。", False),
        ("换行记号也占位置。", False),
        ("栈项占位置，但没有语义值。", False),
        ("词元各占位置，括号同样占位置。", False),
        ("运算符仍占位置，`next(x)` 的参数占位符另计。", False),
        ("| 空格都占位置 | 图像占位词元 |", False),
        ("分隔符也占位置，图先占位。", True),
        ("图注先占位置，空格占位置。", True),
        ("| 词元占位置 | 此处占位 |", True),
        ("运算符占位置，例子是套话。", True),
        ("图先占位置。", True),
        ("记号占位符。", True),
        ("记号也占位。", True),
        ("词元先占位置。", True),
        ("`词元`也占位置。", True),
        ("分隔符|占位置。", True),
        ("栈项占位`解释`置。", True),
    ],
)
def test_token_slots_preserve_other_warnings(tmp_path: Path, sentence: str, flagged: bool):
    vault = tmp_path / "vault"
    write(vault / "note.md", f"# Note\n\n{sentence}\n")
    issues = find_vault_issues(vault, strict_study=True, profile="solvenotes")
    assert ("strict_study_residue" in issue_kinds(issues)) is flagged


@pytest.mark.parametrize(
    ("sentence", "flagged"),
    [
        ("前景占位置 2、4。", False),
        ("甲占位置 1、3，乙占位置 2、4。", False),
        ("A占位置10、12、15", False),
        ("| 掩膜占位置 1、3 | 词元也占位置 |", False),
        ("元素占位置 0、2，检查 `f(x)` 的参数占位符。", False),
        ("甲占位置 2、4，图先占位。", True),
        ("前景占位置 2、4，图先占位置 5、6。", True),
        ("| 元素占位置 1、2 | 此处占位 |", True),
        ("元素占位置 1、2，说明是套话。", True),
        ("先占位置 2、4。", True),
        ("插图占位置 2、4。", True),
        ("此处占位置 1、2。", True),
        ("占位置 1、2。", True),
        ("甲占位置。", True),
        ("甲占位置 2。", True),
        ("甲占位置 2、4、。", True),
        ("甲占位置 2、4a。", True),
        ("甲占位置 2、|4。", True),
        ("甲占位置 `2、4`。", True),
        ("甲占位`附注`置 1、2。", True),
    ],
)
def test_numbered_positions_preserve_other_warnings(tmp_path: Path, sentence: str, flagged: bool):
    vault = tmp_path / "vault"
    write(vault / "note.md", f"# Note\n\n{sentence}\n")
    issues = find_vault_issues(vault, strict_study=True, profile="solvenotes")
    assert ("strict_study_residue" in issue_kinds(issues)) is flagged


@pytest.mark.parametrize("term", ["占位样本", "图像占位词元", "占位输入", "占位置", "占位置 2、4", "占位值"])
def test_custom_pattern_can_still_flag_technical_terms(tmp_path: Path, term: str):
    vault = tmp_path / "vault"
    sentence = {
        "占位值": "排除占位值后有 7 条记录。",
        "占位置": "分隔符也占位置。",
        "占位置 2、4": "前景占位置 2、4。",
        "占位输入": "屏蔽占位输入。",
        "占位样本": "屏蔽占位样本。",
        "图像占位词元": "检查图像占位词元的数量。",
    }[term]
    write(vault / "note.md", f"# Note\n\n{sentence}\n")
    patterns = tmp_path / "patterns.txt"
    assert "strict_study_residue" not in issue_kinds(find_vault_issues(vault, profile="solvenotes"))
    write(patterns, f"text:{term}\n")
    issues = find_vault_issues(vault, profile="solvenotes", pattern_files=[patterns])
    assert "strict_study_residue" in issue_kinds(issues)


def test_pattern_file_adds_custom_residue_patterns(tmp_path: Path):
    vault = tmp_path / "vault"
    patterns = tmp_path / "patterns.txt"
    patterns.write_text("text:custom placeholder\nregex:自定义\\d+\n", encoding="utf-8")
    write(vault / "note.md", "# Note\n\nThis has custom placeholder.\n\n这里有自定义42。\n")

    issues = find_vault_issues(vault, pattern_files=[patterns])

    strict_hits = [issue for issue in issues if issue.kind == "strict_study_residue"]
    assert len(strict_hits) == 2


def test_forbid_report_notes_flags_audit_notes(tmp_path: Path):
    vault = tmp_path / "vault"
    write(vault / "质量审查报告.md", "# Report\n\nGenerated audit.\n")

    issues = find_vault_issues(vault, forbid_report_notes=True)

    assert "report_note" in issue_kinds(issues)


@pytest.mark.parametrize(
    "name",
    ("实验报告写作.md", "审计学导论.md", "质量报告解读.md", "审查起诉制度.md"),
)
def test_report_gate_api_keeps_legitimate_study_topics(
    tmp_path: Path,
    name: str,
) -> None:
    vault = tmp_path / "vault"
    write(
        vault / name,
        "---\nnote_type: chapter\n---\n\n# 课程主题\n\n这是课程正文，不是审计产物。\n",
    )

    issues = find_vault_issues(
        vault,
        profile="solvenotes",
        forbid_report_notes=True,
    )

    assert "report_note" not in issue_kinds(issues)


def test_report_gate_cli_distinguishes_course_report_topic_from_audit_artifact(
    tmp_path: Path,
) -> None:
    vault = tmp_path / "vault"
    write(vault / "实验报告写作.md", "# 实验报告写作\n\n课程正文。\n")

    legitimate = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--profile",
            "solvenotes",
            "--forbid-report-notes",
            str(vault),
        ],
        text=True,
        capture_output=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )
    assert legitimate.returncode == 0, legitimate.stdout + legitimate.stderr

    write(vault / "质量审查报告.md", "# 质量审查报告\n\nGenerated audit.\n")
    audit = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--profile",
            "solvenotes",
            "--forbid-report-notes",
            str(vault),
        ],
        text=True,
        capture_output=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )
    assert audit.returncode == 1
    assert "REPORT_NOTE: 质量审查报告.md" in audit.stdout
    assert "REPORT_NOTE: 实验报告写作.md" not in audit.stdout


def test_generic_profile_without_report_gate_keeps_default_behavior(tmp_path: Path):
    vault = tmp_path / "vault"
    write(vault / "99_内容覆盖审查.md", "# Legacy Audit\n")

    issues = find_vault_issues(vault, profile="generic")

    assert "report_note" not in issue_kinds(issues)


def test_generic_profile_can_allow_formal_coverage_audit_while_forbidding_other_reports(tmp_path: Path):
    vault = tmp_path / "vault"
    write(
        vault / "course" / "source_manifest.md",
        '---\nnote_type: "source_manifest"\n---\n\n# Source Manifest\n',
    )
    write(
        vault / "course" / "99_内容覆盖审查.md",
        '---\ncourse: "course"\nnote_type: "coverage_audit"\n---\n\n# Formal Coverage Audit\n',
    )
    write(vault / "course" / "质量审查报告.md", "# Report\n\nGenerated audit.\n")

    issues = find_vault_issues(
        vault,
        forbid_report_notes=True,
        allow_formal_coverage_audits=True,
        profile="generic",
    )

    report_paths = {issue.path.as_posix() for issue in issues if issue.kind == "report_note"}
    assert report_paths == {"course/质量审查报告.md"}


def test_solvenotes_profile_rejects_formal_coverage_audit_even_with_typed_manifest(tmp_path: Path):
    vault = tmp_path / "vault"
    write(
        vault / "source_manifest.md",
        '---\nnote_type: "source_manifest"\n---\n\n# Source Manifest\n',
    )
    write(
        vault / "99_内容覆盖审查.md",
        '---\nnote_type: "coverage_audit"\n---\n\n# Formal Coverage Audit\n',
    )

    issues = find_vault_issues(
        vault,
        allow_formal_coverage_audits=True,
        profile="solvenotes",
    )

    assert "report_note" in issue_kinds(issues)


def test_solvenotes_profile_alone_rejects_formal_coverage_audit_in_cli(tmp_path: Path):
    vault = tmp_path / "vault"
    write(
        vault / "source_manifest.md",
        '---\nnote_type: "source_manifest"\n---\n\n# Source Manifest\n',
    )
    write(
        vault / "99_内容覆盖审查.md",
        '---\nnote_type: "coverage_audit"\n---\n\n# Formal Coverage Audit\n',
    )

    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--profile", "solvenotes", str(vault)],
        text=True,
        capture_output=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )

    assert result.returncode == 1
    assert "REPORT_NOTE: 99_内容覆盖审查.md" in result.stdout


@pytest.mark.parametrize(
    "note_type",
    [
        "coverage_audit",
        "global_coverage_audit",
        "vault_audit",
        "audit_record",
        "source_manifest_history",
    ],
)
def test_solvenotes_profile_rejects_report_note_type_with_innocuous_filename(
    tmp_path: Path,
    note_type: str,
):
    vault = tmp_path / "vault"
    write(
        vault / "ordinary-name.md",
        f'---\nnote_type: "{note_type}"\n---\n\n# Ordinary Name\n',
    )

    issues = find_vault_issues(vault, profile="solvenotes")

    report_paths = {issue.path.as_posix() for issue in issues if issue.kind == "report_note"}
    assert report_paths == {"ordinary-name.md"}


def test_formal_coverage_exception_requires_exact_filename_and_note_type(tmp_path: Path):
    vault = tmp_path / "vault"
    write(
        vault / "wrong-type" / "source_manifest.md",
        '---\nnote_type: "source_manifest"\n---\n\n# Source Manifest\n',
    )
    write(
        vault / "wrong-type" / "99_内容覆盖审查.md",
        '---\nnote_type: "audit_report"\n---\n\n# Wrong Type\n',
    )
    write(
        vault / "wrong-name" / "source_manifest.md",
        '---\nnote_type: "source_manifest"\n---\n\n# Source Manifest\n',
    )
    write(
        vault / "wrong-name" / "98_内容覆盖审查.md",
        '---\nnote_type: "coverage_audit"\n---\n\n# Wrong Name\n',
    )

    issues = find_vault_issues(
        vault,
        forbid_report_notes=True,
        allow_formal_coverage_audits=True,
        profile="generic",
    )

    report_paths = {issue.path.as_posix() for issue in issues if issue.kind == "report_note"}
    assert report_paths == {
        "wrong-name/98_内容覆盖审查.md",
        "wrong-type/99_内容覆盖审查.md",
    }


@pytest.mark.parametrize(
    "manifest_text",
    [
        None,
        '---\nnote_type: "course_manifest"\n---\n\n# Wrong Manifest Type\n',
    ],
    ids=["missing-manifest", "wrong-manifest-type"],
)
def test_formal_coverage_exception_requires_valid_sibling_manifest(
    tmp_path: Path,
    manifest_text: Optional[str],
):
    vault = tmp_path / "vault"
    course = vault / "course"
    if manifest_text is not None:
        write(course / "source_manifest.md", manifest_text)
    write(
        course / "99_内容覆盖审查.md",
        '---\nnote_type: "coverage_audit"\n---\n\n# Formal Coverage Audit\n',
    )

    issues = find_vault_issues(
        vault,
        forbid_report_notes=True,
        allow_formal_coverage_audits=True,
        profile="generic",
    )

    report_paths = {issue.path.as_posix() for issue in issues if issue.kind == "report_note"}
    assert report_paths == {"course/99_内容覆盖审查.md"}


def test_formal_coverage_exception_rejects_manifest_filename_case_alias(tmp_path: Path):
    vault = tmp_path / "vault"
    course = vault / "course"
    write(
        course / "SOURCE_MANIFEST.md",
        '---\nnote_type: "source_manifest"\n---\n\n# Source Manifest\n',
    )
    write(
        course / "99_内容覆盖审查.md",
        '---\nnote_type: "coverage_audit"\n---\n\n# Formal Coverage Audit\n',
    )

    issues = find_vault_issues(
        vault,
        forbid_report_notes=True,
        allow_formal_coverage_audits=True,
        profile="generic",
    )

    report_paths = {issue.path.as_posix() for issue in issues if issue.kind == "report_note"}
    assert report_paths == {"course/99_内容覆盖审查.md"}


def test_formal_coverage_manifest_directory_is_report_note_cli_failure(tmp_path: Path):
    vault = tmp_path / "vault"
    course = vault / "course"
    (course / "source_manifest.md").mkdir(parents=True)
    write(
        course / "99_内容覆盖审查.md",
        '---\nnote_type: "coverage_audit"\n---\n\n# Formal Coverage Audit\n',
    )

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--profile",
            "generic",
            "--forbid-report-notes",
            "--allow-formal-coverage-audits",
            str(vault),
        ],
        text=True,
        capture_output=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )

    assert result.returncode == 1
    assert "REPORT_NOTE: course/99_内容覆盖审查.md" in result.stdout


def test_markdown_files_excludes_internal_markdown_symlinks(tmp_path: Path):
    vault = tmp_path / "vault"
    target = vault / "target.md"
    alias = vault / "alias.md"
    write(target, "# Target\n")
    alias.symlink_to(target)

    paths = [path.relative_to(vault).as_posix() for path in markdown_files(vault)]

    assert paths == ["target.md"]


def test_vault_quality_excludes_guidance_tooling_cache_and_external_symlink(tmp_path: Path):
    write(tmp_path / "Actual.md", "# Actual\n")
    write(tmp_path / "AGENT.md", "# Guidance\n<<<<<<< should not be scanned\n")
    write(tmp_path / "scripts" / "README.md", "# Tooling\nTODO\n")
    write(tmp_path / ".pytest_cache" / "README.md", "# Cache\n<<<<<<< should not be scanned\n")
    outside = tmp_path.parent / "luna-quality-outside.md"
    write(outside, "# Outside\n<<<<<<< should not be scanned\n")
    (tmp_path / "linked.md").symlink_to(outside)

    issues = find_vault_issues(tmp_path)

    assert issues == []


def test_cli_reports_markdown_inventory_and_exclusion_reasons(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    write(vault / "Actual.md", "# Actual\n")
    write(vault / "AGENT.md", "# Guidance\n<<<<<<< should not be scanned\n")
    write(vault / "scripts" / "README.md", "# Tooling\nTODO\n")
    write(vault / "course" / ".git" / "cache.md", "# Cache\n<<<<<<< should not be scanned\n")
    write(vault / "course" / "skills" / "Learning.MD", "# Nested skill-name study note\n")
    write(
        vault / "course" / "skip-me" / "hidden.md",
        "# Explicitly skipped\n<<<<<<< should not be scanned\n",
    )
    outside = tmp_path / "outside"
    write(outside / "hidden.md", "# Outside\n<<<<<<< should not be scanned\n")
    try:
        (vault / "linked.MD").symlink_to(outside / "hidden.md")
        (vault / "course" / "external-topic").symlink_to(outside, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")

    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--skip-dir", "course/skip-me", str(vault)],
        text=True,
        capture_output=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "vault_quality_markdown_files 2" in result.stdout
    assert "vault_quality_excluded_paths 6" in result.stdout
    assert "EXCLUDED guidance_file: AGENT.md" in result.stdout
    assert "EXCLUDED cache_dir: course/.git" in result.stdout
    assert "EXCLUDED symlink_directory: course/external-topic" in result.stdout
    assert "EXCLUDED explicit_skip_dir: course/skip-me" in result.stdout
    assert "EXCLUDED symlink_file: linked.MD" in result.stdout
    assert "EXCLUDED root_tool_dir: scripts" in result.stdout
    assert "vault_quality_issues 0" in result.stdout


def test_markdown_inventory_fails_closed_when_walk_cannot_read_subtree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    vault = tmp_path / "vault"
    write(vault / "visible.md", "# Visible\n")
    blocked = vault / "unreadable"
    blocked.mkdir()
    real_scandir = quality_scanner.os.scandir

    def fail_on_blocked(path):
        if Path(path) == blocked:
            raise PermissionError(f"cannot read {path}")
        return real_scandir(path)

    monkeypatch.setattr(quality_scanner.os, "scandir", fail_on_blocked)

    with pytest.raises(PermissionError, match="cannot read"):
        markdown_files(vault)

    monkeypatch.setattr(sys, "argv", [str(SCRIPT), str(vault)])
    with pytest.raises(SystemExit) as caught:
        quality_scanner.main()
    assert caught.value.code == 2
    captured = capsys.readouterr()
    assert "cannot read" in captured.err
    assert "vault_quality_markdown_files" not in captured.out


@pytest.mark.parametrize("tool_dir", ("scripts", "skills", "build", "output"))
def test_only_root_level_tool_dirs_are_excluded(tmp_path: Path, tool_dir: str) -> None:
    write(tmp_path / tool_dir / "README.md", "# Root tooling\n<<<<<<< ignored at root\n")
    nested_note = tmp_path / "course" / tool_dir / "broken.md"
    write(nested_note, "# Nested study note\n<<<<<<< HEAD\nold\n=======\nnew\n>>>>>>> branch\n")

    issues = find_vault_issues(tmp_path)

    conflicts = [issue for issue in issues if issue.kind == "conflict_marker"]
    assert {issue.path.as_posix() for issue in conflicts} == {
        nested_note.relative_to(tmp_path).as_posix()
    }


@pytest.mark.parametrize(
    "cache_dir",
    (".git", ".obsidian", ".pytest_cache", ".ruff_cache", "__pycache__"),
)
def test_cache_dirs_are_excluded_at_any_depth(tmp_path: Path, cache_dir: str) -> None:
    write(tmp_path / "course" / cache_dir / "broken.md", "# Cache\n<<<<<<< ignored\n")

    assert markdown_files(tmp_path) == []
    assert find_vault_issues(tmp_path) == []


def test_uppercase_markdown_is_scanned_like_lowercase_markdown(tmp_path: Path) -> None:
    lowercase = tmp_path / "lowercase.md"
    uppercase = tmp_path / "course" / "uppercase.MD"
    write(lowercase, "# Lowercase\n")
    write(uppercase, "# Uppercase\n<<<<<<< HEAD\nold\n=======\nnew\n>>>>>>> branch\n")

    paths = {path.relative_to(tmp_path).as_posix() for path in markdown_files(tmp_path)}
    issues = find_vault_issues(tmp_path)

    assert paths == {"lowercase.md", "course/uppercase.MD"}
    assert any(
        issue.kind == "conflict_marker" and issue.path.as_posix() == "course/uppercase.MD"
        for issue in issues
    )


def test_markdown_files_do_not_follow_directory_symlinks_outside_vault(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    outside = tmp_path / "outside"
    write(outside / "nested" / "broken.md", "# Outside\n<<<<<<< should not be read\n")
    write(vault / "local.md", "# Local\n")
    alias = vault / "course" / "external"
    alias.parent.mkdir(parents=True)
    try:
        alias.symlink_to(outside, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"directory symlinks unavailable: {exc}")

    paths = [path.relative_to(vault).as_posix() for path in markdown_files(vault)]

    assert paths == ["local.md"]


def test_skip_dir_excludes_independent_nested_topic_and_nested_passes_alone(tmp_path: Path):
    parent = tmp_path / "course"
    nested = parent / "nested-topic"
    write(parent / "source_manifest.md", "# Parent manifest\n")
    write(nested / "source_manifest.md", "# Nested manifest\n")

    parent_issues = find_vault_issues(parent)
    skipped_parent_issues = find_vault_issues(
        parent,
        skip_dirs=[Path("nested-topic")],
    )
    nested_issues = find_vault_issues(nested)

    assert "duplicate_stem" in issue_kinds(parent_issues)
    assert skipped_parent_issues == []
    assert nested_issues == []


def test_skip_dir_is_exact_root_relative_directory_and_repeatable(tmp_path: Path):
    vault = tmp_path / "vault"
    write(vault / "topic" / "ignored.md", "# Ignored\n\nTODO\n")
    write(vault / "topic.md", "# Same-name file\n\nTODO\n")
    write(vault / "topic-similar" / "visible.md", "# Similar directory\n\nTODO\n")

    issues = find_vault_issues(
        vault,
        skip_dirs=[Path("topic"), Path("topic")],
    )

    residue_paths = {
        issue.path.as_posix()
        for issue in issues
        if issue.kind == "template_residue"
    }
    assert residue_paths == {"topic.md", "topic-similar/visible.md"}


def test_skip_dir_rejects_missing_non_directory_and_all_symlink_components(tmp_path: Path):
    vault = tmp_path / "vault"
    write(vault / "note.md", "# Note\n")
    write(vault / "real" / "nested" / "note.md", "# Real\n")
    (vault / "alias").symlink_to(vault / "real", target_is_directory=True)
    outside = tmp_path / "outside"
    write(outside / "note.md", "# Outside\n")
    (vault / "external").symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError, match="does not exist"):
        markdown_files(vault, skip_dirs=[Path("missing")])
    with pytest.raises(ValueError, match="not a directory"):
        markdown_files(vault, skip_dirs=[Path("note.md")])
    with pytest.raises(ValueError, match="symlink component.*alias"):
        markdown_files(vault, skip_dirs=[Path("alias")])
    with pytest.raises(ValueError, match="symlink component.*alias"):
        markdown_files(vault, skip_dirs=[Path("alias/nested")])
    with pytest.raises(ValueError, match="symlink component.*external"):
        markdown_files(vault, skip_dirs=[Path("external")])


def test_skip_dir_rejects_noncanonical_component_spelling_on_any_filesystem(tmp_path: Path):
    vault = tmp_path / "vault"
    write(vault / "CanonicalTopic" / "NestedPart" / "note.md", "# Canonical\n")

    with pytest.raises(ValueError, match="non-canonical spelling.*canonicaltopic.*CanonicalTopic"):
        markdown_files(vault, skip_dirs=[Path("canonicaltopic")])
    with pytest.raises(ValueError, match="non-canonical spelling.*nestedpart.*NestedPart"):
        markdown_files(vault, skip_dirs=[Path("CanonicalTopic/nestedpart")])


@pytest.mark.parametrize(
    "unsafe",
    (
        "/absolute",
        r"C:\topic",
        r"C:topic",
        r"\\server\share",
        r"\\?\C:\topic",
        r"\\.\PhysicalDrive0",
        r"C:\topic/mixed",
    ),
)
def test_skip_dir_rejects_posix_and_windows_anchors(
    tmp_path: Path,
    unsafe: str,
) -> None:
    vault = tmp_path / "vault"
    if not Path(unsafe).is_absolute():
        write(vault / unsafe / "note.md", "# Literal lookalike\n")
    else:
        vault.mkdir()

    with pytest.raises(ValueError, match="root-relative"):
        markdown_files(vault, skip_dirs=[Path(unsafe)])


def test_skip_dir_canonical_nested_paths_are_effective(tmp_path: Path):
    vault = tmp_path / "vault"
    write(vault / "real" / "nested" / "ignored.md", "# Ignored\n\nTODO\n")
    write(vault / "real" / "visible.md", "# Visible\n")

    nested_only = markdown_files(vault, skip_dirs=[Path("real/nested")])
    entire_real = markdown_files(vault, skip_dirs=[Path("real")])

    assert [path.relative_to(vault).as_posix() for path in nested_only] == [
        "real/visible.md"
    ]
    assert entire_real == []


def test_cli_skip_dir_is_repeatable_and_nested_topic_is_checked_separately(tmp_path: Path):
    parent = tmp_path / "course"
    nested = parent / "nested-topic"
    write(parent / "source_manifest.md", "# Parent manifest\n")
    write(nested / "source_manifest.md", "# Nested manifest\n")

    without_skip = subprocess.run(
        [sys.executable, str(SCRIPT), str(parent)],
        text=True,
        capture_output=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )
    with_repeated_skip = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--skip-dir",
            "nested-topic",
            "--skip-dir",
            "nested-topic",
            str(parent),
        ],
        text=True,
        capture_output=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )
    nested_result = subprocess.run(
        [sys.executable, str(SCRIPT), str(nested)],
        text=True,
        capture_output=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )

    assert without_skip.returncode == 1
    assert "DUPLICATE_STEM" in without_skip.stdout
    assert with_repeated_skip.returncode == 0
    assert nested_result.returncode == 0


def test_cli_skip_dir_rejects_symlink_and_noncanonical_aliases(tmp_path: Path):
    vault = tmp_path / "vault"
    write(vault / "CanonicalTopic" / "note.md", "# Canonical\n")
    (vault / "alias").symlink_to(
        vault / "CanonicalTopic",
        target_is_directory=True,
    )

    symlink_result = subprocess.run(
        [sys.executable, str(SCRIPT), "--skip-dir", "alias", str(vault)],
        text=True,
        capture_output=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )
    case_result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--skip-dir",
            "canonicaltopic",
            str(vault),
        ],
        text=True,
        capture_output=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )
    canonical_result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--skip-dir",
            "CanonicalTopic",
            str(vault),
        ],
        text=True,
        capture_output=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )

    assert symlink_result.returncode == 2
    assert "symlink component" in symlink_result.stderr
    assert case_result.returncode == 2
    assert "non-canonical spelling" in case_result.stderr
    assert canonical_result.returncode == 0
