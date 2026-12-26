import errno
import json
import subprocess
import sys
from pathlib import Path

import pytest

from algorithm_job_taxonomy import DIRECTIONS as CANONICAL_DIRECTIONS
import check_algorithm_job_vault as scanner


ROOT = Path(__file__).resolve().parents[1]
SCANNER = ROOT / "scripts" / "check_algorithm_job_vault.py"
SUBPROCESS_TIMEOUT_SECONDS = 60
KEY_FILES = (
    "00_算法岗学习地图.md",
    "01_岗位地图与学习方法.md",
    "34_官方JD样本与岗位能力矩阵.md",
    "97_算法岗知识体系覆盖矩阵.md",
    "算法岗知识点精简复习版_含公式.md",
    "算法岗知识点详细版_含公式.md",
)
DIRECTIONS = tuple(direction.label for direction in CANONICAL_DIRECTIONS)
ENTRIES = (
    "37_CV_视觉基础模型视频与部署.md",
    "35_NLP_LLM_训练对齐Agent与评测.md",
    "22_推荐系统_召回_排序与深度模型.md",
    "69_搜索算法_Query理解相关性LTR与语义检索.md",
    "38_语音_ASR_TTS与Speech2Speech.md",
    "79_机器人状态估计_SLAM标定融合与定位.md",
    "60_汽车算法_感知融合BEV占用与预测.md",
    "81_具身智能_VLA模仿学习离线RL与Sim2Real.md",
    "40_AI_Infra_CUDA与训练推理优化.md",
    "49_数据结构与算法_复杂度与高频范式.md",
    "108_C++17算法面试_STL与边界.md",
    "115_算法训练_对拍错题复做与模拟面试.md",
    "116_机器学习与深度学习手写题_NumPy_PyTorch与数值稳定.md",
)


def make_vault(tmp_path: Path) -> Path:
    vault = tmp_path / "vault"
    algorithm = vault / "算法岗学习笔记"
    algorithm.mkdir(parents=True)
    body = "\n".join(f"## {direction}\n路线入口" for direction in DIRECTIONS)
    for filename in KEY_FILES:
        (algorithm / filename).write_text(f"# 导航\n{body}\n", encoding="utf-8")
    for filename in ENTRIES:
        (algorithm / filename).write_text("---\ncourse: 算法岗学习笔记\n---\n# 条目\n", encoding="utf-8")
    return vault


def run_scan(vault: Path) -> tuple[int, dict]:
    result = subprocess.run(
        [sys.executable, str(SCANNER), str(vault), "--json"],
        capture_output=True,
        text=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )
    return result.returncode, json.loads(result.stdout)


def test_valid_nine_direction_fixture_passes(tmp_path):
    code, payload = run_scan(make_vault(tmp_path))
    assert code == 0
    assert payload["ok"] is True
    assert payload["issues"] == []


def test_missing_direction_is_reported(tmp_path):
    vault = make_vault(tmp_path)
    path = vault / "算法岗学习笔记" / KEY_FILES[0]
    path.write_text(path.read_text(encoding="utf-8").replace("## AI Infra\n路线入口\n", ""), encoding="utf-8")
    code, payload = run_scan(vault)
    assert code == 1
    assert any("AI Infra" in issue for issue in payload["issues"])


def test_direction_only_in_code_or_larger_ascii_token_does_not_satisfy_navigation(tmp_path):
    vault = make_vault(tmp_path)
    path = vault / "算法岗学习笔记" / KEY_FILES[0]
    text = path.read_text(encoding="utf-8").replace("## CV\n路线入口\n", "")
    path.write_text(text + "\n```text\nCV\n```\nCVR 是另一个指标。\n", encoding="utf-8")

    code, payload = run_scan(vault)

    assert code == 1
    assert any("missing canonical direction 'CV'" in issue for issue in payload["issues"])


def test_direction_only_in_frontmatter_does_not_satisfy_navigation(tmp_path):
    vault = make_vault(tmp_path)
    path = vault / "算法岗学习笔记" / KEY_FILES[0]
    body = path.read_text(encoding="utf-8").replace("## CV\n路线入口\n", "")
    path.write_text("---\naliases: [CV]\n---\n" + body, encoding="utf-8")

    code, payload = run_scan(vault)

    assert code == 1
    assert any("missing canonical direction 'CV'" in issue for issue in payload["issues"])


def test_extra_route_is_reported_but_natural_topic_prose_is_allowed(tmp_path):
    vault = make_vault(tmp_path)
    map_path = vault / "算法岗学习笔记" / KEY_FILES[0]
    map_path.write_text(map_path.read_text(encoding="utf-8") + "\n## 强化学习算法岗路线\n", encoding="utf-8")
    code, payload = run_scan(vault)
    assert code == 1
    assert any("强化学习算法岗" in issue for issue in payload["issues"])

    natural_vault = make_vault(tmp_path / "natural")
    (natural_vault / "算法岗学习笔记" / "35_NLP_LLM_训练对齐Agent与评测.md").write_text(
        "正文讨论强化学习、GNN、RAG 和多模态模型，但它们不是岗位分类。\n", encoding="utf-8"
    )
    code, payload = run_scan(natural_vault)
    assert code == 0, payload


def test_extra_route_in_topic_file_is_reported(tmp_path):
    vault = make_vault(tmp_path)
    topic = vault / "算法岗学习笔记" / "35_NLP_LLM_训练对齐Agent与评测.md"
    topic.write_text(topic.read_text(encoding="utf-8") + "\n## 强化学习算法岗路线\n", encoding="utf-8")

    code, payload = run_scan(vault)

    assert code == 1
    assert any("强化学习算法岗" in issue and topic.name in issue for issue in payload["issues"])


def test_extra_route_in_plain_prose_and_only_bypass_are_reported(tmp_path):
    vault = make_vault(tmp_path)
    topic = vault / "算法岗学习笔记" / "35_NLP_LLM_训练对齐Agent与评测.md"
    topic.write_text(
        topic.read_text(encoding="utf-8")
        + "\n下一阶段将强化学习算法岗路线作为新的求职入口。\n"
        + "只能新增多模态算法岗路线。\n",
        encoding="utf-8",
    )

    code, payload = run_scan(vault)

    assert code == 1
    assert any("强化学习算法岗" in issue for issue in payload["issues"])
    assert any("多模态算法岗" in issue for issue in payload["issues"])


def test_explicitly_rejected_extra_route_is_allowed(tmp_path):
    vault = make_vault(tmp_path)
    topic = vault / "算法岗学习笔记" / "35_NLP_LLM_训练对齐Agent与评测.md"
    topic.write_text(
        topic.read_text(encoding="utf-8")
        + "\n强化学习算法岗不是独立方向。\n"
        + "不要创建多模态算法岗路线。\n",
        encoding="utf-8",
    )

    code, payload = run_scan(vault)

    assert code == 0, payload


def test_prefixed_rejection_verbs_do_not_create_false_extra_routes(tmp_path):
    vault = make_vault(tmp_path)
    topic = vault / "算法岗学习笔记" / "35_NLP_LLM_训练对齐Agent与评测.md"
    topic.write_text(
        topic.read_text(encoding="utf-8")
        + "\n禁止创建强化学习算法岗路线。\n"
        + "不得新增多模态算法岗路线。\n"
        + "不应创建风控算法岗路线。\n",
        encoding="utf-8",
    )

    code, payload = run_scan(vault)

    assert code == 0, payload


def test_non_route_table_column_and_not_constitute_wording_are_allowed(tmp_path):
    vault = make_vault(tmp_path)
    topic = vault / "算法岗学习笔记" / "35_NLP_LLM_训练对齐Agent与评测.md"
    topic.write_text(
        topic.read_text(encoding="utf-8")
        + "\n| 看到的主题 | 归属方式 | 不能做的事 |\n"
        + "|---|---|---|\n"
        + "| 多模态 | 挂回九方向 | 创建多模态算法岗路线 |\n"
        + "\n本页不构成独立的“遥感算法岗”路线。\n",
        encoding="utf-8",
    )

    code, payload = run_scan(vault)

    assert code == 0, payload


def test_route_inside_tilde_fence_is_not_reported(tmp_path):
    vault = make_vault(tmp_path)
    topic = vault / "算法岗学习笔记" / "35_NLP_LLM_训练对齐Agent与评测.md"
    topic.write_text(
        topic.read_text(encoding="utf-8") + "\n~~~text\n## 强化学习算法岗路线\n~~~\n",
        encoding="utf-8",
    )

    code, payload = run_scan(vault)

    assert code == 0, payload


def test_shorter_backtick_run_does_not_close_longer_fence(tmp_path):
    vault = make_vault(tmp_path)
    topic = vault / "算法岗学习笔记" / "35_NLP_LLM_训练对齐Agent与评测.md"
    topic.write_text(
        topic.read_text(encoding="utf-8")
        + "\n````text\n```\n## 强化学习算法岗路线\n````\n",
        encoding="utf-8",
    )

    code, payload = run_scan(vault)

    assert code == 0, payload


def test_indented_pseudo_fence_does_not_hide_visible_route(tmp_path):
    vault = make_vault(tmp_path)
    topic = vault / "算法岗学习笔记" / "35_NLP_LLM_训练对齐Agent与评测.md"
    topic.write_text(
        topic.read_text(encoding="utf-8")
        + "\n    ```text\n## 强化学习算法岗路线\n    ```\n",
        encoding="utf-8",
    )

    code, payload = run_scan(vault)

    assert code == 1
    assert any("强化学习算法岗" in issue for issue in payload["issues"])


def test_backtick_in_fence_info_does_not_hide_visible_route(tmp_path):
    vault = make_vault(tmp_path)
    topic = vault / "算法岗学习笔记" / "35_NLP_LLM_训练对齐Agent与评测.md"
    topic.write_text(
        topic.read_text(encoding="utf-8")
        + "\n```bad`info\n## 强化学习算法岗路线\n```\n",
        encoding="utf-8",
    )

    code, payload = run_scan(vault)

    assert code == 1
    assert any("强化学习算法岗" in issue for issue in payload["issues"])


def test_frontmatter_issue_reports_physical_line_number(tmp_path):
    vault = make_vault(tmp_path)
    entry = vault / "算法岗学习笔记" / ENTRIES[0]
    entry.write_text("---\njob_track: risk_control\n---\n# 条目\n", encoding="utf-8")

    code, payload = run_scan(vault)

    assert code == 1
    assert any("legacy frontmatter direction at line 2" in issue for issue in payload["issues"])


def test_inline_frontmatter_direction_list_accepts_canonical_ids(tmp_path):
    vault = make_vault(tmp_path)
    entry = vault / "算法岗学习笔记" / ENTRIES[0]
    entry.write_text(
        "---\njob_tracks: [cv, ai_infra]\n---\n# 条目\n",
        encoding="utf-8",
    )

    code, payload = run_scan(vault)

    assert code == 0, payload


def test_inline_frontmatter_unknown_direction_is_reported_once(tmp_path):
    vault = make_vault(tmp_path)
    entry = vault / "算法岗学习笔记" / ENTRIES[0]
    entry.write_text(
        "---\njob_tracks: [cv, mystery_track]\n---\n# 条目\n",
        encoding="utf-8",
    )

    code, payload = run_scan(vault)

    assert code == 1
    matching = [issue for issue in payload["issues"] if "unknown frontmatter direction" in issue]
    assert len(matching) == 1
    assert "line 2" in matching[0]


def test_combined_route_and_old_frontmatter_are_reported(tmp_path):
    vault = make_vault(tmp_path)
    map_path = vault / "算法岗学习笔记" / KEY_FILES[0]
    map_path.write_text(map_path.read_text(encoding="utf-8") + "\n## 搜索与推荐路线\n", encoding="utf-8")
    entry = vault / "算法岗学习笔记" / ENTRIES[0]
    entry.write_text("---\njob_track: risk_control\n---\n# 条目\n", encoding="utf-8")
    code, payload = run_scan(vault)
    assert code == 1
    assert any("搜索与推荐路线" in issue for issue in payload["issues"])
    assert any("frontmatter" in issue for issue in payload["issues"])


def test_extra_matrix_column_is_reported(tmp_path):
    vault = make_vault(tmp_path)
    map_path = vault / "算法岗学习笔记" / KEY_FILES[0]
    map_path.write_text(
        map_path.read_text(encoding="utf-8")
        + "\n| 知识点 | CV | NLP / LLM | 强化学习 |\n",
        encoding="utf-8",
    )
    code, payload = run_scan(vault)
    assert code == 1
    assert any("matrix header" in issue for issue in payload["issues"])


def test_missing_dsa_entry_is_reported(tmp_path):
    vault = make_vault(tmp_path)
    (vault / "算法岗学习笔记" / "49_数据结构与算法_复杂度与高频范式.md").unlink()
    code, payload = run_scan(vault)
    assert code == 1
    assert any("49_数据结构与算法" in issue for issue in payload["issues"])


def test_nested_obsolete_route_is_reported_with_its_relative_path(tmp_path):
    vault = make_vault(tmp_path)
    obsolete = vault / "算法岗学习笔记" / "专题" / "103_强化学习_独立路线.MD"
    obsolete.parent.mkdir(parents=True)
    obsolete.write_text("# Archived route\n", encoding="utf-8")

    code, payload = run_scan(vault)

    assert code == 1
    assert any(
        "obsolete route file remains: 算法岗学习笔记/专题/103_强化学习_独立路线.MD" in issue
        for issue in payload["issues"]
    )


def test_nested_uppercase_markdown_is_scanned_for_route_and_frontmatter(tmp_path):
    vault = make_vault(tmp_path)
    note = vault / "算法岗学习笔记" / "专题" / "legacy.MD"
    note.parent.mkdir(parents=True)
    note.write_text(
        "---\njob_track: risk_control\n---\n# 主题\n\n## 强化学习算法岗路线\n",
        encoding="utf-8",
    )

    code, payload = run_scan(vault)

    assert code == 1
    assert any("算法岗学习笔记/专题/legacy.MD" in issue for issue in payload["issues"])
    assert any("legacy frontmatter direction" in issue for issue in payload["issues"])
    assert any("强化学习算法岗" in issue for issue in payload["issues"])


def test_nested_topical_markdown_remains_allowed(tmp_path):
    vault = make_vault(tmp_path)
    note = vault / "算法岗学习笔记" / "专题" / "强化学习基础.MD"
    note.parent.mkdir(parents=True)
    note.write_text("# 强化学习基础\n\n正文讨论强化学习与 RAG，但不把它们列为岗位路线。\n", encoding="utf-8")

    code, payload = run_scan(vault)

    assert code == 0, payload
    assert payload["algorithm_files"] == len(KEY_FILES) + len(ENTRIES) + 1


def test_markdown_symlink_to_outside_is_not_scanned(tmp_path):
    vault = make_vault(tmp_path)
    outside = tmp_path / "outside.md"
    outside.write_text("## 强化学习算法岗路线\n", encoding="utf-8")
    outside_dir = tmp_path / "outside-topic"
    outside_dir.mkdir()
    (outside_dir / "hidden.md").write_text("## 强化学习算法岗路线\n", encoding="utf-8")
    alias = vault / "算法岗学习笔记" / "external.md"
    alias_dir = vault / "算法岗学习笔记" / "external-topic"
    try:
        alias.symlink_to(outside)
        alias_dir.symlink_to(outside_dir, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")

    code, payload = run_scan(vault)

    assert code == 0, payload
    assert payload["algorithm_files"] == len(KEY_FILES) + len(ENTRIES)
    assert payload["excluded_paths"] == [
        {
            "path": "算法岗学习笔记/external-topic",
            "reason": "symlink_directory",
        },
        {
            "path": "算法岗学习笔记/external.md",
            "reason": "symlink_file",
        },
    ]

    result = subprocess.run(
        [sys.executable, str(SCANNER), str(vault)],
        capture_output=True,
        text=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert f"algorithm_job_files {len(KEY_FILES) + len(ENTRIES)}" in result.stdout
    assert "algorithm_job_excluded_paths 2" in result.stdout
    assert "EXCLUDED symlink_directory: 算法岗学习笔记/external-topic" in result.stdout
    assert "EXCLUDED symlink_file: 算法岗学习笔记/external.md" in result.stdout


def test_scanner_fails_closed_when_walk_cannot_read_subtree(tmp_path, monkeypatch, capsys):
    vault = make_vault(tmp_path)
    algorithm = vault / "算法岗学习笔记"
    blocked = algorithm / "unreadable"
    blocked.mkdir()
    real_scandir = scanner.os.scandir

    def fail_on_blocked(path):
        if Path(path) == blocked:
            raise PermissionError(f"cannot read {path}")
        return real_scandir(path)

    monkeypatch.setattr(scanner.os, "scandir", fail_on_blocked)

    with pytest.raises(PermissionError, match="cannot read"):
        scanner.scan(vault)

    monkeypatch.setattr(sys, "argv", [str(SCANNER), str(vault)])
    assert scanner.main() == 2
    captured = capsys.readouterr()
    assert "ERROR: cannot read" in captured.err
    assert "Traceback" not in captured.err
    assert "algorithm_job_files" not in captured.out


@pytest.mark.parametrize("json_output", [False, True])
@pytest.mark.parametrize("loop_kind", ["self", "mutual", "ancestor"])
def test_cli_rejects_symlink_loop_without_traceback(tmp_path, json_output, loop_kind):
    first = tmp_path / "first"
    second = tmp_path / "second"
    try:
        first.symlink_to(first if loop_kind == "self" else second, target_is_directory=True)
        if loop_kind != "self":
            second.symlink_to(first, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")
    root = first / "child" if loop_kind == "ancestor" else first

    result = subprocess.run(
        [sys.executable, str(SCANNER), str(root), *(["--json"] if json_output else [])],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )

    assert result.returncode == 2, result.stdout + result.stderr
    assert result.stdout == ""
    assert result.stderr.startswith("ERROR: ")
    assert str(first) in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("kind", ["missing", "file", "broken", "empty"])
def test_cli_distinguishes_unusable_root_from_incomplete_vault(
    tmp_path, monkeypatch, capsys, kind
):
    root = tmp_path / kind
    if kind == "file":
        root.write_text("test", encoding="utf-8")
    elif kind == "broken":
        try:
            root.symlink_to(tmp_path / "absent", target_is_directory=True)
        except OSError as exc:
            pytest.skip(f"symlinks unavailable: {exc}")
    elif kind == "empty":
        root.mkdir()
    monkeypatch.setattr(sys, "argv", [str(SCANNER), str(root), "--json"])

    status = scanner.main()
    streams = capsys.readouterr()
    if kind == "empty":
        assert status == 1
        assert streams.err == ""
        assert json.loads(streams.out)["ok"] is False
    else:
        assert status == 2
        assert streams.out == ""
        assert streams.err.startswith("ERROR: ")
        assert "Traceback" not in streams.err


@pytest.mark.parametrize("error_type", [RuntimeError, OSError])
def test_cli_handles_both_path_resolution_error_types(tmp_path, monkeypatch, capsys, error_type):
    root = tmp_path / "loop"
    error = (
        RuntimeError(f"Symlink loop from {root}")
        if error_type is RuntimeError
        else OSError(errno.ELOOP, "Too many levels of symbolic links", str(root))
    )

    def fail_resolve(self, *args, **kwargs):
        raise error

    def unexpected_scan(_root):
        pytest.fail("a failed path resolution must not start a scan")

    monkeypatch.setattr(Path, "resolve", fail_resolve)
    monkeypatch.setattr(scanner, "scan", unexpected_scan)
    monkeypatch.setattr(sys, "argv", [str(SCANNER), str(root)])

    assert scanner.main() == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("ERROR: ")
    assert str(root) in captured.err
    assert "Traceback" not in captured.err


def direction_table():
    return "\n".join([
        "| 方向 ID | 本库方向 | 练习 |",
        "|---|---|---|",
        *(f"| `{item.id}` | **{item.label}** | [[练习\\|题目]] |" for item in CANONICAL_DIRECTIONS),
    ]) + "\n"


@pytest.mark.parametrize("location", ["map", "route"])
@pytest.mark.parametrize(("problem", "signal"), [
    ("swap", "label mismatch"),
    ("extra", "unknown direction ID"),
    ("repeat", "duplicate direction ID"),
    ("missing", "missing direction ID"),
])
def test_direction_table_checks_pairs_even_with_labels_in_prose(tmp_path, location, problem, signal):
    vault = make_vault(tmp_path)
    rows = direction_table().splitlines()
    if problem == "swap":
        rows[2] = rows[2].replace("**CV**", "**搜索**")
        rows[5] = rows[5].replace("**搜索**", "**CV**")
    elif problem == "extra":
        rows.append("| `extra` | 附加 | 例子 |")
    elif problem == "repeat":
        rows.append(rows[3])
    else:
        rows.pop(2)
    table = "\n".join(rows) + "\n\n" + "、".join(DIRECTIONS)
    if location == "map":
        note = vault / "算法岗学习笔记" / KEY_FILES[1]
        body = table.replace("方向 ID | 本库方向", "ID | 顶层方向")
    else:
        note = vault / "学习路径" / "plan.MD"
        note.parent.mkdir()
        body = "---\nnote_type: navigation\ntags: [topic/algorithm-job]\n---\n"
        body += table.replace("方向 ID | 本库方向", "ID | 方向")
    note.write_text(body, encoding="utf-8")
    code, payload = run_scan(vault)
    assert code == 1
    assert any(signal in issue and note.name in issue for issue in payload["issues"])


def test_direction_table_checks_each_table_separately(tmp_path):
    vault = make_vault(tmp_path)
    note = vault / "算法岗学习笔记" / KEY_FILES[0]
    note.write_text(direction_table() + "\n" + direction_table().split("| `ai_infra`")[0], encoding="utf-8")
    result = scanner.scan(vault)
    assert any("missing direction ID 'ai_infra'" in issue for issue in result["issues"])


def test_direction_table_scope_and_visible_text(tmp_path):
    vault = make_vault(tmp_path)
    note = vault / "学习路径" / "lesson.md"
    note.parent.mkdir()
    prefix = '---\nnote_type: "navigation"\ntags:\n  - "topic/algorithm-job"\n---\n'
    good = direction_table().replace("**CV**", r"[[visual\|CV]]")
    bad = direction_table().replace("`cv`", "`unknown`")
    note.write_text(prefix + good + "\n```md\n" + bad + "```\n<!--\n" + bad + "-->\n", encoding="utf-8")
    (note.parent / "other.md").write_text(bad, encoding="utf-8")
    (note.parent / "exercise.md").write_text(prefix.replace("navigation", "course_note") + bad, encoding="utf-8")
    (note.parent / "another.md").write_text(prefix.replace("algorithm-job", "other") + bad, encoding="utf-8")
    code, payload = run_scan(vault)
    assert code == 0, payload
    assert payload["algorithm_files"] == len(KEY_FILES) + len(ENTRIES)
    assert payload["direction_tables"] == 1


@pytest.mark.parametrize("linked", ["directory", "file"])
def test_direction_table_does_not_follow_links(tmp_path, linked):
    vault = make_vault(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "danger.md").write_bytes(b"\xff")
    folder = vault / "学习路径"
    try:
        if linked == "directory":
            folder.symlink_to(outside, target_is_directory=True)
            path = folder
        else:
            folder.mkdir()
            path = folder / "copy.md"
            path.symlink_to(outside / "danger.md")
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")
    result = scanner.scan(vault)
    assert result["ok"]
    assert {"path": path.relative_to(vault).as_posix(), "reason": f"symlink_{linked}"} in result["excluded_paths"]


def test_direction_table_preserves_line_numbers_and_skips_postings(tmp_path):
    vault = make_vault(tmp_path)
    path = vault / "算法岗学习笔记" / KEY_FILES[0]
    postings = "| ID | 方向 |\n|---|---|\n| 1001 | CV |\n"
    prefix = "<!--\n说明\n-->\n\n" + postings + "\n"
    body = direction_table().replace("`cv`", "`new`")
    path.write_text(prefix + body, encoding="utf-8")
    result = scanner.scan(vault)
    assert result["direction_tables"] == 1
    assert f"算法岗学习笔记/{path.name}:11: unknown direction ID 'new'" in result["issues"]


def test_direction_table_skill_validator_rejects_mislabelled_id(tmp_path, monkeypatch, capsys):
    import validate_skill

    sample = tmp_path / "SKILL.md"
    text = validate_skill.SKILL.read_text(encoding="utf-8")
    sample.write_text(text.replace("| `cv` | CV |", "| `cv` | 搜索 |"), encoding="utf-8")
    monkeypatch.setattr(validate_skill, "SKILL", sample)
    assert validate_skill.main() == 1
    assert "ID and label pairs" in capsys.readouterr().err


def priority_matrix(labels=DIRECTIONS):
    def row(*cells):
        return "| " + " | ".join(cells) + " |"

    return "\n".join([
        row("知识点/产物", "优先级", *labels),
        row("---", "---", *[":---:" for _ in labels]),
        row(r"[[topic\|练习]]", "P2", *["P1" if i == 0 else "—" for i in range(len(labels))]),
        row("检查", "P0", *["P0" for _ in labels]),
    ]) + "\n"


@pytest.mark.parametrize(("fault", "signal", "offset"), [
    ("missing", "missing direction column", 0),
    ("repeated", "duplicate direction column", 0),
    ("extra", "unknown direction column", 0),
    ("divider", "matrix separator", 1),
    ("empty", "no topic rows", 0),
    ("short", "matrix row width", 2),
    ("long", "matrix row width", 2),
    ("blank", "empty topic", 2),
    ("overall", "invalid priority", 2),
    ("cell", "invalid priority", 3),
    ("trailing", "invalid priority", 3),
])
def test_priority_matrix_rejects_ambiguous_cells(tmp_path, fault, signal, offset):
    vault = make_vault(tmp_path)
    note = vault / "算法岗学习笔记" / KEY_FILES[3]
    prefix = note.read_text(encoding="utf-8") + "\n" + priority_matrix() + "\n"
    labels = list(DIRECTIONS)
    if fault == "missing":
        labels.pop()
    elif fault == "repeated":
        labels[-1] = labels[0]
    elif fault == "extra":
        labels.append("Other")
    lines = priority_matrix(labels).splitlines()
    if fault == "divider":
        lines[1] = lines[1].rsplit("|", 2)[0] + "|"
    elif fault == "empty":
        lines = lines[:2]
    elif fault == "short":
        lines[2] = lines[2].rsplit("|", 2)[0] + "|"
    elif fault == "long":
        lines[2] += " P2 |"
    elif fault == "blank":
        lines[2] = lines[2].replace(r"[[topic\|练习]]", "")
    elif fault == "overall":
        lines[2] = lines[2].replace("P2", "—", 1)
    elif fault == "cell":
        lines[3] = lines[3].replace("P0 | P0", "P0 | P3", 1)
    elif fault == "trailing":
        lines[3] = lines[3].removesuffix(" P0 |") + "|"
    note.write_text(prefix + "\n".join(lines), encoding="utf-8")
    report = scanner.scan(vault)
    position = len(prefix.splitlines()) + 1 + offset
    assert not report["ok"]
    assert any(f"{note.name}:{position}:" in issue and signal in issue for issue in report["issues"])


def test_priority_matrix_checks_visible_cells_and_keeps_index_count(tmp_path):
    vault = make_vault(tmp_path)
    note = vault / "算法岗学习笔记" / KEY_FILES[3]
    good = priority_matrix(DIRECTIONS[::-1]).replace("CV", r"[[visual\|CV]]")
    good = good.replace("P2", "`P2`").replace("P1", "**P1**")
    bad = priority_matrix(DIRECTIONS[:-1])
    other = "| 知识点/产物 | 优先级 | 备注 |\n|---|---|---|\n| 讨论 | 低 | 组内 |\n"
    note.write_text(good + "\n~~~\n" + bad + "~~~\n\n<!--\n" + bad + "-->\n\n" + other, encoding="utf-8")
    report = scanner.scan(vault)
    assert report["ok"], report
    assert report["direction_tables"] == 0


def test_priority_matrix_checks_tagged_navigation_only_outside_tree(tmp_path):
    vault = make_vault(tmp_path)
    note = vault / "学习路径" / "plan.md"
    note.parent.mkdir()
    prefix = "---\nnote_type: navigation\ntags: [topic/algorithm-job]\n---\n"
    body = priority_matrix(DIRECTIONS[:-1])
    note.write_text(prefix + body, encoding="utf-8")
    note.with_name("other.md").write_text(body, encoding="utf-8")
    report = scanner.scan(vault)
    assert len(report["issues"]) == 1
    assert "plan.md:5: missing direction column" in report["issues"][0]
