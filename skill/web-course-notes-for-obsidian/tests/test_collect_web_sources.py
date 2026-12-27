from __future__ import annotations

from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from urllib.error import HTTPError

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import collect_web_sources  # noqa: E402
from scripts.collect_web_sources import (  # noqa: E402
    LinkRecord,
    PageRecord,
    SourceTooLargeError,
    build_manifest,
    classify_url,
    collect_page,
    collect_sources,
    normalize_url,
)


def test_classify_url_detects_learning_resource_types():
    assert classify_url("https://example.com/watch/lecture-01") == "video"
    assert classify_url("https://example.com/slides/week1.pptx") == "slides"
    assert classify_url("https://example.com/readings/book.pdf", "book pdf") == "book_pdf"
    assert classify_url("https://example.com/captions/lecture.vtt") == "transcript"
    assert classify_url("https://example.com/book/chapter-1") == "book_or_chapter"


def test_collect_sources_from_local_html_fixture():
    fixture = ROOT / "examples" / "sample-web-course" / "index.html"
    pages = collect_sources([str(fixture)])

    assert len(pages) == 1
    page = pages[0]
    assert page.original_source == str(fixture)
    assert page.canonical_url == "https://example.edu/ml-mini-course/"
    assert page.access_status == "ok"
    assert page.error == ""
    assert page.title == "Machine Learning Mini Course"
    assert page.kind == "course_page"
    assert page.description.startswith("A small course index")

    kinds = {link.kind for link in page.links}
    assert {"video", "slides", "transcript", "book_or_chapter"}.issubset(kinds)
    chapter = next(link for link in page.links if link.title == "Chapter 01 Reading")
    assert chapter.url == normalize_url((fixture.parent / "readings/chapter-01.html").as_uri())
    assert chapter.source == page.canonical_url

    manifest = build_manifest(pages)
    assert "# Source Manifest" in manifest
    assert "| Kind | Title | Original Source | URL | Access | Status | Error | Description |" in manifest
    assert "| Kind | Title | URL | Access | Status | Error | Source Page |" in manifest
    assert "| course_page | Machine Learning Mini Course |" in manifest
    assert "Lecture 01 Video" in manifest
    assert "Lecture 01 Slides" in manifest
    assert "Book Chapter 02" in manifest


def test_collect_sources_accepts_direct_pdf_url_without_reading_binary(monkeypatch):
    def fail_read(*args, **kwargs):
        pytest.fail("direct PDF URL should not be parsed as HTML")

    monkeypatch.setattr(collect_web_sources, "read_source_with_metadata", fail_read)

    pages = collect_sources(["https://example.com/papers/Zhu_From_Noise_Modeling_CVPR_2016_paper.pdf"])

    assert len(pages) == 1
    page = pages[0]
    assert page.kind == "pdf"
    assert page.access_status == "recorded"
    assert page.error == ""
    assert page.title == "Zhu From Noise Modeling CVPR 2016 paper"

    manifest = build_manifest(pages)
    assert "| pdf | Zhu From Noise Modeling CVPR 2016 paper | https://example.com/papers/Zhu_From_Noise_Modeling_CVPR_2016_paper.pdf |" in manifest
    assert "| pdf | Zhu From Noise Modeling CVPR 2016 paper | https://example.com/papers/Zhu_From_Noise_Modeling_CVPR_2016_paper.pdf | recorded | recorded |  | https://example.com/papers/Zhu_From_Noise_Modeling_CVPR_2016_paper.pdf |" in manifest


@pytest.mark.parametrize(
    ("suffix", "kind"),
    [
        ("doc", "document"), ("DOCX", "document"), ("docm", "document"), ("odt", "document"),
        ("xls", "spreadsheet"), ("XLSX", "spreadsheet"), ("xlsb", "spreadsheet"),
        ("xlsm", "spreadsheet"), ("ods", "spreadsheet"), ("pptm", "slides"),
    ],
)
def test_office_attachment_is_recorded_without_html_fetch(monkeypatch, suffix: str, kind: str):
    def fail_read(*args, **kwargs):
        pytest.fail("direct attachments must not be fetched as HTML")

    monkeypatch.setattr(collect_web_sources, "read_source_with_metadata", fail_read)
    url = f"https://example.org/files/annual%2E{suffix}?version=2#part"
    page = collect_page(url)
    assert page.kind == kind
    assert page.access_status == page.access_class == "recorded"
    assert page.http_status is None and not page.links
    assert page.original_source == url and page.url == normalize_url(url)
    learning = build_manifest([page]).split("## Learning Resources")[1].split("## Provenance Helpers")[0]
    assert f"| {kind} | annual | {page.url} | recorded | recorded |" in learning


def test_office_links_survive_unlabelled_and_ambiguous_catalog_entries(tmp_path: Path):
    catalog = tmp_path / "catalog.html"
    catalog.write_text(
        '<title>Notices</title><a href="rules.docx"></a>'
        '<a href="https://example.org/api/funds.xlsx?v=2">API endpoint</a>'
        '<a href="https://example.org/slides/scope.ODT">Transcript</a>'
        '<a href="table.xls.html?src=sheet.xlsx">Introduction</a>',
        encoding="utf-8",
    )
    page = collect_page(str(catalog))
    assert [link.kind for link in page.links] == ["document", "spreadsheet", "document", "web_page"]
    assert not any(link.provenance_only for link in page.links)
    assert page.links[0].url == (tmp_path / "rules.docx").as_uri()
    resources = build_manifest([page]).split("## Learning Resources")[1].split("## Provenance Helpers")[0]
    assert resources.count("| listed | listed |") == 4


def test_local_office_attachment_is_never_parsed_as_markup(tmp_path: Path):
    source = tmp_path / "附表.xlsx"
    source.write_bytes(b"PK\x03\x04<title>Page</title><a href='ghost'>Ghost</a>")
    page = collect_page(str(source), max_bytes=4)
    assert (page.title, page.kind, page.access_status, page.links) == ("附表", "spreadsheet", "recorded", ())
    missing = collect_web_sources.collect_source(str(tmp_path / "missing.doc"))
    assert (missing.kind, missing.access_status) == ("document", "inaccessible")


def test_collect_sources_preserves_inaccessible_source_in_manifest(tmp_path: Path):
    missing = tmp_path / "missing-course.html"

    pages = collect_sources([str(missing)])

    assert len(pages) == 1
    page = pages[0]
    assert page.original_source == str(missing)
    assert page.kind == "course_page"
    assert page.access_status == "inaccessible"
    assert page.error
    assert page.links == ()

    manifest = build_manifest(pages)
    assert "inaccessible" in manifest
    assert "missing-course.html" in manifest
    assert "Source could not be read" in manifest


def test_collect_page_accepts_file_uri_with_spaces(tmp_path: Path):
    html_path = tmp_path / "course index.html"
    html_path.write_text(
        "<!doctype html><title>Course With Spaces</title><a href='week 1.pptx'>Week 1</a>",
        encoding="utf-8",
    )

    page = collect_page(html_path.as_uri())

    assert page.title == "Course With Spaces"
    assert page.links[0].kind == "slides"
    assert "week%201.pptx" in page.links[0].url


@pytest.mark.parametrize("kind", ["leaf", "ancestor", "broken"])
def test_collect_sources_rejects_symlinked_local_inputs(tmp_path: Path, kind: str):
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "course.html"
    target.write_text("<!doctype html><title>Outside Course</title>", encoding="utf-8")
    if kind == "leaf":
        source = tmp_path / "course-link.html"
        source.symlink_to(target)
    elif kind == "ancestor":
        alias = tmp_path / "outside-link"
        alias.symlink_to(outside, target_is_directory=True)
        source = alias / "course.html"
    else:
        source = tmp_path / "broken.html"
        source.symlink_to(tmp_path / "missing.html")

    page = collect_sources([str(source)])[0]

    assert page.access_status == "inaccessible"
    assert page.access_class == "filesystem_error"
    assert "symlink" in page.error.lower() or "does not exist" in page.error.lower()
    assert page.title != "Outside Course"


def test_collect_page_skips_same_document_navigation_and_non_web_schemes(tmp_path: Path):
    html_path = tmp_path / "course.html"
    html_path.write_text(
        "<!doctype html><title>Course</title>"
        "<a href='#toc'>Contents</a>"
        "<a href='course.html#details'>Details</a>"
        "<a href='mailto:teacher@example.com'>Email</a>"
        "<a href='javascript:void(0)'>Open menu</a>"
        "<a href='paper.pdf'>Paper PDF</a>",
        encoding="utf-8",
    )

    page = collect_page(html_path.as_uri())

    assert [(link.kind, link.title) for link in page.links] == [("pdf", "Paper PDF")]


def test_collect_page_records_final_url_and_login_required_state(monkeypatch):
    monkeypatch.setattr(
        collect_web_sources,
        "read_source_with_metadata",
        lambda source_url, timeout=15.0, **kwargs: (
            "<title>Login</title><form><input type='password'></form>",
            "https://example.com/final-login",
            200,
        ),
    )

    page = collect_page("https://example.com/start")

    assert page.final_url == "https://example.com/final-login"
    assert page.http_status == 200
    assert page.access_status == "login_required"
    assert page.access_class == "login_required"
    assert "final-login" in build_manifest([page])


def test_collect_source_classifies_http_errors_without_collapsing_to_inaccessible(monkeypatch):
    def raise_404(source_url: str, timeout: float = 15.0, **kwargs):
        raise HTTPError(source_url, 404, "Not Found", hdrs=None, fp=None)

    monkeypatch.setattr(collect_web_sources, "collect_page", raise_404)

    page = collect_web_sources.collect_source("https://example.com/missing-course")

    assert page.access_status == "http_404"
    assert page.access_class == "http_error"
    assert page.http_status == 404
    assert page.error


def test_normalize_url_preserves_windows_file_drive_colon():
    assert normalize_url("file:///C:/Users/Test/course index.html") == "file:///C:/Users/Test/course%20index.html"


def test_normalize_url_preserves_percent_encoded_reserved_octets():
    value = "HTTPS://EXAMPLE.COM/a%2fb?next=a%26b%3dc&plain=x=y"

    assert normalize_url(value) == "https://example.com/a%2Fb?next=a%26b%3Dc&plain=x=y"


class FakeResponse:
    def __init__(self, chunks: list[bytes], headers: dict[str, str] | None = None) -> None:
        self.chunks = list(chunks)
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self, size: int) -> bytes:
        return self.chunks.pop(0) if self.chunks else b""

    def geturl(self) -> str:
        return "https://example.com/final"

    def getcode(self) -> int:
        return 200


def test_read_source_rejects_oversized_content_length_before_body_read(monkeypatch):
    response = FakeResponse([b"should not be read"], {"content-length": "11"})
    monkeypatch.setattr(collect_web_sources, "urlopen", lambda request, timeout: response)

    with pytest.raises(SourceTooLargeError, match="Content-Length"):
        collect_web_sources.read_source_with_metadata("https://example.com/course", max_bytes=10)

    assert response.chunks == [b"should not be read"]


def test_read_source_accepts_quoted_charset_parameter(monkeypatch):
    response = FakeResponse(
        ["<title>Café</title>".encode("utf-8")],
        {"content-type": 'text/html; charset="utf-8"'},
    )
    monkeypatch.setattr(collect_web_sources, "urlopen", lambda request, timeout: response)

    text, _final_url, status = collect_web_sources.read_source_with_metadata(
        "https://example.com/course"
    )

    assert text == "<title>Café</title>"
    assert status == 200


def test_manifest_separates_static_bundle_as_provenance_helper(tmp_path: Path):
    html_path = tmp_path / "course.html"
    html_path.write_text(
        "<!doctype html><title>Course</title>"
        "<a href='paper.pdf'>Paper PDF</a>"
        "<a href='app.js'>Client bundle</a>",
        encoding="utf-8",
    )

    manifest = build_manifest([collect_page(html_path.as_uri())])
    learning_section, provenance_section = manifest.split("## Provenance Helpers", 1)

    assert "Paper PDF" in learning_section
    assert "Client bundle" not in learning_section
    assert "Client bundle" in provenance_section


def test_manifest_keeps_generic_learning_html_while_excluding_true_helpers(tmp_path: Path):
    html_path = tmp_path / "course.html"
    html_path.write_text(
        "<!doctype html><title>Course</title>"
        "<a href='https://example.edu/attention'>Attention mechanism</a>"
        "<a href='https://example.edu/attention.json'>Attention examples dataset</a>"
        "<a href='https://example.edu/static/attention.html'>Static attention chapter</a>"
        "<a href='https://example.edu/navigation'>Navigation algorithms course</a>"
        "<a href='https://example.edu/robotics/navigation'>Navigation</a>"
        "<a href='https://example.edu/examples.js'>JavaScript exercise source</a>"
        "<a href='https://example.edu/selectors.css'>CSS selectors lesson</a>"
        "<a href='https://example.edu/memory.wasm'>WebAssembly memory lesson</a>"
        "<a href='https://example.edu/graphs.map'>Map data structures lesson</a>"
        "<a href='https://example.edu/api/lesson/1'>Lesson 1 content</a>"
        "<a href='https://example.edu/api/unlabelled'></a>"
        "<a href='https://api.example.edu/v1/course'>Course data API</a>"
        "<a href='https://example.edu/static/app.js'>Client bundle</a>"
        "<a href='https://example.edu/static/runtime.js'></a>"
        "<a href='https://example.edu/site-menu'>Site navigation</a>",
        encoding="utf-8",
    )

    page = collect_page(html_path.as_uri())
    links = {link.title: link for link in page.links}
    manifest = build_manifest([page])
    learning_section = manifest.split("## Learning Resources", 1)[1].split("## Provenance Helpers", 1)[0]
    provenance_section = manifest.split("## Provenance Helpers", 1)[1]

    assert classify_url("https://example.edu/attention", "Attention mechanism") == "web_page"
    learning_titles = (
        "Attention mechanism",
        "Attention examples dataset",
        "Static attention chapter",
        "Navigation algorithms course",
        "Navigation",
        "JavaScript exercise source",
        "CSS selectors lesson",
        "WebAssembly memory lesson",
        "Map data structures lesson",
        "Lesson 1 content",
        "https://example.edu/api/unlabelled",
    )
    for title in learning_titles:
        assert links[title].provenance_only is False
        assert title in learning_section
        assert title not in provenance_section
    for title in (
        "Course data API",
        "Client bundle",
        "https://example.edu/static/runtime.js",
        "Site navigation",
    ):
        assert links[title].provenance_only is True
        assert title not in learning_section
        assert title in provenance_section


def test_collect_source_records_chunked_response_byte_limit(monkeypatch):
    response = FakeResponse([b"123456", b"789012"])
    monkeypatch.setattr(collect_web_sources, "urlopen", lambda request, timeout: response)

    page = collect_web_sources.collect_source("https://example.com/course", max_bytes=10)

    assert page.access_status == "too_large"
    assert page.access_class == "size_limit"
    assert "byte limit" in page.error


def test_collect_source_records_local_file_byte_limit(tmp_path: Path):
    source = tmp_path / "large.html"
    source.write_text("<title>Too large</title>", encoding="utf-8")

    page = collect_web_sources.collect_source(str(source), max_bytes=10)

    assert page.access_status == "too_large"
    assert page.access_class == "size_limit"
    assert "byte limit" in page.error


@pytest.mark.parametrize("kind", ["missing", "symlink"])
def test_collect_source_marks_unsafe_direct_local_resource_inaccessible(
    tmp_path: Path,
    kind: str,
):
    source = tmp_path / "lecture.pdf"
    if kind == "symlink":
        target = tmp_path / "outside.pdf"
        target.write_bytes(b"%PDF-placeholder")
        source.symlink_to(target)

    page = collect_web_sources.collect_source(str(source))

    assert page.kind == "pdf"
    assert page.access_status == "inaccessible"
    assert page.access_class == "filesystem_error"
    assert page.error


def test_collect_source_records_total_read_timeout(monkeypatch):
    response = FakeResponse([b"<title>slow</title>"])
    ticks = iter([0.0, 0.0, 2.0])
    monkeypatch.setattr(collect_web_sources, "urlopen", lambda request, timeout: response)
    monkeypatch.setattr(collect_web_sources.time, "monotonic", lambda: next(ticks))

    page = collect_web_sources.collect_source("https://example.com/course", total_timeout=1.0)

    assert page.access_status == "timeout"
    assert page.access_class == "timeout"
    assert "total time budget" in page.error


def test_open_timeout_is_tightened_to_total_budget(monkeypatch):
    seen_timeouts: list[float] = []

    def fake_open(request, timeout: float):
        seen_timeouts.append(timeout)
        return FakeResponse([b"<title>bounded</title>"])

    monkeypatch.setattr(collect_web_sources, "urlopen", fake_open)

    collect_web_sources.read_source_with_metadata(
        "https://example.com/course",
        timeout=15.0,
        total_timeout=1.0,
    )

    assert seen_timeouts == [1.0]


def test_stream_timeout_reaches_urllib_nested_socket():
    seen: list[float] = []
    socket_like = SimpleNamespace(settimeout=seen.append)
    response_like = SimpleNamespace(fp=SimpleNamespace(raw=SimpleNamespace(_sock=socket_like)))

    collect_web_sources._set_stream_timeout(response_like, 0.75)

    assert seen == [0.75]


def test_local_canonical_is_provenance_and_relative_links_use_actual_document(tmp_path: Path):
    index = tmp_path / "course index.html"
    index.write_text(
        '<title>Course</title><link rel="canonical" href="https://example.edu/course/">'
        '<a href="readings/chapter-01.html">Chapter</a>'
        '<a href="course index.html#details">Same document</a>',
        encoding="utf-8",
    )

    page = collect_page(str(index))

    assert page.canonical_url == "https://example.edu/course/"
    assert page.final_url == normalize_url(index.as_uri())
    assert [(link.title, link.url) for link in page.links] == [
        ("Chapter", normalize_url((tmp_path / "readings/chapter-01.html").as_uri()))
    ]


def test_redirected_document_uses_final_url_instead_of_canonical_for_links(monkeypatch):
    monkeypatch.setattr(
        collect_web_sources, "read_source_with_metadata",
        lambda *_args, **_kwargs: (
            '<title>Course</title><link rel="canonical" href="https://archive.example/course/">'
            '<a href="chapter.html">Chapter</a><a href="index.html#toc">Contents</a>',
            "https://current.example/material/index.html", 200,
        ),
    )

    page = collect_page("https://example.com/start")

    assert page.canonical_url == "https://archive.example/course/"
    assert page.final_url == "https://current.example/material/index.html"
    assert [link.url for link in page.links] == ["https://current.example/material/chapter.html"]


def learning_resource_row(manifest: str, title: str) -> str:
    resources = manifest.split("## Learning Resources", 1)[1].split("## Provenance Helpers", 1)[0]
    return next(line for line in resources.splitlines() if f"| {title} |" in line)


def test_manifest_propagates_known_local_failure_but_keeps_unfetched_links_listed(tmp_path: Path):
    index = tmp_path / "index.html"
    missing = tmp_path / "readings/chapter-01.html"
    index.write_text(
        '<title>Course</title><link rel="canonical" href="https://example.edu/course/">'
        '<a href="readings/chapter-01.html#intro">Missing chapter</a>'
        '<a href="readings/unread.html">Unread chapter</a>',
        encoding="utf-8",
    )
    pages = collect_sources([str(index), str(missing)])

    manifest = build_manifest(pages)

    failed = learning_resource_row(manifest, "Missing chapter")
    assert "| inaccessible | inaccessible |" in failed
    assert collect_web_sources.markdown_escape_cell(pages[1].error) in failed
    assert "| listed | listed |  |" in learning_resource_row(manifest, "Unread chapter")


def test_manifest_canonical_alias_does_not_inherit_unrelated_fetch_success(tmp_path: Path):
    index = tmp_path / "index.html"
    local_copy = tmp_path / "saved-copy.html"
    canonical = "https://example.edu/original.html"
    index.write_text(f'<title>Index</title><a href="{canonical}">Online original</a><a href="saved-copy.html">Local copy</a>', encoding="utf-8")
    local_copy.write_text(f'<title>Saved page</title><link rel="canonical" href="{canonical}">', encoding="utf-8")

    manifest = build_manifest(collect_sources([str(index), str(local_copy)]))

    assert "| listed | listed |  |" in learning_resource_row(manifest, "Online original")
    assert "| ok | ok |  |" in learning_resource_row(manifest, "Local copy")


def test_manifest_reconciles_http_error_normalized_urls_without_merging_queries():
    requested = "https://example.edu/lesson.html?edition=2"
    index = PageRecord(
        "https://example.edu/index.html", "https://example.edu/index.html", "Index", "web_page", "ok", "", "",
        (
            LinkRecord("https://example.edu/index.html", "Failed edition", "HTTPS://EXAMPLE.EDU/lesson.html?edition=2#intro", "web_page"),
            LinkRecord("https://example.edu/index.html", "Different edition", "https://example.edu/lesson.html?edition=3", "web_page"),
        ), final_url="https://example.edu/index.html", http_status=200, access_class="ok",
    )
    failed = PageRecord(requested, requested, "Lesson", "web_page", "http_403", "", "HTTP Error 403: Forbidden", (),
                        final_url=requested, http_status=403, access_class="http_error")

    manifest = build_manifest([index, failed])

    assert "| http_403 | http 403 | HTTP Error 403: Forbidden |" in learning_resource_row(manifest, "Failed edition")
    assert "| listed | listed |  |" in learning_resource_row(manifest, "Different edition")


def test_manifest_recorded_direct_resource_is_not_claimed_as_fetched():
    resource = "https://example.edu/slides/week1.pdf"
    index = PageRecord(
        "https://example.edu/index.html", "https://example.edu/index.html", "Index", "web_page", "ok", "", "",
        (LinkRecord("https://example.edu/index.html", "Week slides", resource, "pdf"),),
        final_url="https://example.edu/index.html", http_status=200, access_class="ok",
    )
    recorded = collect_web_sources.collect_source(resource)

    manifest = build_manifest([index, recorded])

    assert "| recorded | recorded |  |" in learning_resource_row(manifest, "Week slides")


def test_cli_preserves_unresolvable_user_path_failure_and_readable_page():
    unresolved = "~definitely_absent_web_source_user_6155/chapter.html"
    fixture = ROOT / "examples/sample-web-course/index.html"

    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/collect_web_sources.py"), unresolved, str(fixture)],
        capture_output=True, text=True, encoding="utf-8", timeout=30,
    )

    assert result.returncode == 0, result.stderr
    assert "# Source Manifest" in result.stdout
    assert unresolved in result.stdout
    # POSIX can reject ~other-user expansion; Windows can expand it to a
    # nonexistent sibling home. Both failures must remain manifest rows.
    assert "parse_error" in result.stdout or "inaccessible" in result.stdout
    assert "Machine Learning Mini Course" in result.stdout
    assert "Traceback" not in result.stderr


def test_unusable_original_and_final_identity_do_not_invent_access_evidence(monkeypatch):
    original = "unresolvable-source"
    failure = PageRecord(original, "https://example.edu/alias", "Failed page", "web_page", "parse_error", "", "invalid identity", (),
                         final_url="https://[invalid", access_class="parse_error")
    index = PageRecord(
        "https://example.edu/index.html", "https://example.edu/index.html", "Index", "web_page", "ok", "", "",
        (LinkRecord("https://example.edu/index.html", "Unread alias", "https://example.edu/alias", "web_page"),),
        final_url="https://example.edu/index.html", http_status=200, access_class="ok",
    )
    real_source_to_url = collect_web_sources.source_to_url

    def source_to_url(value: str) -> str:
        if value == original:
            raise RuntimeError("cannot resolve source")
        return real_source_to_url(value)

    monkeypatch.setattr(collect_web_sources, "source_to_url", source_to_url)

    manifest = build_manifest([index, failure])
    evidence = collect_web_sources.collected_access_by_url([failure])

    assert evidence == {}
    assert "| Failed page | unresolvable-source |" in manifest
    assert "invalid identity" in manifest
    assert "| listed | listed |  |" in learning_resource_row(manifest, "Unread alias")
