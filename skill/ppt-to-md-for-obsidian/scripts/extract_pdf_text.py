#!/usr/bin/env python3
"""Extract PDF text into Markdown.

Uses pypdf by default and falls back to pdfplumber or the pdftotext CLI when
available. The output is raw source material for note rewriting.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from functools import cached_property
from io import BytesIO
from pathlib import Path
import re
import string
import sys
import tempfile

try:
    from .safe_io import ensure_safe_input_file, read_bytes_no_follow, safe_write_text
    from .run_with_timeout import run_capture
except ImportError:
    from safe_io import ensure_safe_input_file, read_bytes_no_follow, safe_write_text
    from run_with_timeout import run_capture


MIN_TEXT_CHARS_PER_PAGE = 20
MIN_IMAGE_AREA_FRACTION = 1 / 8
MIN_REPEATED_LINES = 12
MIN_LINE_SHARE_PERCENT = 60
MIN_NONEMPTY_PAGE_RATIO = 0.5
LOW_COVERAGE_WARNING = "Warning: low text coverage; source may be scanned/image-only and needs OCR or manual inspection."
# A font subset without a usable character map can produce printable
# character codes in sequence. Do not flag alphabet or digit runs alone.
_ASCII_WINDOWS = ("".join(map(chr, range(i, i + 7))) for i in range(33, 121))
_GLYPH_RUN = re.compile(
    "|".join(
        re.escape(window)
        for window in _ASCII_WINDOWS
        if sum(c in string.punctuation for c in window) >= 4
    )
)
_EXTENDED_WINANSI = frozenset(bytes(range(128, 256)).decode("cp1252", errors="ignore"))
MAX_PDF_INPUT_BYTES = 256 * 1024 * 1024
MAX_PDF_PAGES = 10_000
MAX_ANNOTATIONS_PER_PAGE = 256
_MEDIA_SUBTYPES = frozenset({"/RichMedia", "/Movie", "/Screen", "/Sound"})
MAX_EXTRACTED_TEXT_CHARS = 64 * 1024 * 1024


class PdfExtractionError(RuntimeError):
    """Raised when no PDF text extraction backend can provide page data."""


def validate_pdf_input(path: Path) -> Path:
    if path.suffix.casefold() != ".pdf":
        raise PdfExtractionError(f"{path}: input must be a .pdf file")
    try:
        safe_path = ensure_safe_input_file(path)
    except (OSError, ValueError) as exc:
        raise PdfExtractionError(f"{path}: {exc}") from exc
    return safe_path


@dataclass(frozen=True)
class PdfBackendResult:
    name: str
    pages: list[str]
    error: str | None = None
    image_pages: tuple[int, ...] = ()
    media_pages: tuple[int, ...] = ()

    @property
    def page_count(self) -> int:
        return len(self.pages)

    @property
    def text_char_count(self) -> int:
        return sum(len(page.strip()) for page in self.pages)

    @property
    def empty_page_count(self) -> int:
        return sum(1 for page in self.pages if not page.strip())

    @property
    def nonempty_page_count(self) -> int:
        return self.page_count - self.empty_page_count

    @cached_property
    def review_warnings(self) -> tuple[str, ...]:
        blank = []
        repeated = []
        suspicious = []
        for number, page in enumerate(self.pages, 1):
            if not page.strip():
                blank.append(number)
                continue
            if dominant_repeated_line(page):
                repeated.append(number)
            if suspect_font_mapping(page):
                suspicious.append(number)
        # Blank pages already have a more specific warning. Retain the
        # placement evidence even if a retry recovered a caption.
        images = [n for n in self.image_pages if self.pages[n - 1].strip()]
        warnings = tuple(
            f"Warning: {reason} PDF pages {', '.join(map(str, numbers))}. "
            "Inspect the rendered pages before relying on the text."
            for reason, numbers in (
                ("no extracted text on", blank),
                ("one repeated line dominates", repeated),
                ("large image alongside text on", images),
                ("possible font mapping error on", suspicious),
            )
            if numbers
        )
        if self.media_pages:
            numbers = ", ".join(map(str, self.media_pages))
            warnings += (
                f"Warning: media annotations on PDF pages {numbers}. "
                "Static views may omit content. Check available frames or transcripts separately.",
            )
        return warnings


@dataclass(frozen=True)
class PdfExtractionResult:
    markdown: str
    backend: str
    low_coverage: bool
    empty_pages: int
    char_count: int
    page_count: int
    replacement_pages: tuple[int, ...] = ()
    review_warnings: tuple[str, ...] = ()

    @property
    def text_warning(self) -> str:
        messages = (replacement_warning(self.replacement_pages), *self.review_warnings)
        return " ".join(filter(None, messages))


def replacement_warning(pages: tuple[int, ...]) -> str:
    if not pages:
        return ""
    numbers = ", ".join(map(str, pages))
    return f"Warning: replacement characters on PDF pages {numbers}. Check the rendered pages before using the text."


def suspect_font_mapping(page: str) -> bool:
    """Identify two signs of unreadable glyph codes, without decoding or removing them."""
    if _GLYPH_RUN.search(page):
        return True
    # Short labels and ordinary punctuation are weak evidence. Require
    # density and variety. Both sets have fixed, small alphabets.
    if len(page) < 40 or not any(c in page for c in string.punctuation):
        return False
    length = count = 0
    marks: set[str] = set()
    extended: set[str] = set()
    for c in page:
        if c.isspace():
            continue
        length += 1
        if c in string.punctuation:
            count += 1
            marks.add(c)
        elif c in _EXTENDED_WINANSI:
            extended.add(c)
    return (
        length >= 40
        and count * 100 >= 15 * length
        and len(marks) >= 8
        and (len(marks) >= 20 or len(extended) >= 8)
    )


def dominant_repeated_line(page: str) -> bool:
    """Flag a possible tiled watermark while keeping the text intact."""
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    if len(lines) < MIN_REPEATED_LINES:
        return False
    # The threshold is above half. Cancel equal character weights between
    # different lines to find the only possible majority, then verify it.
    candidate = ""
    balance = total = 0
    for line in lines:
        weight = len(line)
        total += weight
        if line == candidate:
            balance += weight
        elif balance < weight:
            candidate, balance = line, weight - balance
        else:
            balance -= weight
    copies = lines.count(candidate)
    return (
        copies >= MIN_REPEATED_LINES
        and 100 * copies * len(candidate) >= MIN_LINE_SHARE_PERCENT * total
    )


def normalize_page(text: str) -> str:
    """Join UTF-16 pairs within this page only. Keep broken glyphs visible."""
    if re.search(r"[\ud800-\udfff]", text):
        text = text.encode("utf-16-le", errors="surrogatepass").decode("utf-16-le", errors="replace")
    # Some math fonts decode brackets as NUL or other control codes. Keep
    # layout whitespace, but mark suspect glyphs before splitlines or strip.
    return re.sub(r"[\x00-\x08\x0b\x0e-\x1f\x7f]", "\ufffd", text)


def replacement_pages(result: PdfBackendResult) -> tuple[int, ...]:
    return tuple(i for i, page in enumerate(result.pages, 1) if "\ufffd" in page)


class _PageTexts(list[str]):
    """Preserve the list interface and collect placement hints in the same pass."""

    def __init__(self) -> None:
        super().__init__()
        self.image_pages: list[int] = []
        self.media_pages: list[int] = []


def _has_media_annotation(page) -> bool:
    """Check annotation types only. Leave actions and media assets untouched."""
    try:
        annotations = page["/Annots"]
    except Exception:
        # The key is optional and an indirect array may be unreadable.
        return False
    if not isinstance(annotations, list):
        return False
    for ref in annotations[:MAX_ANNOTATIONS_PER_PAGE]:
        try:
            if ref.get_object()["/Subtype"] in _MEDIA_SUBTYPES:
                return True
        except Exception:
            # A malformed annotation must not hide the next one or drop text.
            continue
    return False


def _page_text(page) -> tuple[str, bool]:
    has_image = False

    def check_placement(operator, operands, matrix, _text_matrix):
        nonlocal has_image
        if has_image or operator != b"Do" or not operands:
            return
        try:
            # PDF draws an image into a unit square. The absolute determinant
            # also accounts for rotated or reflected images. Clipping and
            # nested form resources can make this estimate inaccurate.
            a, b, c, d = matrix[:4]
            area = abs(a * d - b * c)
            box = page.cropbox
            page_area = float(box.width) * float(box.height)
            if page_area > 0 and area >= page_area * MIN_IMAGE_AREA_FRACTION:
                obj = page["/Resources"]["/XObject"][operands[0]]
                has_image = obj.get("/Subtype") == "/Image"
        except Exception:
            # An optional resource lookup must never discard readable text.
            return

    text = page.extract_text(visitor_operand_before=check_placement)
    return text or "", has_image


def extract_with_pypdf(source: bytes) -> list[str]:
    try:
        from pypdf import PdfReader
    except ImportError:
        return []

    reader = PdfReader(BytesIO(source))
    if len(reader.pages) > MAX_PDF_PAGES:
        raise PdfExtractionError(f"pypdf page count exceeds limit ({MAX_PDF_PAGES})")
    pages = _PageTexts()
    char_count = 0
    for number, page in enumerate(reader.pages, 1):
        text, has_image = _page_text(page)
        if has_image:
            pages.image_pages.append(number)
        if _has_media_annotation(page):
            pages.media_pages.append(number)
        char_count += len(text)
        if char_count > MAX_EXTRACTED_TEXT_CHARS:
            raise PdfExtractionError(
                f"pypdf text exceeds limit ({MAX_EXTRACTED_TEXT_CHARS} characters)"
            )
        pages.append(text)
    return pages


def extract_with_pdfplumber(source: bytes) -> list[str]:
    try:
        import pdfplumber
    except ImportError:
        return []

    pages = []
    char_count = 0
    with pdfplumber.open(BytesIO(source)) as pdf:
        if len(pdf.pages) > MAX_PDF_PAGES:
            raise PdfExtractionError(
                f"pdfplumber page count exceeds limit ({MAX_PDF_PAGES})"
            )
        for page in pdf.pages:
            text = page.extract_text() or ""
            char_count += len(text)
            if char_count > MAX_EXTRACTED_TEXT_CHARS:
                raise PdfExtractionError(
                    "pdfplumber text exceeds limit "
                    f"({MAX_EXTRACTED_TEXT_CHARS} characters)"
                )
            pages.append(text)
    return pages


def extract_with_pdftotext(source: bytes) -> list[str]:
    with tempfile.TemporaryDirectory(prefix="solvenotes-pdf-") as temporary:
        source_path = Path(temporary) / "source.pdf"
        source_path.write_bytes(source)
        result = run_capture(
            ["pdftotext", "-layout", str(source_path), "-"],
            60,
            "pdftotext extraction",
            max_stdout_bytes=MAX_EXTRACTED_TEXT_CHARS * 4,
        )
        if result.timed_out or result.returncode == 127:
            return []
        if result.stdout_limit_exceeded:
            raise PdfExtractionError(
                "pdftotext output exceeds byte limit "
                f"({MAX_EXTRACTED_TEXT_CHARS * 4} bytes)"
            )
        if result.returncode != 0:
            return []
        text = result.stdout.decode("utf-8", errors="replace")

    pages = text.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    pages = [page.strip("\n") for page in pages]
    validate_extracted_pages("pdftotext", pages)
    return pages


def validate_extracted_pages(backend: str, pages: list[str]) -> None:
    if len(pages) > MAX_PDF_PAGES:
        raise PdfExtractionError(
            f"{backend} page count exceeds limit ({MAX_PDF_PAGES})"
        )
    char_count = sum(len(page) for page in pages)
    if char_count > MAX_EXTRACTED_TEXT_CHARS:
        raise PdfExtractionError(
            f"{backend} text exceeds limit ({MAX_EXTRACTED_TEXT_CHARS} characters)"
        )


def low_text_coverage(result: PdfBackendResult) -> bool:
    if not result.pages:
        return True
    if result.text_char_count == 0:
        return True
    if result.nonempty_page_count / result.page_count < MIN_NONEMPTY_PAGE_RATIO:
        return True
    return result.text_char_count < result.page_count * MIN_TEXT_CHARS_PER_PAGE


def backend_sort_key(result: PdfBackendResult) -> tuple[int, int, int]:
    return (result.nonempty_page_count, result.text_char_count, result.page_count)


def choose_backend(source: bytes) -> PdfBackendResult:
    backends = [
        ("pypdf", extract_with_pypdf),
        ("pdfplumber", extract_with_pdfplumber),
        ("pdftotext", extract_with_pdftotext),
    ]
    attempted: list[PdfBackendResult] = []
    best: PdfBackendResult | None = None

    image_pages: tuple[int, ...] = ()
    media_pages: tuple[int, ...] = ()
    hint_page_count = 0
    for name, extractor in backends:
        try:
            pages = extractor(source)
            validate_extracted_pages(name, pages)
            if isinstance(pages, _PageTexts):
                image_pages = tuple(pages.image_pages)
                media_pages = tuple(pages.media_pages)
                hint_page_count = len(pages)
            result = PdfBackendResult(
                name=name,
                pages=[normalize_page(page) for page in pages],
                image_pages=image_pages if len(pages) == hint_page_count else (),
                media_pages=media_pages if len(pages) == hint_page_count else (),
            )
        except Exception as exc:
            result = PdfBackendResult(name=name, pages=[], error=str(exc))
        attempted.append(result)

        if not result.pages:
            continue
        # Retrying a long page with damaged math must not discard other pages.
        if best and not low_text_coverage(best) and (
            result.page_count < best.page_count
            or any(
                old.strip() and not new.strip()
                for old, new in zip(best.pages, result.pages)
            )
            or low_text_coverage(result)
        ):
            continue
        if best is None or backend_sort_key(result) > backend_sort_key(best):
            best = result
        if not low_text_coverage(result) and not replacement_pages(result):
            return result

    if best is not None:
        return best

    details = "; ".join(f"{result.name}: {result.error or 'no pages'}" for result in attempted)
    raise PdfExtractionError(
        "Missing dependency or no readable pages: install pypdf, pdfplumber, or pdftotext to extract PDF text."
        f" Attempts: {details}"
    )


def render_markdown(path: Path, result: PdfBackendResult, *, low_coverage: bool) -> str:
    out = [f"# Extracted PDF Text: {path.name}", ""]
    if low_coverage:
        out.extend([LOW_COVERAGE_WARNING, ""])
    warning = replacement_warning(replacement_pages(result))
    if warning:
        out.extend([warning, ""])
    for warning in result.review_warnings:
        out.extend([warning, ""])
    out.extend(
        [
            f"- Backend: `{result.name}`",
            f"- Pages: {result.page_count}",
            f"- Empty text pages: {result.empty_page_count}",
            f"- Text characters: {result.text_char_count}",
            f"- Low coverage: {str(low_coverage).lower()}",
            "",
        ]
    )
    for idx, text in enumerate(result.pages, start=1):
        out.append(f"## Page {idx}")
        out.append("")
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if lines:
            out.extend(lines)
        else:
            out.append("[No extractable text]")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def extract_pdf_result(path: Path) -> PdfExtractionResult:
    path = validate_pdf_input(path)
    try:
        source = read_bytes_no_follow(path, max_bytes=MAX_PDF_INPUT_BYTES)
    except (OSError, ValueError) as exc:
        raise PdfExtractionError(f"{path}: {exc}") from exc
    result = choose_backend(source)
    is_low_coverage = low_text_coverage(result)
    return PdfExtractionResult(
        markdown=render_markdown(path, result, low_coverage=is_low_coverage),
        backend=result.name,
        low_coverage=is_low_coverage,
        empty_pages=result.empty_page_count,
        char_count=result.text_char_count,
        page_count=result.page_count,
        replacement_pages=replacement_pages(result),
        review_warnings=result.review_warnings,
    )


def extract_pdf(path: Path) -> str:
    return extract_pdf_result(path).markdown


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract PDF text into Markdown.")
    parser.add_argument("pdf", type=Path, help="Path to a .pdf file")
    parser.add_argument("--out", type=Path, help="Output Markdown path")
    args = parser.parse_args()

    try:
        md = extract_pdf(args.pdf)
    except PdfExtractionError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.out:
        try:
            safe_write_text(args.out, md)
        except (OSError, ValueError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
    else:
        print(md, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
