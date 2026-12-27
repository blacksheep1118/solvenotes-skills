from pathlib import Path
import struct
import subprocess
import sys
from zipfile import ZipFile

import pytest
import scripts.extract_pptx_text as extractor

from scripts.extract_pptx_text import (
    PptxExtractionError,
    extract_pptx,
    extract_pptx_result,
    extract_pptx_with_zip_result,
)


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "extract_pptx_text.py"
PIPELINE_SCRIPT = ROOT / "scripts" / "ppt_to_obsidian_pipeline.py"
SUBPROCESS_TIMEOUT_SECONDS = 60


def write_required_package(
    path: Path,
    *,
    content_types: bytes = b"<Types/>",
    presentation: bytes = b"<presentation/>",
) -> None:
    with ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("ppt/presentation.xml", presentation)


def set_encrypted_flags(path: Path) -> None:
    """Mark every member encrypted without needing an encryption writer."""

    payload = bytearray(path.read_bytes())
    for signature, flag_offset in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        offset = 0
        while (offset := payload.find(signature, offset)) >= 0:
            flags = struct.unpack_from("<H", payload, offset + flag_offset)[0]
            struct.pack_into("<H", payload, offset + flag_offset, flags | 0x1)
            offset += len(signature)
    path.write_bytes(payload)


def run_extractor(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(path)],
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )


def test_extract_pptx_sample_contains_ordered_slide_text():
    sample = Path("examples/sample-course/raw/sample_course.pptx")
    output = extract_pptx(sample)

    assert "# Extracted PPTX Text: sample_course.pptx" in output
    assert "## Slide 1: 机器学习导论" in output
    assert "- 经验风险与泛化" in output
    assert "- 知识点精简复习版_含公式.md" in output
    assert "- Backend: `python-pptx`" in output
    assert "- Slides:" in output


def test_extract_pptx_sample_keeps_python_backend_without_fallback() -> None:
    sample = Path("examples/sample-course/raw/sample_course.pptx")

    result = extract_pptx_result(sample)

    assert result.backend == "python-pptx"
    assert result.partial is False


def test_normal_backend_warns_when_text_extraction_cannot_cover_visual_content() -> None:
    from scripts.extract_pptx_text import extraction_header

    header = extraction_header(
        Path("visual.pptx"),
        backend="python-pptx",
        partial=False,
        slide_count=2,
        blank_slides=1,
        media_objects=1,
    )

    assert "- Partial fallback: false" in header
    assert any("not complete visual/OCR coverage" in line for line in header)


@pytest.mark.parametrize("kind", ["leaf", "ancestor", "broken"])
def test_extract_pptx_cli_rejects_symlinked_input(tmp_path: Path, kind: str) -> None:
    target = tmp_path / "real" / "lecture.pptx"
    target.parent.mkdir()
    write_required_package(target)
    if kind == "leaf":
        source = tmp_path / "lecture-link.pptx"
        source.symlink_to(target)
    elif kind == "ancestor":
        alias = tmp_path / "real-link"
        alias.symlink_to(target.parent, target_is_directory=True)
        source = alias / target.name
    else:
        source = tmp_path / "broken.pptx"
        source.symlink_to(tmp_path / "missing.pptx")

    result = run_extractor(source)

    assert result.returncode == 1
    assert "symlink" in result.stderr.lower() or "does not exist" in result.stderr.lower()
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize(
    ("fixture", "reason"),
    [
        ("missing", "file does not exist"),
        ("directory", "input is not a regular file"),
        ("non-zip", "invalid PPTX ZIP package"),
        ("truncated", "invalid PPTX ZIP package"),
        ("encrypted", "encrypted PPTX packages are not supported"),
        ("missing-ooxml", "PPTX package is missing required OOXML parts"),
        ("invalid-ooxml", "PPTX package contains malformed required XML"),
    ],
)
def test_extract_pptx_cli_reports_stable_errors_without_tracebacks(
    tmp_path: Path,
    fixture: str,
    reason: str,
) -> None:
    source = tmp_path / f"{fixture}.pptx"
    if fixture == "directory":
        source.mkdir()
    elif fixture == "non-zip":
        source.write_bytes(b"not-a-zip")
    elif fixture == "truncated":
        write_required_package(source)
        source.write_bytes(source.read_bytes()[:-10])
    elif fixture == "encrypted":
        write_required_package(source)
        set_encrypted_flags(source)
    elif fixture == "missing-ooxml":
        with ZipFile(source, "w") as archive:
            archive.writestr("ppt/presentation.xml", "<presentation/>")
    elif fixture == "invalid-ooxml":
        write_required_package(source, content_types=b"<Types>")

    result = run_extractor(source)

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == f"ERROR: {source}: {reason}\n"
    assert "Traceback" not in result.stderr


def test_pptx_reader_enforces_input_and_uncompressed_zip_budgets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "budget.pptx"
    write_required_package(source)

    monkeypatch.setattr(extractor, "MAX_PPTX_INPUT_BYTES", source.stat().st_size - 1)
    with pytest.raises(PptxExtractionError, match="input exceeds"):
        extractor.extract_pptx_result(source)

    monkeypatch.setattr(extractor, "MAX_PPTX_INPUT_BYTES", source.stat().st_size + 1)
    with ZipFile(source) as archive:
        total = sum(member.file_size for member in archive.infolist())
    monkeypatch.setattr(extractor, "MAX_PPTX_TOTAL_UNCOMPRESSED_BYTES", total - 1)
    with pytest.raises(PptxExtractionError, match="total uncompressed size"):
        extractor.extract_pptx_result(source)


def test_pptx_reader_rejects_excessive_member_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "members.pptx"
    write_required_package(source)
    monkeypatch.setattr(extractor, "MAX_PPTX_ZIP_MEMBERS", 1)

    with pytest.raises(PptxExtractionError, match="too many members"):
        extractor.extract_pptx_result(source)


def test_pptx_reader_rejects_duplicate_zip_members(tmp_path: Path) -> None:
    source = tmp_path / "duplicate.pptx"
    write_required_package(source)
    with pytest.warns(UserWarning, match="Duplicate name"):
        with ZipFile(source, "a") as archive:
            archive.writestr("ppt/presentation.xml", "<presentation duplicate='1'/>")

    with pytest.raises(PptxExtractionError, match="duplicate members"):
        extractor.extract_pptx_result(source)


def test_pipeline_reuses_structured_pptx_error_boundary(tmp_path: Path) -> None:
    source = tmp_path / "broken.pptx"
    source.write_bytes(b"not-a-zip")

    result = subprocess.run(
        [
            sys.executable,
            str(PIPELINE_SCRIPT),
            str(source),
            "--output-dir",
            str(tmp_path / "out"),
        ],
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == f"ERROR: {source}: invalid PPTX ZIP package\n"
    assert "Traceback" not in result.stderr


def test_shared_pptx_entry_hides_internal_exception_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import pptx

    sample = Path("examples/sample-course/raw/sample_course.pptx")

    def fail_parse(_path: str):
        raise RuntimeError("SENSITIVE_INTERNAL_DETAIL")

    monkeypatch.setattr(pptx, "Presentation", fail_parse)

    with pytest.raises(PptxExtractionError) as caught:
        extract_pptx_result(sample)

    assert str(caught.value) == f"{sample}: PPTX package could not be parsed"
    assert "SENSITIVE_INTERNAL_DETAIL" not in str(caught.value)


@pytest.mark.parametrize(
    "signal",
    [KeyboardInterrupt(), SystemExit(7)],
    ids=("keyboard-interrupt", "system-exit"),
)
def test_shared_pptx_entry_does_not_hide_control_flow_exceptions(
    monkeypatch: pytest.MonkeyPatch,
    signal: BaseException,
) -> None:
    import pptx

    sample = Path("examples/sample-course/raw/sample_course.pptx")

    def stop_parse(_path: str):
        raise signal

    monkeypatch.setattr(pptx, "Presentation", stop_parse)

    with pytest.raises(type(signal)):
        extract_pptx_result(sample)


def test_zip_fallback_reports_backend_partial_and_slide_media_stats(tmp_path: Path):
    source = tmp_path / "fallback.pptx"
    text_slide = (
        '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        "<p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>Visible text</a:t></a:r></a:p>"
        "</p:txBody></p:sp></p:spTree></p:cSld></p:sld>"
    )
    media_only_slide = (
        '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        "<p:cSld><p:spTree><p:pic /></p:spTree></p:cSld></p:sld>"
    )
    with ZipFile(source, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types />")
        archive.writestr("ppt/presentation.xml", "<presentation />")
        archive.writestr("ppt/slides/slide1.xml", text_slide)
        archive.writestr("ppt/slides/slide2.xml", media_only_slide)

    result = extract_pptx_with_zip_result(source)

    assert result.backend == "zip-xml-fallback"
    assert result.partial is True
    assert result.slide_count == 2
    assert result.blank_slides == 1
    assert result.media_objects == 1
    assert "- Partial fallback: true" in result.markdown
    assert "Use OCR or manual slide inspection" in result.markdown


@pytest.mark.parametrize("include_media_placeholders", [True, False])
def test_legacy_unknown_shapes_keep_text_groups_and_media(
    tmp_path: Path, include_media_placeholders: bool
) -> None:
    from io import BytesIO

    from PIL import Image
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
    from pptx.util import Inches

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_textbox(0, 0, Inches(2), Inches(1)).text = "Recognized heading"
    group = slide.shapes.add_group_shape()

    def add_unknown(shapes, text):
        shape = shapes.add_shape(
            MSO_AUTO_SHAPE_TYPE.RECTANGLE, 0, Inches(1), Inches(2), Inches(1)
        )
        shape.text = text
        # Geometry-free p:sp matches the shape-type failure in converted .ppt.
        geometry = shape.element.find("{*}spPr/{*}prstGeom")
        assert geometry is not None
        geometry.getparent().remove(geometry)
        with pytest.raises(NotImplementedError):
            _ = shape.shape_type
        return shape

    add_unknown(group.shapes, "Legacy grouped text")
    add_unknown(slide.shapes, "Legacy top-level text")
    add_unknown(slide.shapes, "")
    png = BytesIO()
    Image.new("RGB", (2, 2), "white").save(png, format="PNG")
    for shapes in (slide.shapes, group.shapes):
        shapes.add_picture(BytesIO(png.getvalue()), Inches(3), Inches(2), Inches(1), Inches(1))
    data = CategoryChartData()
    data.categories = ["A", "B"]
    data.add_series("Count", [1, 2])
    slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, 0, Inches(3), Inches(2), Inches(2), data
    )
    blank_slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_unknown(blank_slide.shapes, "")
    source = tmp_path / "legacy-shapes.pptx"
    prs.save(source)

    result = extract_pptx_result(source, include_media_placeholders=include_media_placeholders)

    assert result.backend == "python-pptx"
    assert result.partial is False
    assert result.slide_count == 2
    assert result.blank_slides == 1
    assert result.media_objects == 3
    assert "## Slide 1: Recognized heading" in result.markdown
    assert "- Legacy grouped text" in result.markdown
    assert "- Legacy top-level text" in result.markdown
    assert "- [No visible text extracted]" in result.markdown
    assert ("[Image placeholder:" in result.markdown) is include_media_placeholders
    assert ("[Chart placeholder:" in result.markdown) is include_media_placeholders


@pytest.mark.parametrize("error_type", [ValueError, RuntimeError])
@pytest.mark.parametrize("operation", ["records", "media_count"])
def test_shape_type_classification_preserves_unrelated_errors(error_type, operation) -> None:
    class BrokenShape:
        @property
        def shape_type(self):
            raise error_type("invalid shape data")

    with pytest.raises(error_type, match="invalid shape data"):
        if operation == "records":
            list(extractor.iter_shape_records(BrokenShape()))
        else:
            extractor.shape_media_count(BrokenShape())


@pytest.mark.parametrize("operation", ["records", "media_count"])
def test_unknown_type_does_not_hide_chart_parsing_errors(operation) -> None:
    class BrokenChart:
        @property
        def shape_type(self):
            raise NotImplementedError("unknown shape type")

        @property
        def has_chart(self):
            raise NotImplementedError("unsupported chart data")

    with pytest.raises(NotImplementedError, match="unsupported chart data"):
        if operation == "records":
            list(extractor.iter_shape_records(BrokenChart()))
        else:
            extractor.shape_media_count(BrokenChart())


def make_metafile_deck(path: Path, extension: str) -> None:
    """Use synthetic part names. No native metafile renderer is required."""
    from io import BytesIO
    from xml.etree import ElementTree as ET

    from PIL import Image
    from pptx import Presentation
    from pptx.util import Inches

    deck = Presentation()
    for title in ("Chart and caption", "Only text"):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.shapes.add_textbox(0, 0, Inches(3), Inches(1)).text = title
    group = deck.slides[0].shapes.add_group_shape()
    picture = BytesIO()
    Image.new("RGB", (2, 2), "white").save(picture, format="PNG")
    for x in (1, 3):
        group.shapes.add_picture(BytesIO(picture.getvalue()), Inches(x), Inches(2))
    payload = BytesIO()
    deck.save(payload)
    with ZipFile(payload) as source, ZipFile(path, "w") as dest:
        for name in source.namelist():
            data = source.read(name)
            if name == "ppt/presentation.xml":
                root = ET.fromstring(data)
                ids = root.find("{*}sldIdLst")
                ids[:] = list(ids)[::-1]
                data = ET.tostring(root)
            elif name == "ppt/slides/_rels/slide1.xml.rels":
                data = data.replace(b"image1.png", b"image1." + extension.encode())
            elif name == "[Content_Types].xml":
                data = data.replace(b'"png"', f'"{extension}"'.encode())
                data = data.replace(b'"image/png"', f'"image/x-{extension.lower()}"'.encode())
            elif name == "ppt/media/image1.png":
                name = f"ppt/media/image1.{extension}"
                data = b"synthetic image relationship"
            dest.writestr(name, data)


@pytest.mark.parametrize("extension", ["EMF", "wmf"])
@pytest.mark.parametrize("mode", ["python", "no-placeholders", "zip"])
def test_embedded_metafile_uses_visible_slide_number(tmp_path: Path, mode, extension):
    path = tmp_path / "reordered.pptx"
    make_metafile_deck(path, extension)
    result = (
        extract_pptx_with_zip_result(path)
        if mode == "zip"
        else extract_pptx_result(path, include_media_placeholders=mode == "python")
    )
    assert result.slide_count == 2 and result.media_objects == 2
    assert result.blank_slides == 0 and result.partial == (mode == "zip")
    assert "## Slide 1: Only text" in result.markdown
    assert "## Slide 2: Chart and caption" in result.markdown
    assert result.metafile_slides == (2,)
    assert "EMF/WMF on slides 2." in result.markdown
    assert "EMF/WMF on slides 1" not in result.markdown


def test_pipeline_flags_metafiles_in_manifest(tmp_path: Path):
    from scripts.ppt_to_obsidian_pipeline import PipelineConfig, run

    path = tmp_path / "caption.pptx"
    make_metafile_deck(path, "emf")
    out = tmp_path / "out"
    run(PipelineConfig(source=path, output_dir=out))
    manifest = (out / "pipeline_manifest.md").read_text(encoding="utf-8")
    assert "EMF/WMF on slides 2." in manifest
    assert "original" in manifest


@pytest.mark.parametrize("reference", ["unused", "external", "raster", "malformed"])
def test_zip_avoids_spurious_metafile_warnings(tmp_path: Path, reference):
    path = tmp_path / "other.pptx"
    write_required_package(path)
    rel_type = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    slide = (
        '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        f'xmlns:r="{rel_type}"><p:pic><a:blip r:embed="rId1"/></p:pic></p:sld>'
    )
    rel_id = "rId2" if reference == "unused" else "rId1"
    target = "../media/chart.png" if reference == "raster" else "../media/chart.emf"
    mode = ' TargetMode="External"' if reference == "external" else ""
    rels = (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="{rel_id}" Type="{rel_type}/image" Target="{target}"{mode}/>'
        "</Relationships>"
    )
    with ZipFile(path, "a") as archive:
        archive.writestr("ppt/slides/slide3.xml", slide)
        archive.writestr(
            "ppt/slides/_rels/slide3.xml.rels", "<" if reference == "malformed" else rels
        )
    result = extract_pptx_with_zip_result(path)
    assert result.metafile_slides == ()
    assert "EMF/WMF" not in result.markdown
    assert result.media_objects == 1 and "visual inspection" in result.markdown

@pytest.mark.parametrize("missing", [True, False])
def test_partial_slide_relationships_keep_every_part_once(tmp_path: Path, missing):
    from io import BytesIO
    from xml.etree import ElementTree as ET

    path = tmp_path / "incomplete.pptx"
    make_metafile_deck(path, "emf")
    with ZipFile(BytesIO(path.read_bytes())) as source, ZipFile(path, "w") as dest:
        for name in source.namelist():
            data = source.read(name)
            if name == "ppt/presentation.xml":
                root = ET.fromstring(data)
                ids = root.find("{*}sldIdLst")
                ids.remove(ids[1])
                if not missing:
                    ids.append(ids[0])
                data = ET.tostring(root)
            dest.writestr(name, data)
    result = extract_pptx_with_zip_result(path)
    assert result.partial and result.slide_count == 2
    assert "## Slide 1: Chart and caption" in result.markdown
    assert "## Slide 2: Only text" in result.markdown
    assert result.metafile_slides == (1,)


def make_baseline_deck(path: Path) -> None:
    from pptx import Presentation
    from pptx.util import Inches

    deck = Presentation()
    for name, shifted in [("Power", "30000"), ("Plain", "0"), ("Index", "-25000")]:
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        group = slide.shapes.add_group_shape()
        text = group.shapes.add_textbox(0, 0, Inches(3), Inches(1)).text_frame
        text.text = name
        for _ in range(2):
            line = text.add_paragraph()
            line.add_run().text = "4"
            digit = line.add_run()
            digit.text = "2"
            digit._r.get_or_add_rPr().set("baseline", shifted)
    # Put the first part last, without changing the underlying slide filenames.
    ids = deck.slides._sldIdLst
    ids.append(ids[0])
    deck.save(path)


@pytest.mark.parametrize("mode", ["python", "zip"])
def test_baseline_warning_follows_order_and_keeps_text(tmp_path: Path, mode):
    path = tmp_path / "runs.pptx"
    make_baseline_deck(path)
    result = (
        extract_pptx_with_zip_result(path, include_slide_title=False)
        if mode == "zip"
        else extract_pptx_result(path, include_slide_title=False, include_media_placeholders=False)
    )
    assert result.baseline_slides == (2, 3)
    assert result.markdown.count("Raised or lowered text on slides 2, 3.") == 1
    assert result.markdown.index("Plain") < result.markdown.index("Index") < result.markdown.index("Power")
    assert result.markdown.count("- 42\n") == 6
    assert result.partial == (mode == "zip")
    assert result.blank_slides == result.media_objects == 0


@pytest.mark.parametrize(
    "default,run,content,expected",
    [
        ("0", "", "42", False),
        ("0", 'baseline="-15.5%"', "i", True),
        ("20000", "", "2", True),
        ("25000", 'baseline="-0.0%"', "2", False),
        ("-15000", 'baseline="0"', "2", False),
        ("30000", "", "  ", False),
        ("0", 'baseline="n/a"', "42", False),
    ],
)
def test_baseline_field_override_and_unused_properties(tmp_path, default, run, content, expected):
    path = tmp_path / "field.pptx"
    write_required_package(path)
    slide = (
        f'<p:sld xmlns:p="{extractor.NS["p"]}" xmlns:a="{extractor.NS["a"]}">'
        '<p:graphicFrame><a:tbl><a:tr><a:tc><a:txBody><a:p>'
        f'<a:pPr><a:defRPr baseline="{default}"/></a:pPr>'
        f'<a:fld><a:rPr {run}/><a:t>{content}</a:t></a:fld>'
        '<a:endParaRPr baseline="25000"/></a:p></a:txBody></a:tc></a:tr></a:tbl></p:graphicFrame></p:sld>'
    )
    with ZipFile(path, "a") as archive:
        archive.writestr("ppt/slides/slide7.xml", slide)
    result = extract_pptx_with_zip_result(path)
    assert result.baseline_slides == ((1,) if expected else ())
    assert ("Raised or lowered text" in result.markdown) is expected


def test_pipeline_records_shifted_text_without_media(tmp_path: Path):
    from scripts.ppt_to_obsidian_pipeline import PipelineConfig, run

    path = tmp_path / "digits.pptx"
    make_baseline_deck(path)
    out = tmp_path / "out"
    run(PipelineConfig(source=path, output_dir=out))
    manifest = (out / "pipeline_manifest.md").read_text(encoding="utf-8")
    assert "Raised or lowered text on slides 2, 3." in manifest
    assert "exponents and indices" in manifest


def make_ole_deck(path: Path) -> None:
    from io import BytesIO

    from pptx import Presentation
    from pptx.util import Inches

    deck = Presentation()
    for title in ["Table caption", "Plain"]:
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.shapes.add_textbox(0, 0, Inches(3), Inches(1)).text = title
        if title == "Table caption":
            for i in (1, 2):
                slide.shapes.add_ole_object(
                    BytesIO(b"private-cell"), "Word.Document.12", 0, Inches(i)
                )
    ids = deck.slides._sldIdLst
    ids.append(ids[0])
    deck.save(path)


@pytest.mark.parametrize("mode", ["python", "no-placeholders", "zip"])
def test_ole_warning_keeps_caption_in_visible_order(tmp_path: Path, mode):
    path = tmp_path / "table.pptx"
    make_ole_deck(path)
    result = (
        extract_pptx_with_zip_result(path)
        if mode == "zip"
        else extract_pptx_result(path, include_media_placeholders=mode == "python")
    )
    assert result.blank_slides == 0 and result.partial == (mode == "zip")
    assert result.ole_slides == (2,)
    assert result.markdown.count("OLE objects on slides 2.") == 1
    assert "## Slide 2: Table caption" in result.markdown
    assert "private-cell" not in result.markdown


@pytest.mark.parametrize("kind", ["link", "embed", "unused"])
def test_ole_marker_handles_missing_targets_and_ignores_unused_parts(tmp_path, kind):
    path = tmp_path / "shapes.pptx"
    write_required_package(path)
    marker = "" if kind == "unused" else f'<p:oleObj><p:{kind}/></p:oleObj>'
    slide = (
        f'<p:sld xmlns:p="{extractor.NS["p"]}"><p:cSld><p:spTree><p:grpSp>'
        f'<p:graphicFrame>{marker}</p:graphicFrame></p:grpSp></p:spTree></p:cSld></p:sld>'
    )
    with ZipFile(path, "a") as archive:
        archive.writestr("ppt/slides/slide1.xml", slide)
        archive.writestr("ppt/embeddings/oleObject1.bin", b"private-cell")
    result = extract_pptx_with_zip_result(path)
    assert result.ole_slides == (() if kind == "unused" else (1,))
    assert ("OLE objects" in result.markdown) == (kind != "unused")
    assert "private-cell" not in result.markdown


def test_pipeline_records_ole_slides_in_manifest(tmp_path: Path):
    from scripts.ppt_to_obsidian_pipeline import PipelineConfig, run

    path = tmp_path / "embedded.pptx"
    make_ole_deck(path)
    out = tmp_path / "out"
    run(PipelineConfig(source=path, output_dir=out))
    manifest = (out / "pipeline_manifest.md").read_text(encoding="utf-8")
    assert manifest.count("OLE objects on slides 2.") == 1
    assert "private-cell" not in manifest


def make_grid_deck(path: Path):
    from pptx import Presentation
    from pptx.util import Inches

    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    table = slide.shapes.add_table(6, 4, 0, Inches(1), Inches(8), Inches(4)).table
    table.cell(0, 1).text = "open"
    table.cell(0, 2).text = "close"
    for i in (1, 2):
        table.cell(i, 0).text = "ready"
        table.cell(i, 2).text = "move"
    table.cell(4, 0).text = "one\ntwo\vthree"
    table.cell(4, 1).text = 'a|b "c"'
    table.cell(4, 2).text = r"\frac{1}{2}"
    table.cell(4, 3).text = "x ≤ α"
    table.cell(5, 1).merge(table.cell(5, 2))
    table.cell(5, 1).text = "paired"
    table.cell(5, 3).text = "end"
    blank = deck.slides.add_slide(deck.slide_layouts[6])
    blank.shapes.add_table(2, 2, 0, 0, Inches(4), Inches(2))
    deck.save(path)


def read_grid(markdown):
    import json
    import re

    rows = []
    for line in markdown.splitlines():
        if line.startswith("- Table row "):
            prefix, cells = re.fullmatch(r"- Table row (\d+) (.*)", line).groups()
            assert int(prefix) == len(rows) + 1
            rows.append(json.loads(cells))
    return rows


@pytest.mark.parametrize("mode", ["python", "zip"])
def test_sparse_table_rows_survive_empty_columns_merges_and_duplicates(tmp_path, mode):
    path = tmp_path / "grid.pptx"
    make_grid_deck(path)
    result = extract_pptx_with_zip_result(path) if mode == "zip" else extract_pptx_result(path)
    assert read_grid(result.markdown) == [
        ["", "open", "close", ""],
        ["ready", "", "move", ""],
        ["ready", "", "move", ""],
        ["", "", "", ""],
        ["one\ntwo\nthree", 'a|b "c"', r"\frac{1}{2}", "x ≤ α"],
        ["", "paired", "", "end"],
    ]
    assert result.blank_slides == 1 and result.partial == (mode == "zip")
    assert "## Slide 1\n" in result.markdown
    assert result.markdown.count("No visible text extracted") == 1


@pytest.mark.parametrize("mode", ["python", "zip"])
def test_identical_tables_keep_separate_rows_and_text_title(tmp_path, mode):
    from pptx import Presentation
    from pptx.util import Inches

    path = tmp_path / "two.pptx"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    frames = []
    for x in (0, 4):
        shape = slide.shapes.add_table(1, 2, Inches(x), 0, Inches(3), Inches(1))
        shape.table.cell(0, 1).text = "check"
        frames.append(shape)
    slide.shapes.add_group_shape(frames)
    slide.shapes.add_textbox(0, Inches(2), Inches(4), Inches(1)).text = "Choices"
    deck.save(path)
    result = extract_pptx_with_zip_result(path) if mode == "zip" else extract_pptx_result(path)
    assert "## Slide 1: Choices" in result.markdown
    assert result.markdown.count('- Table row 1 ["", "check"]') == 2
    assert result.blank_slides == 0


@pytest.mark.parametrize("unicode_math", [True, False])
def test_table_cleanup_respects_escaped_text(tmp_path, unicode_math):
    from scripts.ppt_to_obsidian_pipeline import PipelineConfig, run

    path = tmp_path / "grid.pptx"
    make_grid_deck(path)
    out = tmp_path / "out"
    run(PipelineConfig(source=path, output_dir=out, unicode_math=unicode_math))
    raw = read_grid((out / "raw_extracted/grid.md").read_text(encoding="utf-8"))
    cleaned = read_grid((out / "cleaned/grid.md").read_text(encoding="utf-8"))
    assert raw[4][3] == "x ≤ α"
    if unicode_math:
        raw[4][3] = r"x \le \alpha"
    assert cleaned == raw


def test_table_unicode_line_separators_do_not_split_rows():
    from scripts.clean_latex_from_ppt import clean_text, format_table_row

    row = ["first\u2028second", "周一\u0085周二", "first\u2029last"]
    raw = "- Table row 1 " + format_table_row(row)
    assert read_grid(raw) == [row]
    assert read_grid(clean_text(raw)) == [row]


@pytest.mark.parametrize("body", ['["unfinished"', '[2, "one"]', r'["\ud800"]'])
def test_similar_prose_does_not_break_cleanup(body):
    from scripts.clean_latex_from_ppt import clean_text

    line = "- Table row 1 " + body
    assert clean_text(line).encode("utf-8") == (line + "\n").encode("utf-8")


@pytest.mark.parametrize("mode", ["python", "zip"])
def test_positioned_table_follows_heading(tmp_path, mode):
    from pptx import Presentation
    from pptx.util import Inches

    path = tmp_path / "caption.pptx"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    shape = slide.shapes.add_table(1, 2, 0, Inches(2), Inches(4), Inches(1))
    shape.table.cell(0, 0).text = "result"
    slide.shapes.add_textbox(0, Inches(1), Inches(4), Inches(1)).text = "Caption"
    deck.save(path)
    result = extract_pptx_with_zip_result(path) if mode == "zip" else extract_pptx_result(path)
    assert result.markdown.index("- Caption") < result.markdown.index("- Table row 1")
    assert read_grid(result.markdown) == [["result", ""]]
