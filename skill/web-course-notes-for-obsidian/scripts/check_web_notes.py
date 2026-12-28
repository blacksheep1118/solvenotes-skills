#!/usr/bin/env python3
"""Validate finalized web-course note folders against their source manifest."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import stat
import sys
from urllib.parse import urlsplit

try:
    from .check_obsidian_links import COMMENT_SPAN_RE, _reference_link_targets, text_without_code
    from .markdown_links import MARKDOWN_LINK_RE, unescape_markdown_destination
    from .safe_io import ensure_safe_input_directory
    from .skill_metadata import FRONTMATTER_RE, load_yaml_mapping
    from .url_identity import extract_url_identities, normalize_url
except ImportError:
    from check_obsidian_links import COMMENT_SPAN_RE, _reference_link_targets, text_without_code
    from markdown_links import MARKDOWN_LINK_RE, unescape_markdown_destination
    from safe_io import ensure_safe_input_directory
    from skill_metadata import FRONTMATTER_RE, load_yaml_mapping
    from url_identity import extract_url_identities, normalize_url


RESIDUE_RE = re.compile(r"(status:\s*scaffold|待补充|TODO|To complete)", re.I)
SKIPPED_RE = re.compile(r"\b(skipped|inaccessible)\b|不可访问|跳过")
READING_LIST_KINDS = {"book_or_chapter", "book", "book_pdf", "pdf"}
MARKDOWN_ESCAPABLE_PUNCTUATION = frozenset(r'''!"#$%&'()*+,-./:;<=>?@[\]^_`{|}~''')
ENTRY_MAP_RE = re.compile(
    r"^00[_ ].*(?:学习地图|课程总览|Learning[_ ]+Map|Course[_ ]+Overview).*\.md$",
    re.I,
)
SUPPORT_NOTE_STEMS = frozenset(
    {
        "agent",
        "agents",
        "readme",
        "source_manifest",
        "99_内容覆盖审查",
        "99_来源覆盖审查",
        "99_质量审查",
        "内容覆盖审查",
        "来源覆盖审查",
        "质量审查",
        "source_coverage_audit",
        "content_coverage_audit",
        "coverage_audit",
        "validation_report",
    }
)
REQUIRED_MANIFEST_HEADERS = {
    "Pages": frozenset({"Kind", "Original Source", "URL"}),
    "Learning Resources": frozenset({"URL", "Access", "Status"}),
}
ALL_MANIFEST_HEADERS = frozenset(
    {
        "Kind",
        "Title",
        "Original Source",
        "URL",
        "Access",
        "Status",
        "Error",
        "Description",
        "Source Page",
        "Final URL",
        "HTTP Status",
        "Access Class",
    }
)
CANONICAL_MANIFEST_HEADERS = {
    header.casefold(): header for header in ALL_MANIFEST_HEADERS
}
ACCESSIBLE_RESOURCE_STATES = frozenset({"accessible", "available", "listed", "ok", "recorded"})
INACCESSIBLE_RESOURCE_STATES = frozenset(
    {
        "blocked",
        "error",
        "failed",
        "inaccessible",
        "login required",
        "network error",
        "parse error",
        "paywalled",
        "skipped",
        "timeout",
        "too large",
    }
)
HTTP_ERROR_STATE_RE = re.compile(r"http [45]\d{2}")
@dataclass(frozen=True)
class ManifestRow:
    section: str
    values: dict[str, str]


@dataclass(frozen=True)
class WebNoteIssue:
    kind: str
    path: Path
    message: str


class ManifestFormatError(ValueError):
    """Raised when a source manifest table cannot be parsed without losing rows."""


def configure_output_encoding() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def split_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]

    cells: list[str] = []
    current: list[str] = []
    escaped = False
    for char in stripped:
        if escaped:
            if char in MARKDOWN_ESCAPABLE_PUNCTUATION:
                current.append(char)
            else:
                current.extend(("\\", char))
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char == "|":
            cells.append("".join(current).strip())
            current = []
            continue
        current.append(char)
    if escaped:
        current.append("\\")
    cells.append("".join(current).strip())
    return cells


def has_unescaped_table_delimiter(line: str) -> bool:
    escaped = False
    for char in line:
        if escaped:
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == "|":
            return True
    return False


def is_separator_row(line: str) -> bool:
    return bool(re.match(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$", line))


def load_manifest_rows(manifest: Path) -> list[ManifestRow]:
    rows: list[ManifestRow] = []
    section: str | None = None
    headers: list[str] | None = None
    separator_seen = False
    seen_sections: set[str] = set()

    def finish_section(section_name: str | None, section_headers: list[str] | None, has_separator: bool) -> None:
        if section_name not in REQUIRED_MANIFEST_HEADERS:
            return
        if section_headers is None:
            raise ManifestFormatError(f"{section_name} section is missing its table header")
        if not has_separator:
            raise ManifestFormatError(f"{section_name} table header is missing its separator row")

    def canonicalize_header(value: str) -> str:
        normalized = " ".join(value.split())
        return CANONICAL_MANIFEST_HEADERS.get(normalized.casefold(), normalized)

    for line_number, raw_line in enumerate(
        manifest.read_text(encoding="utf-8", errors="replace").splitlines(), start=1
    ):
        line = raw_line.strip()
        if line.startswith("## "):
            finish_section(section, headers, separator_seen)
            section = line.removeprefix("## ").strip()
            if section in seen_sections and section in REQUIRED_MANIFEST_HEADERS:
                raise ManifestFormatError(f"line {line_number}: duplicate {section} section")
            seen_sections.add(section)
            headers = None
            separator_seen = False
            continue
        if not line.startswith("|"):
            if line and separator_seen and section in REQUIRED_MANIFEST_HEADERS:
                if has_unescaped_table_delimiter(line):
                    detail = "is missing its leading '|'"
                else:
                    detail = "is missing Markdown table delimiters"
                raise ManifestFormatError(f"line {line_number}: malformed {section} table row {detail}: {line}")
            continue

        cells = split_table_row(line)
        if section is None:
            raise ManifestFormatError(f"line {line_number}: table row appears before a section heading")
        if headers is None:
            if is_separator_row(line):
                raise ManifestFormatError(f"line {line_number}: table separator appears before its header")
            headers = [canonicalize_header(cell) for cell in cells]
            normalized_headers = [" ".join(header.split()).casefold() for header in headers]
            if len(normalized_headers) != len(set(normalized_headers)):
                raise ManifestFormatError(f"line {line_number}: duplicate column name in {section} table header")
            required_headers = REQUIRED_MANIFEST_HEADERS.get(section)
            if required_headers is not None:
                missing_headers = sorted(required_headers.difference(headers))
                if missing_headers:
                    missing = ", ".join(missing_headers)
                    raise ManifestFormatError(
                        f"line {line_number}: {section} table header is missing required columns: {missing}"
                    )
            if any(not header for header in headers):
                raise ManifestFormatError(f"line {line_number}: table header contains an empty column name")
            continue

        if not separator_seen:
            if not is_separator_row(line):
                raise ManifestFormatError(f"line {line_number}: {section} table header is missing its separator row")
            if len(cells) != len(headers):
                raise ManifestFormatError(
                    f"line {line_number}: {section} separator has {len(cells)} cells; expected {len(headers)}"
                )
            separator_seen = True
            continue
        if is_separator_row(line):
            raise ManifestFormatError(f"line {line_number}: duplicate separator row in {section} table")
        if len(cells) != len(headers):
            raise ManifestFormatError(
                f"line {line_number}: {section} row has {len(cells)} cells; expected {len(headers)}"
            )
        values = dict(zip(headers, cells))
        if section == "Pages" and any(not values.get(column, "").strip() for column in ("Kind", "Original Source", "URL")):
            raise ManifestFormatError(
                f"line {line_number}: Pages row has an empty Kind, Original Source, or URL"
            )
        if section == "Learning Resources" and not values.get("URL", "").strip():
            raise ManifestFormatError(f"line {line_number}: Learning Resources row has an empty URL")
        url_columns = {
            "Pages": ("Original Source", "URL"),
            "Learning Resources": ("URL",),
        }.get(section, ())
        for column in url_columns:
            try:
                normalize_url(values[column])
            except ValueError as exc:
                raise ManifestFormatError(
                    f"line {line_number}: {section} {column} has invalid syntax: {exc}"
                ) from exc
        rows.append(ManifestRow(section=section, values=values))

    finish_section(section, headers, separator_seen)
    for required_section in REQUIRED_MANIFEST_HEADERS:
        if required_section not in seen_sections:
            raise ManifestFormatError(f"manifest is missing the {required_section} section and table header")
    return rows


def is_regular_file_without_symlink_components(root: Path, path: Path) -> bool:
    try:
        root_mode = root.lstat().st_mode
    except OSError:
        return False
    if stat.S_ISLNK(root_mode) or not stat.S_ISDIR(root_mode):
        return False
    try:
        relative = path.relative_to(root)
    except ValueError:
        return False
    current = root
    try:
        for index, component in enumerate(relative.parts):
            current = current / component
            mode = current.lstat().st_mode
            if stat.S_ISLNK(mode):
                return False
            if index < len(relative.parts) - 1 and not stat.S_ISDIR(mode):
                return False
        return stat.S_ISREG(mode)
    except OSError:
        return False


def symlink_issues(root: Path) -> list[WebNoteIssue]:
    issues: list[WebNoteIssue] = []
    try:
        root_mode = root.lstat().st_mode
    except OSError:
        return issues
    if stat.S_ISLNK(root_mode):
        return [
            WebNoteIssue(
                "unsafe_symlink",
                Path("."),
                "finalized collection root must not be a symlink",
            )
        ]
    for path in sorted(root.rglob("*")):
        try:
            is_symlink = stat.S_ISLNK(path.lstat().st_mode)
        except OSError:
            continue
        if is_symlink:
            issues.append(
                WebNoteIssue(
                    "unsafe_symlink",
                    path.relative_to(root),
                    "finalized collection files and directories must not be symlinks",
                )
            )
    return issues


def markdown_files(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*.md")
        if ".git" not in path.parts and is_regular_file_without_symlink_components(root, path)
    )


def is_entry_map(path: Path) -> bool:
    return bool(ENTRY_MAP_RE.match(path.name))


def is_support_note(path: Path) -> bool:
    normalized_stem = re.sub(r"[\s-]+", "_", path.stem.casefold())
    without_collision_suffix = re.sub(r"_\d+$", "", normalized_stem)
    return without_collision_suffix in SUPPORT_NOTE_STEMS


def visible_markdown_text(text: str) -> str:
    """Mask CommonMark code plus HTML/Obsidian comments in one evidence view."""

    code_masked = text_without_code(text)
    assert isinstance(code_masked, str)
    return COMMENT_SPAN_RE.sub(
        lambda match: "".join("\n" if char == "\n" else " " for char in match.group()),
        code_masked,
    )


def has_substantive_markdown_body(path: Path) -> bool:
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    return _has_body(visible_markdown_text(text))


def _has_body(visible: str) -> bool:
    lines = visible.splitlines()
    in_frontmatter = bool(lines and lines[0].strip() == "---")
    for index, line in enumerate(lines):
        stripped = line.strip()
        if in_frontmatter:
            if index > 0 and stripped == "---":
                in_frontmatter = False
            continue
        if not stripped or stripped.startswith("#"):
            continue
        if stripped in {"---", "***", "___"}:
            continue
        if stripped.startswith("<!--") and stripped.endswith("-->"):
            continue
        return True
    return False


def is_detail_note(path: Path, *, visible: str | None = None) -> bool:
    if is_entry_map(path) or is_support_note(path):
        return False
    return has_substantive_markdown_body(path) if visible is None else _has_body(visible)


def note_files(root: Path) -> list[Path]:
    return [path for path in markdown_files(root) if path.name != "source_manifest.md"]


def manifest_covers_source(rows: list[ManifestRow], source: str) -> bool:
    expected = normalize_url(source)
    page_rows = [row for row in rows if row.section == "Pages"]
    for row in page_rows:
        candidates = [
            row.values.get("Original Source", ""),
            row.values.get("URL", ""),
        ]
        if any(normalize_url(candidate) == expected for candidate in candidates):
            return True
    return False


def file_mentions_url(path: Path, url: str) -> bool:
    text = path.read_text(encoding="utf-8", errors="replace")
    return normalize_url(url) in extract_url_identities(visible_markdown_text(text))


def explicit_skipped_or_inaccessible(path: Path, url: str) -> bool:
    text = path.read_text(encoding="utf-8", errors="replace")
    visible = visible_markdown_text(text)
    return normalize_url(url) in extract_url_identities(visible) and bool(SKIPPED_RE.search(visible))


def manifest_requires_per_link_notes(rows: list[ManifestRow]) -> bool:
    page_rows = [row for row in rows if row.section == "Pages"]
    resource_rows = [row for row in rows if row.section == "Learning Resources"]
    if len(resource_rows) <= 1:
        return False
    page_kinds = {row.values.get("Kind", "") for row in page_rows}
    return bool(page_kinds & READING_LIST_KINDS) or any("reading" in row.values.get("Kind", "") for row in page_rows)


def normalize_cell(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip()).lower()


def resource_state_kind(value: str) -> str:
    state = normalize_cell(value).replace("_", " ")
    if state in ACCESSIBLE_RESOURCE_STATES:
        return "accessible"
    if state in INACCESSIBLE_RESOURCE_STATES or HTTP_ERROR_STATE_RE.fullmatch(state):
        return "inaccessible"
    return "unknown"


def inaccessible_resource(row: ManifestRow) -> bool:
    return any(
        resource_state_kind(row.values.get(column, "")) == "inaccessible"
        for column in ("Access", "Status")
    )


def has_contradictory_resource_status(row: ManifestRow) -> bool:
    access = resource_state_kind(row.values.get("Access", ""))
    status = resource_state_kind(row.values.get("Status", ""))
    return access != "unknown" and status != "unknown" and access != status


def _primary_sources(text: str) -> set[str]:
    """Only a single declared source can own a reading in metadata mode."""
    match = FRONTMATTER_RE.match(text)
    if not match:
        return set()
    fields = load_yaml_mapping(match.group(1), "frontmatter")
    if "source_url" not in fields:
        return set()
    value = fields["source_url"]
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected a nonempty source_url string")
    if any(ord(char) < 32 for char in value):
        raise ValueError("control character in source_url")
    return {normalize_url(value)}


def _web_identity(url: str) -> str:
    if not isinstance(url, str) or re.search(r"[\s\\\x00-\x1f\x7f]|%(?![0-9A-Fa-f]{2})", url):
        raise ValueError("expected an HTTP(S) URL")
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username is not None:
        raise ValueError("expected an HTTP(S) URL without credentials")
    # urllib validates the port only when accessed.
    _ = parts.port
    return normalize_url(url)


def _checked_web_resources(rows: list[ManifestRow], issues: list[WebNoteIssue]) -> set[str]:
    """Require affirmative access records, independent of the order of duplicate rows."""
    manifest = Path("source_manifest.md")
    verified: set[str] = set()
    other: set[str] = set()
    for index, row in enumerate(rows, start=1):
        try:
            url = _web_identity(row.values["URL"])
        except ValueError:
            issues.append(WebNoteIssue("invalid_web_resource", manifest, f"check Learning Resources row {index}"))
            continue
        states = {normalize_cell(row.values[column]) for column in ("Access", "Status")}
        if states <= {"ok", "accessible", "available"}:
            verified.add(url)
        else:
            other.add(url)
            if not inaccessible_resource(row):
                issues.append(WebNoteIssue("unverified_web_resource", manifest, f"check Access and Status for {url}"))
    for url in sorted(verified & other):
        issues.append(WebNoteIssue("conflicting_resource_rows", manifest, f"reconcile access records for {url}"))
    eligible = verified - other
    if not eligible:
        issues.append(WebNoteIssue("missing_learning_resources", manifest, "no confirmed web resources for --check-source-files"))
    return eligible


def _web_citations(body: str) -> set[str]:
    """Collect actual Markdown link destinations, excluding images and unused definitions."""
    visible = visible_markdown_text(body)
    targets = _reference_link_targets(visible)
    for match in MARKDOWN_LINK_RE.finditer(visible):
        # Inline code in a label is visible to the reader. Recover the original
        # span before distinguishing a code label from a comment or empty text.
        original = body[match.start():match.end()]
        if re.match(r"^\[\s*\]\(", COMMENT_SPAN_RE.sub("", original)):
            continue
        targets.append(match.group(1))
    urls = set()
    for target in targets:
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        target = unescape_markdown_destination(target)
        if re.match(r"https?:", target, re.I):
            urls.add(_web_identity(target))
    return urls


def _check_source_files(
    text: str, path: Path, eligible: set[str], issues: list[WebNoteIssue],
) -> set[str]:
    """Match sources per page. A second page cannot supply the first one's citation."""
    if is_support_note(path):
        return set()
    header = FRONTMATTER_RE.match(text)
    try:
        if not header:
            raise ValueError("missing frontmatter")
        fields = load_yaml_mapping(header.group(1), "frontmatter")
        raw = fields.get("source_files")
        if not isinstance(raw, list):
            raise ValueError("expected a list")
        declared = {_web_identity(value) for value in raw}
        if len(declared) != len(raw):
            raise ValueError("duplicate source")
        overview = is_entry_map(path) or fields.get("note_type") in ("navigation", "review_compact")
        if not overview and not declared and fields.get("note_type") != "review_detailed":
            raise ValueError("empty lesson source list")
    except (ValueError, TypeError, OverflowError, RecursionError):
        issues.append(WebNoteIssue(
            "invalid_source_files", path,
            "check YAML source_files, use distinct HTTP(S) URLs and include a source for each lesson",
        ))
        return set()
    try:
        linked = _web_citations(text[header.end():])
    except (ValueError, OverflowError):
        issues.append(WebNoteIssue("invalid_body_citation", path, "check HTTP(S) link destinations"))
        return set()
    for url in sorted(declared - linked):
        issues.append(WebNoteIssue("missing_body_citation", path, f"link the declared source in this note: {url}"))
    for url in sorted(linked - declared):
        issues.append(WebNoteIssue("undeclared_body_citation", path, f"missing from source_files: {url}"))
    for url in sorted(declared - eligible):
        issues.append(WebNoteIssue("unverified_note_source", path, f"no confirmed learning resource for {url}"))
    return set() if overview else declared & linked & eligible


def validate_web_notes(
    root: Path,
    sources: list[str],
    *,
    per_link_notes: bool = False,
    per_link_source_url: bool = False,
    check_source_files: bool = False,
) -> list[WebNoteIssue]:
    try:
        root = ensure_safe_input_directory(root)
    except (OSError, ValueError) as exc:
        message = str(exc)
        kind = "unsafe_symlink" if "symlink" in message.casefold() else "invalid_root"
        return [WebNoteIssue(kind, Path("."), message)]
    issues = symlink_issues(root)
    if any(issue.kind == "unsafe_symlink" and issue.path == Path(".") for issue in issues):
        return issues
    manifest = root / "source_manifest.md"
    if not manifest.exists() and not manifest.is_symlink():
        issues.append(WebNoteIssue("missing_manifest", Path("source_manifest.md"), "source_manifest.md is required"))
        return issues
    if not is_regular_file_without_symlink_components(root, manifest):
        issues.append(
            WebNoteIssue(
                "invalid_manifest",
                Path("source_manifest.md"),
                "source_manifest.md must be a regular in-root file reached without symlinks",
            )
        )
        return issues

    try:
        rows = load_manifest_rows(manifest)
    except ManifestFormatError as exc:
        issues.append(WebNoteIssue("invalid_manifest", manifest.relative_to(root), str(exc)))
        return issues
    for source in sources:
        if not manifest_covers_source(rows, source):
            issues.append(WebNoteIssue("missing_user_source", manifest.relative_to(root), f"manifest does not cover user source: {source}"))

    notes = note_files(root)
    entry_maps = [path for path in notes if is_entry_map(path)]
    if not entry_maps:
        issues.append(
            WebNoteIssue(
                "missing_entry_map",
                Path("."),
                "finalized collection requires an in-root 00_ learning map or course overview",
            )
        )
    learning_rows = [row for row in rows if row.section == "Learning Resources"]
    for row in learning_rows:
        if has_contradictory_resource_status(row):
            issues.append(
                WebNoteIssue(
                    "contradictory_resource_status",
                    manifest.relative_to(root),
                    "learning resource has conflicting Access and Status values "
                    f"({row.values.get('Access', '')!r} vs {row.values.get('Status', '')!r}): "
                    f"{row.values.get('URL', '')}",
                )
            )

    require_per_link = per_link_source_url or per_link_notes or manifest_requires_per_link_notes(rows)
    if per_link_source_url:
        if not learning_rows:
            issues.append(
                WebNoteIssue(
                    "missing_learning_resources",
                    manifest.relative_to(root),
                    "--per-link-source-url requires rows in Learning Resources",
                )
            )
    if per_link_source_url or check_source_files:
        # The lightweight metadata fallback cannot distinguish every YAML scalar or sequence.
        try:
            import yaml  # noqa: F401
        except ImportError:
            flag = "--per-link-source-url" if per_link_source_url else "--check-source-files"
            issues.append(WebNoteIssue("missing_dependency", Path("."), f"{flag} requires PyYAML"))
            return issues

    eligible = _checked_web_resources(learning_rows, issues) if check_source_files else set()
    cited: set[str] = set()
    details: list[Path] = []
    note_identities: dict[Path, set[str]] = {}
    for path in notes:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        visible = visible_markdown_text(text)
        detail = is_detail_note(path, visible=visible)
        if check_source_files:
            matched = _check_source_files(text, path.relative_to(root), eligible, issues)
            if detail:
                cited.update(matched)
        if detail:
            details.append(path)
            if require_per_link:
                try:
                    note_identities[path] = (
                        _primary_sources(text) if per_link_source_url else extract_url_identities(visible)
                    )
                except (ValueError, TypeError, OverflowError, RecursionError):
                    note_identities[path] = set()
                    issues.append(
                        WebNoteIssue(
                            "invalid_note_source",
                            path.relative_to(root),
                            "cannot read the note's source identity, check URL syntax and frontmatter",
                        )
                    )
        for line_number, line in enumerate(visible.splitlines(), start=1):
            if RESIDUE_RE.search(line):
                issues.append(
                    WebNoteIssue(
                        "scaffold_residue",
                        path.relative_to(root),
                        f"line {line_number} contains scaffold or unfinished placeholder text",
                    )
                )

    for url in sorted(eligible - cited):
        issues.append(WebNoteIssue(
            "uncited_learning_resource", manifest.relative_to(root),
            f"no detail note both declares and links this resource: {url}",
        ))

    if not details:
        issues.append(
            WebNoteIssue(
                "missing_detail_note",
                Path("."),
                "finalized collection requires at least one in-root detailed note",
            )
        )

    if require_per_link:
        resources: list[tuple[str, str]] = []
        seen_resources: set[str] = set()
        for row in learning_rows:
            url = row.values.get("URL", "")
            if has_contradictory_resource_status(row):
                continue
            identity = normalize_url(url)
            if not identity or identity in seen_resources:
                continue
            if inaccessible_resource(row):
                continue
            seen_resources.add(identity)
            resources.append((identity, url))

        candidates: dict[str, list[Path]] = {identity: [] for identity, _url in resources}
        for path, identities in note_identities.items():
            for identity in identities:
                if identity in candidates:
                    candidates[identity].append(path)
        note_owner: dict[Path, str] = {}

        def assign(identity: str, visited: set[Path]) -> bool:
            for path in candidates[identity]:
                if path in visited:
                    continue
                visited.add(path)
                current = note_owner.get(path)
                if current is None or assign(current, visited):
                    note_owner[path] = identity
                    return True
            return False

        unmatched = {
            identity
            for identity, _url in resources
            if not assign(identity, set())
        }
        owner = "detail note with matching source_url" if per_link_source_url else "independently owned detail note"
        for identity, url in resources:
            if identity not in unmatched:
                continue
            issues.append(
                WebNoteIssue(
                    "missing_per_link_note",
                    manifest.relative_to(root),
                    f"learning resource has no {owner} or "
                    f"skipped/inaccessible manifest status: {url}",
                )
            )

    return issues


def main() -> int:
    configure_output_encoding()
    parser = argparse.ArgumentParser(description="Check finalized web-course notes against source_manifest.md.")
    parser.add_argument("root", type=Path, help="Collection directory containing source_manifest.md")
    parser.add_argument("--source", action="append", default=[], help="User-supplied source URL or local path; may be repeated")
    parser.add_argument("--per-link-notes", action="store_true", help="Require every learning resource to have a note or explicit skipped/inaccessible status")
    parser.add_argument(
        "--per-link-source-url",
        action="store_true",
        help="Match each learning resource to a detail note by its YAML source_url (implies --per-link-notes, requires PyYAML)",
    )
    parser.add_argument(
        "--check-source-files",
        action="store_true",
        help="Match web-only YAML source_files to Markdown citations and confirmed learning resources (requires PyYAML)",
    )
    args = parser.parse_args()

    issues = validate_web_notes(
        args.root,
        args.source,
        per_link_notes=args.per_link_notes,
        per_link_source_url=args.per_link_source_url,
        check_source_files=args.check_source_files,
    )
    print(f"web_note_issues {len(issues)}")
    for issue in issues:
        print(f"{issue.kind.upper()}: {issue.path}: {issue.message}")
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
