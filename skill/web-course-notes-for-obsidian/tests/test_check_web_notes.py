from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import pytest

from scripts.check_web_notes import load_manifest_rows
from scripts.collect_web_sources import build_manifest, collect_sources


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_web_notes.py"
SUBPROCESS_TIMEOUT_SECONDS = 60


def run_checker(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(root), *args],
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_entry_map(collection: Path) -> None:
    write(collection / "00_Learning_Map.md", "# Learning Map\n\n[[01_Course]]\n")


def manifest(
    source: str,
    resource: str | None = None,
    *,
    page_kind: str = "course_page",
    resources: list[tuple[str, str, str, str]] | None = None,
) -> str:
    learning_rows = ""
    if resource:
        resources = [(resource, "listed", "listed", "")]
    for resource_url, access, status, error in resources or []:
        learning_rows += f"| pdf | Paper PDF | {resource_url} | {access} | {status} | {error} | {source} |\n"
    return (
        "# Source Manifest\n\n"
        "## Pages\n\n"
        "| Kind | Title | Original Source | URL | Access | Status | Error | Description |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        f"| {page_kind} | Course | {source} | {source} | ok | ok |  | Course page |\n"
        "\n"
        "## Learning Resources\n\n"
        "| Kind | Title | URL | Access | Status | Error | Source Page |\n"
        "| --- | --- | --- | --- | --- | --- | --- |\n"
        f"{learning_rows}"
    )


def test_check_web_notes_fails_on_scaffold_residue_and_missing_user_source(tmp_path: Path):
    collection = tmp_path / "collection"
    source = "https://example.com/course"
    write(collection / "source_manifest.md", manifest(source))
    write_entry_map(collection)
    write(
        collection / "01_Course.md",
        "---\nstatus: scaffold\n---\n\n# Course\n\n- 待补充: source details.\n",
    )

    result = run_checker(collection, "--source", source, "--source", "https://example.com/missing")

    assert result.returncode == 1
    assert "SCAFFOLD_RESIDUE" in result.stdout
    assert "MISSING_USER_SOURCE" in result.stdout


@pytest.mark.parametrize(
    "code_block",
    [
        "```python\n# TODO: upstream example\npass\n```",
        "~~~text\nTo complete: literal source text\n~~~",
        "`TODO: inline code`",
        "    TODO: indented code",
        "> ```text\n> 待补充: quoted code\n> ```",
        "- ```text\n  TODO: list code\n  ```",
    ],
    ids=("fenced", "tilde", "inline", "indented", "blockquote", "list"),
)
def test_check_web_notes_ignores_scaffold_words_in_commonmark_code(
    tmp_path: Path,
    code_block: str,
) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/course"
    write(collection / "source_manifest.md", manifest(source))
    write_entry_map(collection)
    write(
        collection / "01_Course.md",
        f"# Course\n\nFinished source-specific explanation.\n\n{code_block}\n",
    )

    result = run_checker(collection, "--source", source)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "web_note_issues 0" in result.stdout


def test_check_web_notes_still_reports_visible_scaffold_word(tmp_path: Path) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/course"
    write(collection / "source_manifest.md", manifest(source))
    write_entry_map(collection)
    write(
        collection / "01_Course.md",
        "# Course\n\nFinished source-specific explanation.\n\nTODO: add the missing experiment.\n",
    )

    result = run_checker(collection, "--source", source)

    assert result.returncode == 1
    assert "SCAFFOLD_RESIDUE" in result.stdout


def test_check_web_notes_passes_finalized_note_and_per_link_resource(tmp_path: Path):
    collection = tmp_path / "collection"
    source = "https://example.com/course"
    resource = "https://example.com/paper.pdf"
    write(collection / "source_manifest.md", manifest(source, resource))
    write_entry_map(collection)
    write(
        collection / "01_Course.md",
        (
            "# Course\n\n"
            f"Source: {source}\n\n"
            f"Resource note: {resource}\n\n"
            "This note explains the reading list item with concrete mechanisms, limitations, and next checks.\n"
        ),
    )

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "web_note_issues 0" in result.stdout


@pytest.mark.parametrize(
    ("link_label", "include_resource_in_note", "expected_returncode"),
    [
        (r"Paper P(A \| B)", False, 1),
        (r"Paper P(A \| B)", True, 0),
        ("Paper P(A | B)", False, 1),
        ("Paper P(A | B)", True, 0),
    ],
    ids=("escaped-pipe-missing-note", "escaped-pipe-note-present", "plain-pipe-missing-note", "plain-pipe-note-present"),
)
def test_collector_manifest_round_trip_requires_each_learning_resource_note(
    tmp_path: Path,
    link_label: str,
    include_resource_in_note: bool,
    expected_returncode: int,
) -> None:
    collection = tmp_path / "collection"
    html_path = tmp_path / "course.html"
    resource = "https://example.com/paper.pdf"
    html_path.write_text(
        f"<!doctype html><title>Course</title><a href=\"{resource}\">{link_label}</a>",
        encoding="utf-8",
    )
    page = collect_sources([str(html_path)])[0]
    generated_manifest = build_manifest([page])
    write(collection / "source_manifest.md", generated_manifest)
    resource_rows = [
        row for row in load_manifest_rows(collection / "source_manifest.md")
        if row.section == "Learning Resources"
    ]
    assert len(resource_rows) == 1
    assert resource_rows[0].values["Title"] == link_label
    write_entry_map(collection)
    note_resource = f"\n\nSource: {resource}" if include_resource_in_note else ""
    write(
        collection / "01_Course.md",
        "# Course\n\nFinalized course-specific explanation." + note_resource + "\n",
    )

    result = run_checker(collection, "--per-link-notes")

    assert result.returncode == expected_returncode, result.stdout + result.stderr
    if include_resource_in_note:
        assert "web_note_issues 0" in result.stdout
    else:
        assert "MISSING_PER_LINK_NOTE" in result.stdout
        assert resource in result.stdout


@pytest.mark.parametrize(
    ("malformation", "expected_message"),
    [
        ("missing_pages_header", "Pages section is missing its table header"),
        ("missing_resources_header", "Learning Resources section is missing its table header"),
        ("duplicate_column", "duplicate column name"),
        ("malformed_row", "has 2 cells; expected 7"),
        ("missing_leading_pipe", "malformed Learning Resources table row is missing its leading"),
        ("missing_table_delimiters", "malformed Learning Resources table row is missing Markdown table delimiters"),
        ("empty_resource_url", "Learning Resources row has an empty URL"),
        ("invalid_resource_url_syntax", "Learning Resources URL has invalid syntax"),
        ("invalid_page_url_syntax", "Pages URL has invalid syntax"),
        ("empty_page_url", "Pages row has an empty Kind, Original Source, or URL"),
    ],
)
def test_check_web_notes_rejects_malformed_manifest_tables(
    tmp_path: Path,
    malformation: str,
    expected_message: str,
) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/readings"
    resource = "https://example.com/paper.pdf"
    manifest_text = manifest(source, resource)
    if malformation == "missing_pages_header":
        pages_table = (
            "## Pages\n\n"
            "| Kind | Title | Original Source | URL | Access | Status | Error | Description |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
            f"| course_page | Course | {source} | {source} | ok | ok |  | Course page |\n"
        )
        manifest_text = manifest_text.replace(pages_table, "## Pages\n\n")
    elif malformation == "missing_resources_header":
        manifest_text = manifest(source)
        resource_table = (
            "## Learning Resources\n\n"
            "| Kind | Title | URL | Access | Status | Error | Source Page |\n"
            "| --- | --- | --- | --- | --- | --- | --- |\n"
        )
        manifest_text = manifest_text.replace(resource_table, "## Learning Resources\n\n")
    elif malformation == "duplicate_column":
        manifest_text = manifest_text.replace(
            "| Kind | Title | URL | Access | Status | Error | Source Page |",
            "| Kind | URL | URL | Access | Status | Error | Source Page |",
        )
    elif malformation == "malformed_row":
        manifest_text += "| pdf | truncated row |\n"
    elif malformation == "missing_leading_pipe":
        manifest_text += f"pdf | Malformed row | {resource} | listed | listed |  | {source} |\n"
    elif malformation == "missing_table_delimiters":
        manifest_text += f"pdf Malformed row {resource} listed listed source {source}\n"
    elif malformation == "empty_resource_url":
        manifest_text = manifest(
            source,
            resources=[("", "listed", "listed", "")],
        )
    elif malformation == "invalid_resource_url_syntax":
        manifest_text = manifest(
            source,
            resources=[("http://[", "inaccessible", "skipped", "malformed source URL")],
        )
    elif malformation == "invalid_page_url_syntax":
        manifest_text = manifest(source).replace(
            f"| course_page | Course | {source} | {source} |",
            f"| course_page | Course | {source} | http://[ |",
        )
    elif malformation == "empty_page_url":
        manifest_text = manifest(source).replace(
            f"| course_page | Course | {source} | {source} |",
            f"| course_page | Course | {source} |  |",
        )
    write(collection / "source_manifest.md", manifest_text)
    write_entry_map(collection)
    write(collection / "01_Course.md", f"# Course\n\nSource-specific explanation: {source}\n")

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 1
    assert "INVALID_MANIFEST" in result.stdout
    assert expected_message in result.stdout


def test_check_web_notes_accepts_legacy_minimal_manifest_headers(tmp_path: Path) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/readings"
    resource = "https://example.com/readings/chapter-1"
    write(
        collection / "source_manifest.md",
        "# Source Manifest\n\n"
        "## Pages\n\n"
        "| Kind | Original Source | URL |\n"
        "| --- | --- | --- |\n"
        f"| book_or_chapter | {source} | {source} |\n\n"
        "## Learning Resources\n\n"
        "| URL | Access | Status |\n"
        "| --- | --- | --- |\n"
        f"| {resource} | listed | listed |\n",
    )
    write_entry_map(collection)
    write(
        collection / "01_Chapter.md",
        f"# Chapter\n\nSource: {source}\n\nResource: {resource}\n\nFinished explanation.\n",
    )

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "web_note_issues 0" in result.stdout


def test_manifest_parser_preserves_windows_paths_regex_and_latex(tmp_path: Path) -> None:
    collection = tmp_path / "collection"
    source = r"C:\Course\index.html"
    write(collection / "source_manifest.md", manifest(source))
    rows_text = (collection / "source_manifest.md").read_text(encoding="utf-8")
    rows_text = rows_text.replace("Course page |", r"regex \d+ and latex \alpha |")
    write(collection / "source_manifest.md", rows_text)
    rows = load_manifest_rows(collection / "source_manifest.md")
    assert rows[0].values["Original Source"] == source
    assert rows[0].values["Description"] == r"regex \d+ and latex \alpha"
    write_entry_map(collection)
    write(collection / "01_Course.md", "# Course\n\nFinal explanation.\n")

    result = run_checker(collection, "--source", source)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "web_note_issues 0" in result.stdout


def test_check_web_notes_does_not_require_notes_for_provenance_helpers(tmp_path: Path):
    collection = tmp_path / "collection"
    source = "https://example.com/course"
    helper = "https://example.com/static/app.js"
    manifest_text = manifest(source) + (
        "\n## Provenance Helpers\n\n"
        "| Kind | Title | URL | Source Page |\n"
        "| --- | --- | --- | --- |\n"
        f"| web_page | Client bundle | {helper} | {source} |\n"
    )
    write(collection / "source_manifest.md", manifest_text)
    write_entry_map(collection)
    write(collection / "01_Course.md", f"# Course\n\nSource: {source}\n\nFinal explanation.\n")

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "web_note_issues 0" in result.stdout


def test_check_web_notes_direct_pdf_requires_finalized_map_and_detail_note(tmp_path: Path):
    collection = tmp_path / "collection"
    source = "https://example.com/papers/paper.pdf"
    write(collection / "source_manifest.md", manifest(source, page_kind="pdf", resources=[(source, "recorded", "recorded", "")]))

    incomplete = run_checker(collection, "--source", source)
    assert incomplete.returncode == 1
    assert "MISSING_ENTRY_MAP" in incomplete.stdout
    assert "MISSING_DETAIL_NOTE" in incomplete.stdout

    write_entry_map(collection)
    write(collection / "01_Course.md", f"# Course\n\nSource: {source}\n\nFinal source-specific explanation.\n")
    result = run_checker(collection, "--source", source)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "web_note_issues 0" in result.stdout


@pytest.mark.parametrize(
    "support_name",
    [
        "99_内容覆盖审查.md",
        "source_manifest_2.md",
        "source_coverage_audit.md",
        "validation_report.md",
    ],
)
def test_check_web_notes_support_artifact_does_not_satisfy_detail_contract(
    tmp_path: Path,
    support_name: str,
) -> None:
    collection = tmp_path / support_name.removesuffix(".md")
    source = "https://example.com/course"
    write(collection / "source_manifest.md", manifest(source))
    write_entry_map(collection)
    write(
        collection / support_name,
        f"# Validation support\n\n| source | status |\n|---|---|\n| {source} | covered |\n",
    )

    result = run_checker(collection, "--source", source)

    assert result.returncode == 1
    assert "MISSING_DETAIL_NOTE" in result.stdout


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("README.md", "# Collection README\n"),
        ("AGENT.md", "# Agent Instructions\n\nRun the validator.\n"),
        ("01_Empty.md", "# Empty Topic\n\n## Notes\n"),
    ],
)
def test_check_web_notes_shell_markdown_does_not_satisfy_detail_contract(
    tmp_path: Path,
    name: str,
    text: str,
) -> None:
    collection = tmp_path / name.removesuffix(".md")
    source = "https://example.com/course"
    write(collection / "source_manifest.md", manifest(source))
    write_entry_map(collection)
    write(collection / name, text)

    result = run_checker(collection, "--source", source)

    assert result.returncode == 1
    assert "MISSING_DETAIL_NOTE" in result.stdout


def test_check_web_notes_accepts_short_genuine_detail_note(tmp_path: Path) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/course"
    write(collection / "source_manifest.md", manifest(source))
    write_entry_map(collection)
    write(collection / "01_Topic.md", "# Topic\n\nUseful insight.\n")

    result = run_checker(collection, "--source", source)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "web_note_issues 0" in result.stdout


def test_check_web_notes_per_link_requires_genuine_detail_note(tmp_path: Path) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/course"
    resource = "https://example.com/paper.pdf"
    write(collection / "source_manifest.md", manifest(source, resource))
    write_entry_map(collection)
    write(collection / "README.md", f"# README\n\nResource: {resource}\n")

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 1
    assert "MISSING_DETAIL_NOTE" in result.stdout
    assert "MISSING_PER_LINK_NOTE" in result.stdout


@pytest.mark.parametrize("entry_name", ["00_Course_Overview.md", "00 Course Overview.md"])
def test_check_web_notes_accepts_english_course_overview_entry_map(
    tmp_path: Path,
    entry_name: str,
) -> None:
    collection = tmp_path / entry_name.removesuffix(".md")
    source = "https://example.com/course"
    write(collection / "source_manifest.md", manifest(source))
    write(collection / entry_name, "# Course Overview\n\n[[01_Topic]]\n")
    write(collection / "01_Topic.md", "# Topic\n\nUseful insight.\n")

    result = run_checker(collection, "--source", source)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "web_note_issues 0" in result.stdout


def test_check_web_notes_fails_when_reading_list_resource_has_no_note(tmp_path: Path):
    collection = tmp_path / "collection"
    source = "https://example.com/readings"
    chapter_1 = "https://example.com/readings/chapter-1"
    chapter_2 = "https://example.com/readings/chapter-2"
    write(
        collection / "source_manifest.md",
        manifest(
            source,
            page_kind="book_or_chapter",
            resources=[(chapter_1, "listed", "listed", ""), (chapter_2, "listed", "listed", "")],
        ),
    )
    write_entry_map(collection)
    write(collection / "01_Chapter_1.md", f"# Chapter 1\n\nSource: {chapter_1}\n\nFinished source-specific note.\n")

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 1
    assert "MISSING_PER_LINK_NOTE" in result.stdout
    assert chapter_2 in result.stdout


def test_per_link_notes_rejects_one_aggregator_for_multiple_resources(
    tmp_path: Path,
) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/readings"
    chapter_1 = "https://example.com/readings/chapter-1"
    chapter_2 = "https://example.com/readings/chapter-2"
    write(
        collection / "source_manifest.md",
        manifest(
            source,
            page_kind="book_or_chapter",
            resources=[
                (chapter_1, "listed", "listed", ""),
                (chapter_2, "listed", "listed", ""),
            ],
        ),
    )
    write_entry_map(collection)
    write(
        collection / "01_Aggregate.md",
        f"# Aggregate\n\n{chapter_1}\n\n{chapter_2}\n\nCombined explanation.\n",
    )

    aggregated = run_checker(collection, "--source", source, "--per-link-notes")
    assert aggregated.returncode == 1
    assert aggregated.stdout.count("MISSING_PER_LINK_NOTE") == 1

    write(
        collection / "02_Chapter_2.md",
        f"# Chapter 2\n\n{chapter_2}\n\nIndependent explanation.\n",
    )
    separated = run_checker(collection, "--source", source, "--per-link-notes")
    assert separated.returncode == 0, separated.stdout + separated.stderr


def test_check_web_notes_skipped_or_inaccessible_resource_does_not_require_note(tmp_path: Path):
    collection = tmp_path / "collection"
    source = "https://example.com/readings"
    chapter_1 = "https://example.com/readings/chapter-1"
    chapter_2 = "https://example.com/readings/chapter-2"
    write(
        collection / "source_manifest.md",
        manifest(
            source,
            page_kind="book_or_chapter",
            resources=[
                (chapter_1, "listed", "listed", ""),
                (chapter_2, "inaccessible", "skipped", "HTTP 403"),
            ],
        ),
    )
    write_entry_map(collection)
    write(collection / "01_Chapter_1.md", f"# Chapter 1\n\nSource: {chapter_1}\n\nFinished source-specific note.\n")

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "web_note_issues 0" in result.stdout


def test_collector_generated_inaccessible_resource_error_keeps_explicit_exemption(tmp_path: Path) -> None:
    collection = tmp_path / "collection"
    missing_pdf = tmp_path / "missing-paper.pdf"
    page = collect_sources([str(missing_pdf)])[0]
    generated_manifest = build_manifest([page])
    assert page.access_status == "inaccessible"
    assert page.error
    write(collection / "source_manifest.md", generated_manifest)
    write_entry_map(collection)
    write(collection / "01_Paper.md", "# Paper\n\nFinished source-specific explanation.\n")

    result = run_checker(collection, "--source", str(missing_pdf), "--per-link-notes")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "web_note_issues 0" in result.stdout


def test_arbitrary_resource_error_text_does_not_exempt_missing_note(tmp_path: Path) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/readings"
    chapter_1 = "https://example.com/readings/chapter-1"
    chapter_2 = "https://example.com/readings/chapter-2"
    write(
        collection / "source_manifest.md",
        manifest(
            source,
            page_kind="book_or_chapter",
            resources=[
                (chapter_1, "listed", "listed", ""),
                (chapter_2, "listed", "listed", "no chapter note yet"),
            ],
        ),
    )
    write_entry_map(collection)
    write(collection / "01_Chapter_1.md", f"# Chapter 1\n\nSource: {chapter_1}\n\nFinished explanation.\n")

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 1
    assert "MISSING_PER_LINK_NOTE" in result.stdout
    assert chapter_2 in result.stdout


@pytest.mark.parametrize(
    ("access", "status"),
    [("listed", "inaccessible"), ("inaccessible", "listed"), ("ok", "failed"), ("http_403", "ok")],
)
def test_check_web_notes_rejects_contradictory_resource_states(
    tmp_path: Path,
    access: str,
    status: str,
) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/readings"
    resource = "https://example.com/readings/chapter-1"
    write(
        collection / "source_manifest.md",
        manifest(
            source,
            page_kind="book_or_chapter",
            resources=[(resource, access, status, "HTTP 403")],
        ),
    )
    write_entry_map(collection)
    write(collection / "01_Chapter_1.md", f"# Chapter 1\n\nSource: {resource}\n\nFinished explanation.\n")

    result = run_checker(collection, "--source", source)

    assert result.returncode == 1
    assert "CONTRADICTORY_RESOURCE_STATUS" in result.stdout
    assert resource in result.stdout


def test_check_web_notes_rejects_external_manifest_symlink(tmp_path: Path) -> None:
    collection = tmp_path / "collection"
    collection.mkdir()
    source = "https://example.com/course"
    outside_manifest = tmp_path / "outside_manifest.md"
    write(outside_manifest, manifest(source))
    (collection / "source_manifest.md").symlink_to(outside_manifest)
    write_entry_map(collection)
    write(collection / "01_Course.md", f"# Course\n\nSource: {source}\n\nFinished note.\n")

    result = run_checker(collection, "--source", source)

    assert result.returncode == 1
    assert "UNSAFE_SYMLINK" in result.stdout
    assert "INVALID_MANIFEST" in result.stdout


def test_check_web_notes_rejects_external_per_link_note_symlink(tmp_path: Path) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/course"
    resource = "https://example.com/paper.pdf"
    write(collection / "source_manifest.md", manifest(source, resource))
    write_entry_map(collection)
    write(collection / "01_Course.md", f"# Course\n\nSource: {source}\n\nFinished note.\n")
    outside_note = tmp_path / "outside_note.md"
    write(outside_note, f"# External\n\nResource: {resource}\n")
    (collection / "02_External.md").symlink_to(outside_note)

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 1
    assert "UNSAFE_SYMLINK" in result.stdout
    assert "MISSING_PER_LINK_NOTE" in result.stdout


@pytest.mark.parametrize(
    "kind",
    ("leaf_same_inode", "leaf_external", "ancestor", "broken_leaf", "broken_ancestor"),
)
def test_check_web_notes_rejects_symlinked_collection_root_components(
    tmp_path: Path,
    kind: str,
) -> None:
    source = "https://example.com/course"
    real_collection = tmp_path / "real" / "collection"
    if not kind.startswith("broken"):
        write(real_collection / "source_manifest.md", manifest(source))
        write_entry_map(real_collection)
        write(real_collection / "01_Course.md", "# Course\n\nFinished source-specific note.\n")

    if kind in {"leaf_same_inode", "leaf_external"}:
        alias_parent = tmp_path / ("real" if kind == "leaf_same_inode" else "boundary")
        alias_parent.mkdir(parents=True, exist_ok=True)
        root = alias_parent / "collection-alias"
        root.symlink_to(real_collection, target_is_directory=True)
        assert root.stat().st_ino == real_collection.stat().st_ino
    elif kind == "ancestor":
        alias_parent = tmp_path / "parent-alias"
        alias_parent.symlink_to(real_collection.parent, target_is_directory=True)
        root = alias_parent / real_collection.name
        assert root.stat().st_ino == real_collection.stat().st_ino
    elif kind == "broken_leaf":
        root = tmp_path / "broken-collection"
        root.symlink_to(tmp_path / "missing-collection", target_is_directory=True)
    else:
        alias_parent = tmp_path / "broken-parent"
        alias_parent.symlink_to(tmp_path / "missing-parent", target_is_directory=True)
        root = alias_parent / "collection"

    result = run_checker(root, "--source", source)

    assert result.returncode == 1
    assert "UNSAFE_SYMLINK" in result.stdout


@pytest.mark.parametrize(
    "hidden_note",
    [
        "# Hidden\n\n<!--\n{resource}\n-->\n",
        "# Hidden\n\n%%\n{resource}\n%%\n",
        "# Hidden\n\n<!-- outer\n%%\n{resource}\n%%\n-->\n",
        "# Hidden\n\n%% outer\n<!--\n{resource}\n-->\n%%\n",
        "# Hidden\n\n```text\n{resource}\n````\n",
        "# Hidden\n\n~~~text\n{resource}\n~~~~\n",
        "# Hidden\n\n`{resource}`\n",
        "# Hidden\n\n    {resource}\n",
        "# Hidden\n\n> ```text\n> {resource}\n> ```\n",
        "# Hidden\n\n- ```text\n  {resource}\n  ```\n",
    ],
    ids=(
        "html-comment",
        "obsidian-comment",
        "html-outer-nested",
        "obsidian-outer-nested",
        "backtick-fence",
        "tilde-fence",
        "inline-code",
        "indented-code",
        "blockquote-fence",
        "list-fence",
    ),
)
def test_hidden_or_code_url_cannot_satisfy_detail_or_per_link_contract(
    tmp_path: Path,
    hidden_note: str,
) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/readings"
    resource = "https://example.com/paper.pdf"
    write(collection / "source_manifest.md", manifest(source, resource))
    write_entry_map(collection)
    write(collection / "01_Hidden.md", hidden_note.format(resource=resource))

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 1
    assert "MISSING_DETAIL_NOTE" in result.stdout
    assert "MISSING_PER_LINK_NOTE" in result.stdout


def test_visible_url_after_nested_hidden_contexts_satisfies_per_link_contract(
    tmp_path: Path,
) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/readings"
    resource = "https://example.com/paper.pdf"
    write(collection / "source_manifest.md", manifest(source, resource))
    write_entry_map(collection)
    write(
        collection / "01_Visible.md",
        "# Visible\n\n"
        "<!-- hidden copy: {resource} -->\n\n"
        "- example\n"
        "  ```text\n"
        "  {resource}\n"
        "  ```\n\n"
        "Concrete mechanism and limitation.\n\n"
        "Visible source: {resource}\n".format(resource=resource),
    )

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "web_note_issues 0" in result.stdout


def test_per_link_coverage_requires_exact_extracted_url_token(tmp_path: Path) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/readings"
    resource = "https://example.com/paper.pdf"
    write(collection / "source_manifest.md", manifest(source, resource))
    write_entry_map(collection)
    write(
        collection / "01_Course.md",
        f"# Course\n\nSource: {source}\n\nWrong resource: {resource}.backup\n",
    )

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 1
    assert "MISSING_PER_LINK_NOTE" in result.stdout


def test_per_link_url_identity_preserves_reserved_percent_octets(tmp_path: Path) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/readings"
    resource = "https://example.com/a%2Fb?next=a%26b%3Dc"
    write(collection / "source_manifest.md", manifest(source, resource))
    write_entry_map(collection)
    note = collection / "01_Course.md"
    write(note, f"# Course\n\nSource: {source}\n\nDecoded lookalike: https://example.com/a/b?next=a&b=c\n")

    mismatch = run_checker(collection, "--source", source, "--per-link-notes")
    assert mismatch.returncode == 1
    assert "MISSING_PER_LINK_NOTE" in mismatch.stdout

    write(note, f"# Course\n\nSource: {source}\n\nExact resource: https://example.com/a%2fb?next=a%26b%3dc\n")
    match = run_checker(collection, "--source", source, "--per-link-notes")
    assert match.returncode == 0, match.stdout + match.stderr


def test_per_link_url_extraction_handles_visible_table_delimiters(tmp_path: Path) -> None:
    collection = tmp_path / "collection"
    source = "https://example.com/readings"
    resource = "https://example.com/paper.pdf"
    write(collection / "source_manifest.md", manifest(source, resource))
    write_entry_map(collection)
    write(
        collection / "01_Course.md",
        f"# Course\n\nSource: {source}\n\n| resource |\n| --- |\n| {resource} |\n",
    )

    result = run_checker(collection, "--source", source, "--per-link-notes")

    assert result.returncode == 0, result.stdout + result.stderr


def test_per_link_source_url_index_and_cross_citations_are_not_owners(tmp_path: Path) -> None:
    root = tmp_path / "readings"
    source = "https://example.org/list"
    first = "https://example.org/one"
    second = "https://example.org/two%2Fparts?x=a%26b"
    resources = [(url, "ok", "ok", "") for url in (first, second)]
    write(root / "source_manifest.md", manifest(source, resources=resources))
    write_entry_map(root)
    write(root / "07_links.md", f"---\nsource_url: {source}\n---\n\n[One]({first}) and [Two]({second})\n")
    write(root / "01_A.md", f"---\nsource_url: {first}\n---\n\nOne uses a different sample from {second}\n")

    legacy = run_checker(root, "--per-link-notes")
    assert legacy.returncode == 0, legacy.stdout + legacy.stderr
    strict = run_checker(root, "--per-link-source-url")
    assert strict.returncode == 1
    assert strict.stdout.count("MISSING_PER_LINK_NOTE") == 1
    assert "source_url" in strict.stdout and second in strict.stdout

    write(
        root / "02_B.md",
        "\ufeff---\ntags:\n  - reading\nsource_url: 'https://EXAMPLE.org/two%2fparts?x=a%26b'\n---\n\n"
        "Two includes the held-out samples.\n",
    )
    result = run_checker(root, "--source", source, "--per-link-source-url", "--per-link-notes")
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    "metadata",
    [
        "",
        "nested:\n  source_url: https://example.org/b",
        "description: |\n  source_url: https://example.org/b",
        "source_url: https://example.org/b%2F",
        "source_url: https://example.org/b#section",
        "source_url: [https://example.org/b]",
        "source_url: https://example.org/b\nsource_url: https://example.org/b",
        "source_url: https://example.org/b\nbroken: [",
        "source_url: https://[",
        'source_url: "https://example.org/\\nb"',
    ],
)
def test_per_link_source_url_requires_single_top_level_scalar(tmp_path: Path, metadata: str) -> None:
    root = tmp_path / "notes"
    resource = "https://example.org/b"
    write(root / "source_manifest.md", manifest("https://example.org/list", resource))
    write_entry_map(root)
    header = f"---\n{metadata}\n---\n" if metadata else ""
    write(root / "01_A.md", f"{header}Related reading.\nsource_url: {resource}\n")

    result = run_checker(root, "--per-link-source-url")

    assert result.returncode == 1
    assert "MISSING_PER_LINK_NOTE" in result.stdout
    assert "Traceback" not in result.stderr


def test_per_link_source_url_keeps_detail_and_access_requirements(tmp_path: Path) -> None:
    root = tmp_path / "course"
    url = "https://example.org/lesson"
    rows = [(url, "ok", "ok", ""), ("https://example.org/closed", "blocked", "skipped", "")]
    write(root / "source_manifest.md", manifest("https://example.org", resources=rows))
    write_entry_map(root)
    shell = f"\ufeff---\nsource_url: {url}\n---\n\n# Lesson\n\n<!-- Hidden answer -->\n"
    write(root / "01_Lesson.md", shell)
    write(root / "README.md", shell + "File organization.\n")
    missing = run_checker(root, "--per-link-source-url")
    assert missing.returncode == 1
    assert "MISSING_DETAIL_NOTE" in missing.stdout
    assert missing.stdout.count("MISSING_PER_LINK_NOTE") == 1
    assert url in missing.stdout

    write(root / "01_Lesson.md", shell + "The residual has zero mean.\n")
    result = run_checker(root, "--per-link-source-url")
    assert result.returncode == 0, result.stdout + result.stderr


def test_per_link_source_url_reports_absent_learning_rows(tmp_path: Path) -> None:
    root = tmp_path / "readings"
    write(root / "source_manifest.md", manifest("https://example.org/index"))
    write_entry_map(root)
    write(root / "01_Intro.md", "This example covers one element.\n")
    result = run_checker(root, "--per-link-source-url")
    assert result.returncode == 1
    assert "MISSING_LEARNING_RESOURCES" in result.stdout


def test_per_link_source_url_never_falls_back_to_body_matching_without_yaml(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from scripts.check_web_notes import validate_web_notes

    resource = "https://example.org/reading"
    write(tmp_path / "source_manifest.md", manifest("https://example.org", resource))
    write_entry_map(tmp_path)
    write(tmp_path / "01_Paper.md", f"Explanation of {resource}\n")
    monkeypatch.setitem(sys.modules, "yaml", None)

    assert not validate_web_notes(tmp_path, [], per_link_notes=True)
    issues = validate_web_notes(tmp_path, [], per_link_source_url=True)
    assert [issue.kind for issue in issues] == ["missing_dependency"]


@pytest.mark.parametrize("strict", [False, True])
def test_per_link_source_url_reads_each_note_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, strict: bool,
) -> None:
    from scripts.check_web_notes import validate_web_notes

    url = "https://example.org/topic"
    write(tmp_path / "source_manifest.md", manifest("https://example.org", url))
    write_entry_map(tmp_path)
    write(tmp_path / "01_Source.md", f"---\nsource_url: {url}\n---\n\nA worked example.\n")
    original = Path.read_text
    reads: list[str] = []

    def count(path: Path, *args, **kwargs) -> str:
        reads.append(path.name)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", count)
    issues = validate_web_notes(tmp_path, [], per_link_notes=True, per_link_source_url=strict)
    assert not issues
    assert sorted(reads) == ["00_Learning_Map.md", "01_Source.md", "source_manifest.md"]


def write_mixed_course(root: Path, *urls: str) -> None:
    write(
        root / "source_manifest.md",
        manifest("https://example.org/catalog", resources=[(url, "accessible", "ok", "") for url in urls]),
    )
    write(root / "00_Learning_Map.md", "---\nsource_files: []\n---\n\n# Map\n\n[[01_Practice]]\n")


def test_source_files_supports_shared_and_multiple_sources(tmp_path: Path) -> None:
    job = "https://example.org/roles?id=A%26B#hours"
    guide = "https://example.org/guide(v2)"
    write_mixed_course(tmp_path, job, guide)
    note = tmp_path / "01_Practice.md"
    write(
        note,
        f'\ufeff---\nsource_files:\n  - "{job}"\n  - "{guide}"\n---\n\n'
        '核对[到岗时间](<https://EXAMPLE.org/roles?id=A%26B#hours> "quote")。随后看[说明][doc]。\n\n'
        f'[doc]: {guide}\n[unused]: https://example.org/unused\n',
    )
    write(
        tmp_path / "02_Walkthrough.md",
        f"---\nsource_files: ['{guide}']\n---\n\nSee [`guide()`](https://example.org/guide\\(v2\\)).",
    )
    write(tmp_path / "Review.md", "---\nnote_type: review_compact\nsource_files: []\n---\n\nSelf-test.")
    result = run_checker(tmp_path, "--check-source-files", "--source", "https://example.org/catalog")
    assert result.returncode == 0, result.stdout + result.stderr
    # Per-reading ownership is an independent constraint, even in a mixed collection.
    (tmp_path / "02_Walkthrough.md").unlink()
    assert run_checker(tmp_path, "--check-source-files").returncode == 0
    combined = run_checker(tmp_path, "--check-source-files", "--per-link-notes")
    assert "MISSING_PER_LINK_NOTE" in combined.stdout


@pytest.mark.parametrize(
    "hidden",
    [
        "<!-- [old]({url}) -->", "%% [old]({url}) %%", "`[old]({url})`",
        "~~~md\n[old]({url})\n~~~", "> ```md\n> [old]({url})\n> ```",
        "[unused]: {url}", "![cover]({url})", "[{url}](local.md)",
        "[]({url})", "[ ]({url})", "[<!-- no label -->]({url})",
    ],
)
def test_source_files_checks_the_same_note_body(tmp_path: Path, hidden: str) -> None:
    from scripts.check_web_notes import validate_web_notes

    url = "https://example.org/document"
    write_mixed_course(tmp_path, url)
    header = f"---\nsource_files: ['{url}']\n---\n\n"
    write(tmp_path / "01_Practice.md", header + "Take a turn.\n\n" + hidden.format(url=url))
    write(tmp_path / "02_Source.md", header + f"See [the source]({url}).")
    assert not validate_web_notes(tmp_path, [])
    issues = validate_web_notes(tmp_path, [], check_source_files=True)
    assert [(i.kind, i.path.name) for i in issues] == [("missing_body_citation", "01_Practice.md")]


def test_source_files_matches_in_both_directions_and_preserves_url_boundaries(tmp_path: Path) -> None:
    expected = "https://example.org/roles/a%2Fb?year=2#terms"
    other = "https://example.org/roles/a/b?year=2#hours"
    write_mixed_course(tmp_path, expected)
    write(tmp_path / "01_Practice.md", f"---\nsource_files: ['{expected}']\n---\n\nSee [role]({other}).")
    result = run_checker(tmp_path, "--check-source-files")
    assert result.returncode == 1
    assert "MISSING_BODY_CITATION" in result.stdout and expected in result.stdout
    assert "UNDECLARED_BODY_CITATION" in result.stdout and other in result.stdout
    assert "UNCITED_LEARNING_RESOURCE" in result.stdout


@pytest.mark.parametrize(
    "header",
    [
        "", "title: Demo", "source_files: []", "source_files: https://example.org/x",
        "source_files: [7]", "source_files: [null]", "source_files: ['']",
        "source_files: [local.md]", "source_files: ['https:///missing-host']",
        "source_files: ['https://example.org:bad']",
        "source_files: ['https://example.org/a b']", "source_files: ['https://example.org/a%xx']",
        "source_files: ['https://EXAMPLE.org/x', 'https://example.org/%78']",
        "source_files: ['https://example.org/x']\nsource_files: []",
    ],
)
def test_source_files_rejects_invalid_declarations(tmp_path: Path, header: str) -> None:
    from scripts.check_web_notes import validate_web_notes

    url = "https://example.org/x"
    write_mixed_course(tmp_path, url)
    prefix = f"---\n{header}\n---\n\n" if header else ""
    write(tmp_path / "01_Practice.md", prefix + f"See [a role]({url}).")
    issues = validate_web_notes(tmp_path, [], check_source_files=True)
    assert any(i.kind == "invalid_source_files" and i.path.name == "01_Practice.md" for i in issues)


@pytest.mark.parametrize(
    ("access", "status"),
    [("listed", "listed"), ("recorded", "ok"), ("login_required", "http_403"), ("ok", "blocked"), ("ok", "")],
)
def test_source_files_requires_positive_learning_rows(tmp_path: Path, access: str, status: str) -> None:
    from scripts.check_web_notes import validate_web_notes

    job = "https://example.org/role"
    extra = "https://example.org/extra"
    write_mixed_course(tmp_path, job)
    write(tmp_path / "01_Practice.md", f"---\nsource_files: ['{job}']\n---\n\nUse [a role]({job}).")
    # A copy of the resource in Pages cannot establish access.
    rows = [(job, access, status, ""), (extra, "blocked", "skipped", "")]
    write(tmp_path / "source_manifest.md", manifest(job, resources=rows))
    assert any(i.kind == "unverified_note_source" for i in validate_web_notes(tmp_path, [], check_source_files=True))


def test_source_files_conflicting_rows_and_inaccessible_inventory(tmp_path: Path) -> None:
    job = "https://example.org/role"
    write_mixed_course(tmp_path, job)
    write(tmp_path / "01_Practice.md", f"---\nsource_files: ['{job}']\n---\n\nCompare [a role]({job}).")
    rows = [(job, "ok", "ok", ""), ("https://example.org/old", "skipped", "blocked", "closed")]
    write(tmp_path / "source_manifest.md", manifest(job, resources=rows))
    assert run_checker(tmp_path, "--check-source-files").returncode == 0
    rows += [("https://EXAMPLE.org/role", "blocked", "http_403", "")]
    for order in (rows, rows[::-1]):
        write(tmp_path / "source_manifest.md", manifest(job, resources=order))
        result = run_checker(tmp_path, "--check-source-files")
        assert result.returncode == 1
        assert "CONFLICTING_RESOURCE_ROWS" in result.stdout


def test_source_files_requires_a_real_lesson_and_yaml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from scripts.check_web_notes import validate_web_notes

    url = "https://example.org/role"
    write_mixed_course(tmp_path, url)
    link = f"---\nsource_files: ['{url}']\n---\n\nSee [role]({url})."
    write(tmp_path / "00_Learning_Map.md", link)
    write(tmp_path / "README.md", link)
    write(tmp_path / "01_Practice.md", "---\nsource_files: []\nnote_type: review_compact\n---\n\nRecall.")
    assert any(i.kind == "uncited_learning_resource" for i in validate_web_notes(tmp_path, [], check_source_files=True))
    write(tmp_path / "source_manifest.md", manifest(url))
    assert any(i.kind == "missing_learning_resources" for i in validate_web_notes(tmp_path, [], check_source_files=True))
    write_mixed_course(tmp_path, url)
    monkeypatch.setitem(sys.modules, "yaml", None)
    issues = validate_web_notes(tmp_path, [], check_source_files=True)
    assert [i.kind for i in issues] == ["missing_dependency"]


def test_source_files_invalid_destinations_are_reported_without_echoing_secrets(tmp_path: Path) -> None:
    from scripts.check_web_notes import validate_web_notes

    url = "https://example.org/x"
    write_mixed_course(tmp_path, url)
    header = f"---\nsource_files: ['{url}']\n---\n\n"
    write(tmp_path / "01_Practice.md", header + "Check [this](https://user:synthetic@example.org/x).")
    issues = validate_web_notes(tmp_path, [], check_source_files=True)
    assert any(i.kind == "invalid_body_citation" for i in issues)
    assert all("synthetic" not in i.message for i in issues)


def test_source_files_rejects_inventory_without_confirmed_access(tmp_path: Path) -> None:
    from scripts.check_web_notes import validate_web_notes

    url = "https://example.org/x"
    write_mixed_course(tmp_path, url)
    write(tmp_path / "01_Practice.md", f"---\nsource_files: ['{url}']\n---\n\nSee [source]({url}).")
    resources = [(url, "ok", "ok", ""), ("https://example.org/y", "listed", "listed", "")]
    write(tmp_path / "source_manifest.md", manifest(url, resources=resources))
    issues = validate_web_notes(tmp_path, [], check_source_files=True)
    assert [i.kind for i in issues] == ["unverified_web_resource"]
