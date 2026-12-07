from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from scripts import export_notes


ROOT = Path(__file__).resolve().parents[1]


def write(root: Path, path: str, content: str | bytes) -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)


def symlink(link: Path, target: Path, *, directory: bool = False) -> None:
    try:
        link.symlink_to(target, target_is_directory=directory)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"this platform does not allow symlink fixtures: {exc}")


def run(source: Path, output: Path, *args: str) -> tuple[subprocess.CompletedProcess[str], dict]:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/export_notes.py"), str(source), "--output", str(output), *args],
        capture_output=True, text=True, encoding="utf-8", timeout=30,
    )
    assert result.stdout, result.stderr
    return result, json.loads(result.stdout)


def snapshot(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in root.rglob("*") if p.is_file() and not p.is_symlink()}


def codes(report: dict) -> set[str]:
    return {item["code"] for item in report["diagnostics"]}


def test_exports_chinese_nested_links_images_and_only_referenced_assets(tmp_path: Path) -> None:
    source, output = tmp_path / "学习", tmp_path / "export"
    write(source, "课程/首页.md", "# 首页\n\n[[../定义/卷积 运算|卷积]]\n![[图 片.png]]\n")
    write(source, "定义/卷积 运算.md", "# 卷积运算\n\n$y = wx$\n")
    write(source, "附件/图 片.png", b"image data")
    write(source, "附件/unreferenced.png", b"do not copy")
    write(source, ".obsidian/workspace.json", b"private state")
    before = snapshot(source)
    result, report = run(source, output)
    assert result.returncode == 0, result.stderr
    assert report["status"] == "ready"
    assert report["applied"] is True
    actual = (output / "课程/首页.md").read_text(encoding="utf-8")
    assert "[卷积](../%E5%AE%9A%E4%B9%89/%E5%8D%B7%E7%A7%AF%20%E8%BF%90%E7%AE%97.md)" in actual
    assert "![图 片.png](../%E9%99%84%E4%BB%B6/%E5%9B%BE%20%E7%89%87.png)" in actual
    assert (output / "附件/图 片.png").read_bytes() == b"image data"
    assert not (output / "附件/unreferenced.png").exists()
    assert not (output / ".obsidian").exists()
    assert snapshot(source) == before
    assert json.loads((output / "export-report.json").read_text(encoding="utf-8")) == report


def test_dry_run_and_strict_do_not_create_output_or_parents(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "new/parent/export"
    write(source, "a.md", "[[missing]]\n")
    before = snapshot(tmp_path)
    result, report = run(source, output, "--dry-run")
    assert result.returncode == 0
    assert report["status"] == "needs-review" and not report["applied"]
    assert not output.parent.parent.exists()
    assert snapshot(tmp_path) == before
    result, strict_report = run(source, output, "--strict")
    assert result.returncode == 2
    assert strict_report == report
    assert not output.parent.parent.exists()


@pytest.mark.parametrize("mode", ["same", "nested", "ancestor", "existing", "symlink-parent"])
def test_invalid_output_paths_make_no_changes(tmp_path: Path, mode: str) -> None:
    source = tmp_path / "source"
    write(source, "a.md", "# A\n")
    if mode == "same":
        output = source
    elif mode == "nested":
        output = source / "export"
    elif mode == "ancestor":
        output = tmp_path
    elif mode == "existing":
        output = tmp_path / "existing"
        output.mkdir()
    else:
        symlink(tmp_path / "alias", source, directory=True)
        output = tmp_path / "alias/out"
    before = snapshot(tmp_path)
    result, report = run(source, output)
    assert result.returncode == 1
    assert report["status"] == "error" and report["applied"] is False
    assert snapshot(tmp_path) == before


def test_existing_empty_directory_is_not_overwritten_during_publication(tmp_path: Path) -> None:
    output = tmp_path / "existing"
    output.mkdir()
    with pytest.raises(FileExistsError):
        export_notes._publish(output, {"a.md": b"data"}, {"applied": False})
    assert list(output.iterdir()) == []


def test_code_comments_frontmatter_math_and_escaped_examples_are_byte_preserved(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    text = (
        "\ufeff---\r\nexample: '[[not a link]]'\r\n---\r\n\r\n"
        "`[[code]]` and ``sample ` [[code two]] ``\r\n"
        "<!-- [[html comment]] --> %% [[obsidian comment]] %%\r\n"
        "$A[[i]]$ and \\(B[[j]]\\)\r\n\r\n"
        "$$\r\nC[[k]]\r\n$$\r\n\\[D[[m]]\\]\r\n"
        "\\[[escaped]]\r\n\r\n"
        "````markdown\r\n```dataview\r\n[[fence]]\r\n```\r\n````\r\n\r\n"
        "    [[indented code]]\r\n\r\n[[target]]\r\n"
    )
    write(source, "a.md", text)
    write(source, "target.md", "# Target\n")
    result, report = run(source, output, "--strict")
    assert result.returncode == 0, report
    assert (output / "a.md").read_bytes() == text.replace("[[target]]", "[target](target.md)").encode("utf-8")


def test_list_and_quote_fences_are_ignored_but_normal_list_links_export(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    text = "> ```python\n> [[fake]]\n> ```\n\n- ```python\n  [[fake2]]\n  ```\n- [[real]]\n"
    write(source, "a.md", text)
    write(source, "real.md", "Real\n")
    result, report = run(source, output, "--strict")
    assert result.returncode == 0, report
    assert (output / "a.md").read_text(encoding="utf-8") == text.replace("[[real]]", "[real](real.md)")


def test_ambiguous_and_missing_wiki_targets_are_reported_not_chosen(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", "[[Same]]\n[[Missing]]\n")
    write(source, "one/Same.md", "one\n")
    write(source, "two/Same.md", "two\n")
    result, report = run(source, output)
    assert result.returncode == 0
    assert report["status"] == "needs-review"
    assert codes(report) == {"ambiguous-link", "missing-link"}
    ambiguity = next(item for item in report["diagnostics"] if item["code"] == "ambiguous-link")
    assert ambiguity["candidates"] == ["one/Same.md", "two/Same.md"]
    assert (output / "a.md").read_text(encoding="utf-8") == "[[Same]]\n[[Missing]]\n"


def test_markdown_links_and_reference_images_preserve_titles_and_copy_assets(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "notes/a.md", (
        '[doc](../b.md "Title")\n![inline](<../assets/图 1.png> "Figure 1")\n'
        '![diagram][ref]\n![shortcut]\n[download][]\n\n'
        '[ref]: <../assets/ref image.png> "Reference title"\n'
        '[shortcut]: ../assets/shortcut.png\n'
        '[download]: ../assets/file.pdf "PDF title"\n'
        '[unused]: ../assets/private.pdf\n'
    ))
    write(source, "b.md", "# B\n")
    for asset in ("图 1.png", "ref image.png", "shortcut.png", "file.pdf", "private.pdf"):
        write(source, "assets/" + asset, asset)
    result, report = run(source, output, "--strict")
    assert result.returncode == 0, report
    assert report["counts"]["assets"] == 4
    actual = (output / "notes/a.md").read_text(encoding="utf-8")
    assert '[doc](../b.md "Title")' in actual
    assert '![inline](../assets/%E5%9B%BE%201.png "Figure 1")' in actual
    assert '[ref]: ../assets/ref%20image.png "Reference title"' in actual
    assert '[download]: ../assets/file.pdf "PDF title"' in actual
    assert not (output / "assets/private.pdf").exists()


def test_traversal_file_uris_hidden_paths_and_symlinks_never_copy_outside_data(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(tmp_path, "private.txt", "secret")
    write(source, "a.md", '[escape](../private.txt)\n[uri](file:///private.txt)\n![[alias.txt]]\n[hidden](.env)\n')
    write(source, ".env", "secret token")
    symlink(source / "alias.txt", tmp_path / "private.txt")
    symlink(source / "outside", tmp_path, directory=True)
    result, report = run(source, output)
    assert result.returncode == 0
    assert {"outside-source", "symlink-skipped", "missing-link"} <= codes(report)
    assert report["counts"]["assets"] == 0
    assert not (output / "alias.txt").exists()
    assert not (output / "outside").exists()
    assert not (output / ".env").exists()
    assert "secret" not in json.dumps(report)


@pytest.mark.parametrize("paths", [("Note.md", "note.md"), ("Topic/a.md", "topic/b.md"), ("café/a.md", "cafe\u0301/b.md")])
def test_case_and_unicode_collisions_fail_before_writes(tmp_path: Path, paths: tuple[str, str]) -> None:
    source, output = tmp_path / "source", tmp_path / "new/export"
    for path in paths:
        write(source, path, "# Content\n")
    actual = {path.relative_to(source).as_posix() for path in source.rglob("*.md")}
    if not set(paths) <= actual:
        pytest.skip("this filesystem normalizes or case-folds the collision fixture")
    result, report = run(source, output)
    assert result.returncode == 1
    assert "collide" in report["error"]
    assert not output.parent.exists()


def test_notion_drops_anchor_with_explicit_diagnostic_and_preserves_formula_source(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", "[[b#Heading]]\n[Heading](b.md#heading)\n$y = wx$\n")
    write(source, "b.md", "# Heading\n")
    result, report = run(source, output, "--profile", "notion")
    assert result.returncode == 0
    assert report["profile"] == "notion-import"
    assert "notion-anchor-downgraded" in codes(report)
    assert "notion-rich-content" in codes(report)
    assert (output / "a.md").read_text(encoding="utf-8") == "[b#Heading](b.md)\n[Heading](b.md)\n$y = wx$\n"
    assert "no application import" in report["verification"]


def test_github_heading_conversion_uses_real_heading_and_preserves_unresolved(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", "[[b#My `code` Heading|section]]\n[[b#missing]]\n")
    write(source, "b.md", "# My `code` Heading\n")
    result, report = run(source, output, "--profile", "github")
    assert result.returncode == 0
    assert "[section](b.md#my-code-heading)" in (output / "a.md").read_text(encoding="utf-8")
    assert "[[b#missing]]" in (output / "a.md").read_text(encoding="utf-8")
    assert codes(report) == {"unresolved-heading"}


def test_transclusions_and_block_refs_become_page_links_with_diagnostics(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", "![[b]]\n[[b#^paragraph|block]]\n![[manual.pdf]]\n")
    write(source, "b.md", "Text ^paragraph\n")
    write(source, "manual.pdf", b"pdf")
    result, report = run(source, output)
    assert result.returncode == 0
    assert {"note-transclusion-downgraded", "block-reference-downgraded", "attachment-embed-downgraded", "obsidian-block-id"} <= codes(report)
    assert (output / "a.md").read_text(encoding="utf-8") == "[b](b.md)\n[block](b.md)\n[manual.pdf](manual.pdf)\n"


@pytest.mark.parametrize("profile", ["obsidian", "logseq-file", "logseq"])
def test_native_profiles_preserve_properties_uuid_and_structure(tmp_path: Path, profile: str) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    text = "title:: Topic\ntags:: class\n\n- Parent [[Other]]\n  id:: 11111111-1111-4111-8111-111111111111\n  - Child ((11111111-1111-4111-8111-111111111111))\n  - [label]([[Other]])\n  - ![image](../assets/photo.png)\n"
    write(source, "pages/Topic.md", text)
    write(source, "pages/Other.md", "- Other\n")
    write(source, "assets/photo.png", b"image")
    result, report = run(source, output, "--profile", profile, "--strict")
    assert result.returncode == 0, report
    assert (output / "pages/Topic.md").read_text(encoding="utf-8") == text
    assert (output / "assets/photo.png").read_bytes() == b"image"


def test_db_mirror_is_explicitly_unsupported_and_not_rewritten(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    text = "id:: 11111111-1111-4111-8111-111111111111\n* owner:: [[Alice]]\n- Page [[Other]]\n"
    write(source, "mirror.md", text)
    result, report = run(source, output, "--profile", "logseq-file")
    assert result.returncode == 0
    assert codes(report) == {"logseq-db-mirror-unsupported"}
    assert (output / "mirror.md").read_text(encoding="utf-8") == text


def test_dataview_and_callout_are_preserved_and_reported(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    text = "> [!note] Important\n> Content\n\n```dataview\nTABLE file.name FROM \"course\"\n```\n"
    write(source, "a.md", text)
    result, report = run(source, output)
    assert result.returncode == 0
    assert codes(report) == {"obsidian-callout", "dynamic-query"}
    assert (output / "a.md").read_text(encoding="utf-8") == text


def test_limits_are_enforced_before_output_exists(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "source"
    write(source, "a.md", "too much data")
    monkeypatch.setattr(export_notes, "MAX_NOTE_BYTES", 4)
    with pytest.raises(ValueError, match="byte limit"):
        export_notes.Exporter(source, "markdown").build()


def test_reports_are_deterministic_and_missing_reference_assets_reported(tmp_path: Path) -> None:
    source = tmp_path / "source"
    write(source, "a.md", "![pic][ref]\n\n[ref]: missing.png \"title\"\n")
    first, report1 = run(source, tmp_path / "one", "--dry-run")
    second, report2 = run(source, tmp_path / "two", "--dry-run")
    assert first.returncode == second.returncode == 0
    assert report1 == report2
    assert codes(report1) == {"missing-link"}


def test_directory_scan_errors_fail_instead_of_silently_omitting_notes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "source"
    write(source, "a.md", "# A\n")

    def failed_walk(_root: Path, **kwargs: object) -> list:
        kwargs["onerror"](PermissionError("unreadable notes directory"))
        return []

    monkeypatch.setattr(export_notes.os, "walk", failed_walk)
    with pytest.raises(PermissionError, match="unreadable"):
        export_notes.Exporter(source, "markdown").build()


def test_logseq_embeds_and_uuid_references_are_preserved_and_reported(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    text = "- {{embed [[Other]]}}\n- ((11111111-1111-4111-8111-111111111111))\n"
    write(source, "a.md", text)
    write(source, "Other.md", "- Content\n")
    result, report = run(source, output)
    assert result.returncode == 0
    assert codes(report) == {"logseq-block-or-embed"}
    assert (output / "a.md").read_text(encoding="utf-8") == text


def test_standalone_copied_skill_script_uses_only_coshipped_modules(tmp_path: Path) -> None:
    import shutil

    installed = tmp_path / "installed/scripts"
    installed.mkdir(parents=True)
    for path in ("scripts/export_notes.py", "scripts/check_obsidian_links.py", "scripts/shared/markdown_links.py", "scripts/shared/safe_io.py"):
        shutil.copy2(ROOT / path, installed / Path(path).name)
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", "# A\n")
    result = subprocess.run([sys.executable, str(installed / "export_notes.py"), str(source), "--output", str(output), "--strict"],
                            cwd=tmp_path, text=True, capture_output=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["applied"] is True


@pytest.mark.parametrize("profile", ["markdown", "github"])
def test_existing_markdown_heading_fragments_are_normalized_and_validated(tmp_path: Path, profile: str) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", "# Local Heading\n\n[Heading](b.md#My%20Heading)\n[local](#Local%20Heading)\n[external](https://example.com/doc#My%20Heading)\n")
    write(source, "b.md", "# My Heading\n")
    result, report = run(source, output, "--profile", profile, "--strict")
    assert result.returncode == 0, report
    assert report["status"] == "ready"
    assert (output / "a.md").read_text(encoding="utf-8") == (
        "# Local Heading\n\n[Heading](b.md#my-heading)\n[local](a.md#local-heading)\n"
        "[external](https://example.com/doc#My%20Heading)\n"
    )


def test_missing_markdown_heading_refuses_strict_publication(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", "# Local\n\n[missing](b.md#absent)\n[same page](#absent)\n")
    write(source, "b.md", "# Existing\n")
    result, report = run(source, output, "--profile", "github", "--strict")
    assert result.returncode == 2
    assert codes(report) == {"unresolved-heading"}
    assert len(report["diagnostics"]) == 2
    assert not output.exists()


@pytest.mark.parametrize("profile", export_notes.PROFILES)
def test_html_image_assets_are_included_and_dimensions_preserved(tmp_path: Path, profile: str) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    text = '<img src="assets/figure.png" width="300">\n'
    write(source, "a.md", text)
    write(source, "assets/figure.png", b"figure")
    result, report = run(source, output, "--profile", profile, "--strict")
    assert result.returncode == 0, report
    assert report["counts"]["assets"] == 1
    assert (output / "assets/figure.png").read_bytes() == b"figure"
    assert (output / "a.md").read_text(encoding="utf-8") == text


def test_html_image_paths_are_encoded_but_html_examples_and_comments_are_ignored(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    text = (
        '<img src="assets/图 &amp; 片.png" width="300">\n'
        '`<img src="assets/inline.png">`\n\n'
        '```html\n<img src="assets/code.png">\n```\n'
        '<!-- <img src="assets/comment.png"> -->\n'
        '%% <img src="assets/comment2.png"> %%\n'
    )
    write(source, "a.md", text)
    for name in ("图 & 片.png", "inline.png", "code.png", "comment.png", "comment2.png"):
        write(source, "assets/" + name, name)
    result, report = run(source, output, "--strict")
    assert result.returncode == 0, report
    assert report["counts"]["assets"] == 1
    assert (output / "a.md").read_text(encoding="utf-8") == text.replace("assets/图 &amp; 片.png", "assets/%E5%9B%BE%20%26%20%E7%89%87.png")
    assert not (output / "assets/code.png").exists()


def test_html_unhandled_local_resources_and_unsafe_paths_block_strict_export(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    text = '<img src="../private.png">\n<video poster="assets/poster.png"></video>\n<img srcset="assets/a.png 1x, assets/b.png 2x">\n'
    write(source, "a.md", text)
    write(tmp_path, "private.png", b"private")
    write(source, "assets/poster.png", b"poster")
    result, report = run(source, output, "--strict")
    assert result.returncode == 2
    assert codes(report) == {"outside-source", "html-resource-unhandled"}
    assert not output.exists()


def test_heading_slugs_use_rendered_emphasis_links_code_and_literal_underscores(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", "[intro](b.md#Introduction)\n[[b#Bold Italic Strike|combined]]\n[[b#Link code_value|inline]]\n[snake](b.md#snake_case)\n")
    write(source, "b.md", "# _Introduction_\n\n# **Bold** *Italic* ~~Strike~~\n\n# [Link](https://example.com) `code_value`\n\n# snake_case\n")
    result, report = run(source, output, "--profile", "github", "--strict")
    assert result.returncode == 0, report
    assert (output / "a.md").read_text(encoding="utf-8") == (
        "[intro](b.md#introduction)\n[combined](b.md#bold-italic-strike)\n"
        "[inline](b.md#link-code_value)\n[snake](b.md#snake_case)\n"
    )


def test_heading_slug_collisions_are_globally_unique(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", "[first](b.md#a)\n[second](b.md#a-1)\n[third](b.md#a-1-1)\n[[b#a-1|named heading]]\n")
    write(source, "b.md", "# a\n\n# a\n\n# a-1\n")
    result, report = run(source, output, "--profile", "github", "--strict")
    assert result.returncode == 0, report
    assert (output / "a.md").read_text(encoding="utf-8").endswith("[named heading](b.md#a-1-1)\n")


def test_unknown_heading_markup_is_reported_instead_of_claiming_a_valid_anchor(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", "[label](b.md#label)\n")
    write(source, "b.md", "# [label][reference]\n\n[reference]: https://example.com\n")
    result, report = run(source, output, "--profile", "github", "--strict")
    assert result.returncode == 2
    assert {"unsupported-heading-markup", "unresolved-heading"} <= codes(report)
    assert not output.exists()


@pytest.mark.parametrize("image", ["![pic][p]", "![p][]", "![p]"])
@pytest.mark.parametrize("outer", ["({destination})", "[destination]"])
def test_reference_images_inside_link_labels_copy_only_used_assets(tmp_path: Path, image: str, outer: str) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    suffix = outer.format(destination="b.md")
    text = f"[{image}]{suffix}\n\n[p]: assets/x.png\n[unused]: assets/private.png\n[destination]: b.md\n"
    write(source, "a.md", text)
    write(source, "b.md", "# B\n")
    write(source, "assets/x.png", b"image")
    write(source, "assets/private.png", b"not referenced")
    result, report = run(source, output, "--strict")
    assert result.returncode == 0, report
    assert report["counts"]["assets"] == 1
    assert (output / "assets/x.png").read_bytes() == b"image"
    assert not (output / "assets/private.png").exists()


def test_inline_image_does_not_activate_an_unused_same_named_reference(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", "[![p](assets/x.png)](b.md)\n\n[p]: assets/private.png\n")
    write(source, "b.md", "# B\n")
    write(source, "assets/x.png", b"image")
    write(source, "assets/private.png", b"not referenced")
    result, report = run(source, output, "--strict")
    assert result.returncode == 0, report
    assert report["counts"]["assets"] == 1
    assert not (output / "assets/private.png").exists()


@pytest.mark.parametrize("profile", export_notes.PROFILES)
@pytest.mark.parametrize("text", ["![pic](<assets/x.png>)\n", "![pic][p]\n\n[p]: <assets/x.png>\n"])
def test_angled_markdown_destinations_are_not_misclassified_as_html(tmp_path: Path, profile: str, text: str) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", text)
    write(source, "assets/x.png", b"image")
    result, report = run(source, output, "--profile", profile, "--strict")
    assert result.returncode == 0, report
    assert report["counts"]["assets"] == 1
    assert (output / "assets/x.png").read_bytes() == b"image"
    expected = text if profile in ("obsidian", "logseq-file") else text.replace("<assets/x.png>", "assets/x.png")
    assert (output / "a.md").read_text(encoding="utf-8") == expected


def test_angled_markdown_heading_destinations_still_normalize(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", "[Heading](<b.md#My%20Heading>)\n[heading][h]\n\n[h]: <b.md#My%20Heading>\n")
    write(source, "b.md", "# My Heading\n")
    result, report = run(source, output, "--profile", "github", "--strict")
    assert result.returncode == 0, report
    assert (output / "a.md").read_text(encoding="utf-8") == "[Heading](b.md#my-heading)\n[heading][h]\n\n[h]: b.md#my-heading\n"


def test_explicit_html_id_and_named_anchors_remain_valid(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", '[section](#manual)\n[case](#ManualCase)\n[legacy](#legacy)\n\n<a id="manual"></a>\n<div id="ManualCase"></div>\n<a name="legacy"></a>\n\nText\n')
    result, report = run(source, output, "--profile", "github", "--strict")
    assert result.returncode == 0, report
    actual = (output / "a.md").read_text(encoding="utf-8")
    assert "[section](a.md#manual)" in actual
    assert "[case](a.md#ManualCase)" in actual
    assert "[legacy](a.md#legacy)" in actual


def test_html_anchor_examples_and_href_are_not_treated_as_identities(tmp_path: Path) -> None:
    source, output = tmp_path / "source", tmp_path / "export"
    write(source, "a.md", '[code](#code)\n[inline](#inline)\n[href](#href)\n\n```html\n<a id="code"></a>\n```\n`<a id="inline"></a>`\n<a href="https://example.com/#href">link</a>\n')
    result, report = run(source, output, "--profile", "github", "--strict")
    assert result.returncode == 2
    assert codes(report) == {"unresolved-heading"}
    assert {issue["target"] for issue in report["diagnostics"]} == {"code", "inline", "href"}
    assert not output.exists()
