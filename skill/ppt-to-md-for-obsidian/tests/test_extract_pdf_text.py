from pathlib import Path

import pytest

from scripts import extract_pdf_text
from scripts.extract_pdf_text import LOW_COVERAGE_WARNING, extract_pdf, extract_pdf_result


def write_blank_pdf(path: Path) -> None:
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 72 72] /Resources << >> /Contents 4 0 R >>",
        b"<< /Length 0 >>\nstream\n\nendstream",
    ]
    write_pdf_objects(path, objects)


def write_pdf_objects(path: Path, objects: list[bytes]) -> None:
    chunks = [b"%PDF-1.4\n"]
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(sum(len(chunk) for chunk in chunks))
        chunks.append(f"{index} 0 obj\n".encode("ascii"))
        chunks.append(obj)
        chunks.append(b"\nendobj\n")
    xref_offset = sum(len(chunk) for chunk in chunks)
    chunks.append(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    chunks.append(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        chunks.append(f"{offset:010d} 00000 n \n".encode("ascii"))
    chunks.append(
        (
            "trailer\n"
            f"<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            "startxref\n"
            f"{xref_offset}\n"
            "%%EOF\n"
        ).encode("ascii")
    )
    path.write_bytes(b"".join(chunks))


def test_extract_pdf_handles_blank_pdf(tmp_path: Path):
    pdf = tmp_path / "blank.pdf"
    write_blank_pdf(pdf)

    output = extract_pdf(pdf)

    assert "# Extracted PDF Text: blank.pdf" in output
    assert "- Backend:" in output
    assert "- Pages: 1" in output
    assert "- Empty text pages: 1" in output
    assert "- Low coverage: true" in output
    assert LOW_COVERAGE_WARNING in output
    assert "## Page 1" in output
    assert "[No extractable text]" in output


def test_extract_pdf_falls_back_when_first_backend_is_all_empty(monkeypatch, tmp_path: Path):
    pdf = tmp_path / "slides.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    calls: list[str] = []

    def empty_pypdf(source: bytes) -> list[str]:
        assert source == b"%PDF-1.4\n"
        calls.append("pypdf")
        return ["", ""]

    def useful_pdfplumber(source: bytes) -> list[str]:
        assert source == b"%PDF-1.4\n"
        calls.append("pdfplumber")
        return [
            "This page has enough extracted course text to pass the coverage heuristic.",
            "This second page also has enough extracted text for the fallback backend.",
        ]

    def unused_pdftotext(source: bytes) -> list[str]:
        calls.append("pdftotext")
        return ["should not be used"]

    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", empty_pypdf)
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdfplumber", useful_pdfplumber)
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdftotext", unused_pdftotext)

    result = extract_pdf_result(pdf)
    output = result.markdown

    assert calls == ["pypdf", "pdfplumber"]
    assert "- Backend: `pdfplumber`" in output
    assert "- Pages: 2" in output
    assert "- Empty text pages: 0" in output
    assert "- Low coverage: false" in output
    assert LOW_COVERAGE_WARNING not in output
    assert result.low_coverage is False
    assert result.backend == "pdfplumber"
    assert result.empty_pages == 0
    assert result.char_count > 0
    assert "enough extracted course text" in output


def test_extract_pdf_warns_when_all_backends_are_low_coverage(monkeypatch, tmp_path: Path):
    pdf = tmp_path / "image_only.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    calls: list[str] = []

    def empty_pypdf(source: bytes) -> list[str]:
        calls.append("pypdf")
        return ["", ""]

    def low_pdfplumber(source: bytes) -> list[str]:
        calls.append("pdfplumber")
        return ["scan", ""]

    def low_pdftotext(source: bytes) -> list[str]:
        calls.append("pdftotext")
        return ["ocr?", ""]

    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", empty_pypdf)
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdfplumber", low_pdfplumber)
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdftotext", low_pdftotext)

    result = extract_pdf_result(pdf)

    assert calls == ["pypdf", "pdfplumber", "pdftotext"]
    assert result.low_coverage is True
    assert result.backend == "pdfplumber"
    assert result.empty_pages == 1
    assert result.char_count == 4
    assert LOW_COVERAGE_WARNING in result.markdown
    assert "- Low coverage: true" in result.markdown


def test_pdf_repairs_paired_surrogates_within_one_page(monkeypatch):
    text = "The mathematical symbol should be preserved: "
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _: [text + "\ud835\udc00"])
    result = extract_pdf_text.choose_backend(b"pdf")
    assert result.name == "pypdf"
    assert result.pages == [text + "\U0001d400"]


@pytest.mark.parametrize("damaged", ["\ud835", "\udc00", "\ufffd", "\x00", "\x10"])
def test_pdf_prefers_clean_fallback_for_damaged_text(monkeypatch, damaged):
    text = "This page has long but partially corrupted text "
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _: [text + damaged])
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdfplumber", lambda _: [text + "x"])
    result = extract_pdf_text.choose_backend(b"pdf")
    assert result.name == "pdfplumber"
    assert result.pages == [text + "x"]


def test_pdf_replaces_non_layout_controls_without_hiding_adjacent_text():
    layout = "a\tb\nc\rd\f"
    broken = "\x00x\x01+\x02y\x03=\x10z\x11\x1d\x1f\x7f"
    text = layout + broken + "\ud835\udc00"
    expected = layout + "\ufffdx\ufffd+\ufffdy\ufffd=\ufffdz\ufffd\ufffd\ufffd\ufffd\U0001d400"
    assert extract_pdf_text.normalize_page(text) == expected


def test_pdf_does_not_swap_nonempty_pages_during_retry(monkeypatch):
    text = "Enough text to pass the per-page length check."
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _: [text, text + "\ufffd", ""])
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdfplumber", lambda _: [text, "", text * 4])
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdftotext", lambda _: [])
    result = extract_pdf_text.choose_backend(b"pdf")
    assert result.name == "pypdf"
    assert extract_pdf_text.replacement_pages(result) == (2,)


def test_pdf_does_not_trade_missing_pages_for_clean_text(monkeypatch, tmp_path: Path):
    path = tmp_path / "formula.pdf"
    path.write_bytes(b"%PDF-1.4\n")
    text = "Enough text to pass the per-page length check."
    pages = [text, text + "\ud835", "\udc00" + text]
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _: pages)
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdfplumber", lambda _: [text * 4])
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdftotext", lambda _: [text * 4, "", text])
    result = extract_pdf_result(path)
    assert result.backend == "pypdf"
    assert result.page_count == 3
    assert result.low_coverage is False
    assert result.replacement_pages == (2, 3)
    assert "replacement characters on PDF pages 2, 3" in result.markdown
    assert result.markdown.encode("utf-8").decode().count("\ufffd") == 2


def test_low_coverage_accounts_for_page_distribution_not_only_total_characters():
    result = extract_pdf_text.PdfBackendResult(
        name="test",
        pages=["dense text " * 200, "", "", "", "", "", "", "", "", ""],
    )

    assert result.text_char_count > result.page_count * extract_pdf_text.MIN_TEXT_CHARS_PER_PAGE
    assert extract_pdf_text.low_text_coverage(result) is True


def test_choose_backend_rejects_page_budget_overflow(monkeypatch) -> None:
    monkeypatch.setattr(extract_pdf_text, "MAX_PDF_PAGES", 2)
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _source: ["a", "b", "c"])
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdfplumber", lambda _source: ["a", "b", "c"])
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdftotext", lambda _source: ["a", "b", "c"])

    with pytest.raises(extract_pdf_text.PdfExtractionError, match="page count exceeds limit"):
        extract_pdf_text.choose_backend(b"%PDF-1.4\n")


def test_choose_backend_rejects_text_budget_overflow(monkeypatch) -> None:
    monkeypatch.setattr(extract_pdf_text, "MAX_EXTRACTED_TEXT_CHARS", 4)
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _source: ["12345"])
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdfplumber", lambda _source: ["12345"])
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdftotext", lambda _source: ["12345"])

    with pytest.raises(extract_pdf_text.PdfExtractionError, match="text exceeds limit"):
        extract_pdf_text.choose_backend(b"%PDF-1.4\n")


@pytest.mark.parametrize("kind", ["leaf", "ancestor", "broken"])
def test_extract_pdf_rejects_symlinked_input(tmp_path: Path, kind: str) -> None:
    target = tmp_path / "real" / "lecture.pdf"
    target.parent.mkdir()
    write_blank_pdf(target)
    if kind == "leaf":
        source = tmp_path / "lecture-link.pdf"
        source.symlink_to(target)
    elif kind == "ancestor":
        alias = tmp_path / "real-link"
        alias.symlink_to(target.parent, target_is_directory=True)
        source = alias / target.name
    else:
        source = tmp_path / "broken.pdf"
        source.symlink_to(tmp_path / "missing.pdf")

    with pytest.raises(extract_pdf_text.PdfExtractionError, match="symlink|does not exist"):
        extract_pdf_result(source)


@pytest.mark.parametrize(
    ("copies", "other", "expected"),
    [(11, 0, False), (12, 32, True), (12, 33, False), (220, 80, True)],
)
def test_repeated_line_warning_depends_on_count_and_share(monkeypatch, tmp_path, copies, other, expected):
    path = tmp_path / "slides.pdf"
    path.write_bytes(b"%PDF-1.4\n")
    page = ("  甲乙丙丁\t\n" * copies) + "X" * other
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _: [page])
    result = extract_pdf_result(path)
    warning = "repeated line dominates PDF pages 1"
    assert (warning in result.text_warning) == expected
    assert (warning in result.markdown) == expected
    assert not result.low_coverage
    assert result.char_count == len(page.strip())
    assert result.markdown.count("甲乙丙丁") == copies
    assert "甲乙丙丁" not in result.text_warning


def test_repeated_headers_on_distinct_pages_do_not_trigger_warning(monkeypatch, tmp_path):
    path = tmp_path / "book.pdf"
    path.write_bytes(b"%PDF-1.4\n")
    pages = [f"An identical header across the book\np. {i}" for i in range(80)]
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _: pages)
    assert extract_pdf_result(path).text_warning == ""


def test_blank_and_repeated_page_warnings_survive_character_retry(monkeypatch, tmp_path):
    path = tmp_path / "combined.pdf"
    path.write_bytes(b"%PDF-1.4\n")
    text = "Example derivative and a rendered graph with annotations."
    pages = [text + "\ufffd", " \t\n", "Repeated stamp\n" * 18 + text, "", text]
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _: pages)
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdfplumber", lambda _: [])
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdftotext", lambda _: [])
    result = extract_pdf_result(path)
    assert not result.low_coverage
    assert result.replacement_pages == (1,)
    assert result.empty_pages == 2
    for warning in (
        "replacement characters on PDF pages 1",
        "no extracted text on PDF pages 2, 4",
        "repeated line dominates PDF pages 3",
    ):
        assert warning in result.text_warning
        assert result.markdown.count(warning) == 1
    assert result.markdown.count("Repeated stamp") == 18
    assert "Example derivative" in result.markdown



@pytest.mark.parametrize("prefix", [True, False])
def test_majority_is_measured_by_characters_and_is_order_independent(prefix):
    short = ["0"] * 32
    long = ["long"] * 12
    lines = short + long if prefix else long + short
    assert extract_pdf_text.dominant_repeated_line("\n".join(lines))
    assert not extract_pdf_text.dominant_repeated_line("\n".join(lines + ["x"]))


def write_caption_pdf(
    path: Path, matrix: str, *, draw: bool = True, caption: bool = True,
    annots: bytes = b"[]", objects: tuple[bytes, ...] = (),
) -> None:
    """Place the same one-pixel resource at different sizes in a 200 by 100 crop."""
    def stream(header: bytes, data: bytes) -> bytes:
        size = str(len(data)).encode("ascii")
        return b"<< " + header + b" /Length " + size + b" >>\nstream\n" + data + b"\nendstream"

    text = b"BT /F1 10 Tf 10 80 Td (Caption for the worked example) Tj ET\n"
    image = f"q {matrix} cm /Fig Do Q\n".encode("ascii") if draw else b""
    page = (
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 400 200] /CropBox [0 0 200 100] "
        b"/Resources << /Font << /F1 3 0 R >> /XObject << /Fig 4 0 R >> >> /Contents "
    )
    write_pdf_objects(path, [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [5 0 R 6 0 R] /Count 2 >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        stream(b"/Type /XObject /Subtype /Image /Width 1 /Height 1 "
               b"/ColorSpace /DeviceGray /BitsPerComponent 8", b"\x80"),
        page + b"7 0 R >>",
        page + b"8 0 R /Annots " + annots + b" >>",
        stream(b"", text + text),
        stream(b"", (text if caption else b"") + image + image),
        *objects,
    ])


IMAGE_WARNING = "large image alongside text on PDF pages 2"


@pytest.mark.parametrize(
    ("matrix", "draw", "expected"),
    [
        ("50 0 0 50 0 0", True, True),
        ("50 0 0 49 0 0", True, False),
        ("0 50 -60 0 60 0", True, True),
        ("-50 0 0 50 50 0", True, True),
        ("60 50 50 60 0 0", True, False),
        ("200 0 0 100 0 0", False, False),
        ("200 0 0 100 0 0", True, True),
    ],
)
def test_pdf_image_placement_uses_drawn_area(tmp_path, matrix, draw, expected):
    path = tmp_path / "figures.pdf"
    write_caption_pdf(path, matrix, draw=draw)
    item = extract_pdf_result(path)
    assert item.backend == "pypdf" and not item.low_coverage
    assert item.page_count == 2 and item.empty_pages == 0
    assert item.markdown.count("Caption for the worked example") == 3
    assert item.text_warning.count(IMAGE_WARNING) == int(expected)
    assert item.markdown.count(IMAGE_WARNING) == int(expected)
    assert "Caption" not in item.text_warning


def test_pdf_image_placement_avoids_duplicate_blank_warning(tmp_path):
    path = tmp_path / "figures.pdf"
    write_caption_pdf(path, "100 0 0 60 0 0", caption=False)
    result = extract_pdf_result(path)
    assert "no extracted text on PDF pages 2" in result.text_warning
    assert IMAGE_WARNING not in result.text_warning


@pytest.mark.parametrize("count", [1, 2, 3])
def test_pdf_image_placement_retry_checks_page_count(tmp_path, monkeypatch, count):
    path = tmp_path / "figures.pdf"
    write_caption_pdf(path, "100 0 0 60 0 0", caption=False)
    pages = extract_pdf_text.extract_with_pypdf(path.read_bytes())
    pages[0] = ""
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _: pages)
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdfplumber", lambda _: ["Caption recovered. " * 3] * count)
    result = extract_pdf_result(path)
    assert result.backend == "pdfplumber"
    assert (IMAGE_WARNING in result.text_warning) == (count == 2)


def test_pdf_image_placement_pipeline(tmp_path):
    from scripts.ppt_to_obsidian_pipeline import PipelineConfig, run

    path = tmp_path / "figures.pdf"
    write_caption_pdf(path, "100 0 0 60 0 0")
    config = PipelineConfig(source=path, output_dir=tmp_path / "out")
    item, = run(config)
    assert item.partial and not item.low_coverage
    for artifact in (item.raw, item.cleaned, config.output_dir / "pipeline_manifest.md"):
        assert IMAGE_WARNING in artifact.read_text(encoding="utf-8")


@pytest.mark.parametrize("case", ["form", "missing", "broken", "empty", "degenerate"])
def test_pdf_image_placement_keeps_text_for_other_resources(case):
    from types import SimpleNamespace

    class StubPage(dict):
        cropbox = SimpleNamespace(width=200, height=0 if case == "degenerate" else 100)

        def extract_text(self, *, visitor_operand_before):
            args = [] if case == "empty" else ["/Fig"]
            visitor_operand_before(b"Do", args, [100, 0, 0, 50, 0, 0], None)
            return "Original caption"

    page = StubPage()
    if case != "missing":
        obj = {"/Subtype": "/Form" if case == "form" else "/Image"}
        page["/Resources"] = {"/XObject": {"/Fig": None if case == "broken" else obj}}
    assert extract_pdf_text._page_text(page) == ("Original caption", False)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("#$%&'()", True),
        ("!\"#$%&", False),
        ("-./0123", False),
        (",‐./012", False),
        (",-./012", True),
        ("[\\]^_`a", True),
        ("0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ" * 3, False),
        ("for (int i=0; i<20; ++i) { a[i] = b[i] + 1; }\n" * 4, False),
        ("ΔF = (α+β)/γ; x[i] <= x[j] && f(x) != 0\n" * 4, False),
        ("€über café · 12,50 € — coûts, intérêts, durée.\n" * 3, False),
        ("%<@>!+~?áÄÂßþÒÜà" + "x" * 23, False),
        ("%<@>!+~?áÄÂßþÒÜà" + "x" * 24, True),
        ("%<@>!+~?áÄÂßþÒÜ" + "x" * 25, False),
        ("%<@>!+~?ábÄÂßþÒÜà" + "x" * 37, False),
        ("%<@>!+~?áÄÂßþÒÜà" + "x" * 37, True),
        ("¡¢$£%¥&¨*©+ª/«-®" * 6, False),
        ("!%#@^*+/-&;?|~=:,()$" + "x" * 20, True),
    ],
)
def test_printable_font_mapping_boundaries(text, expected):
    result = extract_pdf_text.PdfBackendResult("mock", [text])
    assert bool(result.review_warnings) is expected
    assert result.pages == [text]


def test_suspect_font_mapping_is_local_and_keeps_backend(tmp_path, monkeypatch):
    path = tmp_path / "text.pdf"
    path.write_bytes(b"%PDF-1.4\n")
    pages = ["Clear header " * 10 + "!\"#$", "%&'", "", "A #$%&'() B", "", "%% #$%&'()"]
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _: pages)
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdfplumber", lambda _: pytest.fail("retry"))
    result = extract_pdf_result(path)
    assert result.backend == "pypdf" and not result.low_coverage
    assert result.replacement_pages == ()
    assert "no extracted text on PDF pages 3, 5" in result.text_warning
    warning = "possible font mapping error on PDF pages 4, 6."
    assert result.text_warning.count(warning) == result.markdown.count(warning) == 1
    assert result.markdown.count("#$%&'()") == 2
    assert "#$%&'()" not in result.text_warning


def test_printable_mapping_warning_reaches_pipeline(tmp_path, monkeypatch):
    from scripts.ppt_to_obsidian_pipeline import PipelineConfig, run

    path = tmp_path / "source.pdf"
    path.write_bytes(b"%PDF-1.4\n")
    page = "First heading\n" + "Text " * 10 + "\nUnreadable #$%&'()"
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _: [page])
    config = PipelineConfig(source=path, output_dir=tmp_path / "out")
    item, = run(config)
    assert item.partial and not item.low_coverage
    for artifact in (item.raw, item.cleaned, config.output_dir / "pipeline_manifest.md"):
        assert "possible font mapping error on PDF pages 1." in artifact.read_text(encoding="utf-8")


MEDIA_WARNING = "media annotations on PDF pages 2."


@pytest.mark.parametrize(
    ("subtype", "expected"),
    [
        ("RichMedia", True), ("Movie", True), ("Screen", True), ("Sound", True),
        ("Link", False), ("Text", False), ("Widget", False),
    ],
)
@pytest.mark.parametrize("caption", [False, True])
def test_media_page_hint_is_independent_of_text_and_image_size(tmp_path, subtype, expected, caption):
    pdf = tmp_path / "annotated.pdf"
    annotation = (
        b"<< /Type /Annot /Subtype /" + subtype.encode("ascii")
        + b" /Rect [0 0 20 20] /Contents (Private title) >>"
    )
    write_caption_pdf(
        pdf, "", draw=False, caption=caption, annots=b"9 0 R",
        objects=(b"[null 10 0 R 10 0 R]", annotation),
    )
    result = extract_pdf_result(pdf)
    assert result.backend == "pypdf" and not result.low_coverage
    assert result.empty_pages == int(not caption)
    assert ("no extracted text on PDF pages 2" in result.text_warning) == (not caption)
    assert result.text_warning.count(MEDIA_WARNING) == int(expected)
    assert result.markdown.count(MEDIA_WARNING) == int(expected)
    assert result.markdown.count("Caption for the worked example") == 2 + int(caption)
    assert "Private title" not in result.markdown + result.text_warning


@pytest.mark.parametrize("count", [1, 2, 3])
def test_media_hint_only_transfers_to_same_page_count(tmp_path, monkeypatch, count):
    pdf = tmp_path / "embedded.pdf"
    write_caption_pdf(pdf, "", draw=False, annots=b"[<< /Subtype /Movie >>]")
    pages = extract_pdf_text.extract_with_pypdf(pdf.read_bytes())
    pages[0] = ""
    monkeypatch.setattr(extract_pdf_text, "extract_with_pypdf", lambda _: pages)
    monkeypatch.setattr(extract_pdf_text, "extract_with_pdfplumber", lambda _: ["clean " * 20] * count)
    result = extract_pdf_result(pdf)
    assert result.backend == "pdfplumber"
    assert (MEDIA_WARNING in result.text_warning) == (count == 2)


@pytest.mark.parametrize("annots", [b"null", b"<< >>", b"[null /Screen << /Subtype [] >>]"])
def test_malformed_annotations_do_not_prevent_text_extraction(tmp_path, annots):
    pdf = tmp_path / "bad.pdf"
    write_caption_pdf(pdf, "", draw=False, annots=annots)
    result = extract_pdf_result(pdf)
    assert result.backend == "pypdf" and not result.text_warning
    assert result.markdown.count("Caption for the worked example") == 3


def test_media_scan_stops_at_budget_and_skips_malformed_entries(tmp_path, monkeypatch):
    pdf = tmp_path / "mixed.pdf"
    write_caption_pdf(pdf, "", draw=False, annots=b"[<< /Subtype [] >> << /Subtype /Screen >>]")
    for limit, expected in [(1, False), (2, True)]:
        monkeypatch.setattr(extract_pdf_text, "MAX_ANNOTATIONS_PER_PAGE", limit)
        assert (MEDIA_WARNING in extract_pdf_result(pdf).text_warning) == expected


def test_media_hint_reaches_pipeline_with_image_warning(tmp_path):
    from scripts.ppt_to_obsidian_pipeline import PipelineConfig, run

    pdf = tmp_path / "media.pdf"
    write_caption_pdf(pdf, "60 0 0 60 0 0", annots=b"[<< /Subtype /RichMedia >>]")
    config = PipelineConfig(source=pdf, output_dir=tmp_path / "out")
    item, = run(config)
    assert item.partial and not item.low_coverage
    for artifact in (item.raw, item.cleaned, config.output_dir / "pipeline_manifest.md"):
        text = artifact.read_text(encoding="utf-8")
        assert IMAGE_WARNING in text and MEDIA_WARNING in text
