#!/usr/bin/env python3
"""Export a local note tree without changing it or guessing unresolved links.

Only standard-library dependencies are required.  The co-shipped link checker
supplies the CommonMark code masker and reference-link parser.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote

sys.dont_write_bytecode = True

try:
    from . import check_obsidian_links as links
except ImportError:
    import check_obsidian_links as links

try:
    from .shared.markdown_links import _label_end, _skip_separator_space
    from .shared.safe_io import ensure_safe_directory, read_bytes_no_follow, validate_input_root
except ImportError:
    try:
        from shared.markdown_links import _label_end, _skip_separator_space
        from shared.safe_io import ensure_safe_directory, read_bytes_no_follow, validate_input_root
    except ImportError:
        from markdown_links import _label_end, _skip_separator_space
        from safe_io import ensure_safe_directory, read_bytes_no_follow, validate_input_root

PROFILES = ("markdown", "github", "notion-import", "logseq-file", "obsidian")
ALIASES = {"notion": "notion-import", "logseq": "logseq-file"}
NOTE_SUFFIXES = {".md", ".markdown"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".avif", ".bmp"}
MAX_NOTE_BYTES = 8 * 1024 * 1024
MAX_ASSET_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024
MAX_ENTRIES = 100_000
REPORT_NAME = "export-report.json"
WIKI = re.compile(r"!?\[\[([^\[\]\r\n]+)\]\]")
UUID = r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"
HTML_ATTRIBUTE = re.compile(r"(?P<name>[A-Za-z_:][\w:.-]*)\s*=\s*(?P<value>\"[^\"]*\"|'[^']*'|[^\s\"'=<>`]+)")


def _masked(value: str) -> str:
    return "".join(char if char in "\r\n" else " " for char in value)


def _mask_ranges(text: str, ranges: list[tuple[int, int]]) -> str:
    chars = list(text)
    for start, end in ranges:
        chars[start:end] = _masked(text[start:end])
    return "".join(chars)


def _visible_text(text: str) -> tuple[str, bool]:
    text = links._mask_yaml_frontmatter(text)
    text, unclosed = links.text_without_code(text, report_unclosed=True)
    text = links._mask_comment_spans(text)
    spans: list[tuple[int, int]] = []
    cursor = 0
    while cursor < len(text):
        if text.startswith("\\[[", cursor):
            # An escaped wikilink opener is not a LaTeX display delimiter.
            cursor += 2
            continue
        if links._is_escaped(text, cursor):
            cursor += 1
            continue
        opener = next((token for token in ("$$", "\\[", "\\(", "$")
                       if text.startswith(token, cursor)), None)
        if opener is None:
            cursor += 1
            continue
        closer = {"\\[": "\\]", "\\(": "\\)"}.get(opener, opener)
        search = cursor + len(opener)
        end = text.find(closer, search)
        while end >= 0 and (links._is_escaped(text, end)
                           or (opener == "$" and text.startswith("$$", end))):
            end = text.find(closer, end + len(closer))
        if opener in ("$", "\\(") and end >= 0 and "\n" in text[search:end]:
            end = -1
        if end < 0:
            if opener in ("$$", "\\["):
                spans.append((cursor, len(text)))
                unclosed = True
                break
            cursor += len(opener)
        else:
            spans.append((cursor, end + len(closer)))
            cursor = end + len(closer)
    return _mask_ranges(text, spans), unclosed


def _render_heading(title: str) -> str | None:
    """Render the supported inline heading subset, preserving literal underscores.

    Protect code and escaped punctuation before removing emphasis.  Unknown
    extensions are rejected instead of advertising an invented heading ID.
    """
    literals: list[str] = []

    def literal(value: str) -> str:
        literals.append(value)
        return f"\x00{len(literals) - 1}\x00"

    title = re.sub(r"(?P<ticks>`+)(?!`)(?P<body>.*?)(?<!`)(?P=ticks)(?!`)",
                   lambda match: literal(match.group("body").strip(" ")), title)
    title = re.sub(r"\\([!\"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~])",
                   lambda match: literal(match.group(1)), title)
    for _ in range(8):
        matches = sorted([*links.MARKDOWN_LINK_RE.finditer(title), *links.MARKDOWN_IMAGE_RE.finditer(title)],
                         key=lambda match: (match.start(), -match.end()))
        chosen = []
        end = -1
        for match in matches:
            if match.start() >= end:
                chosen.append(match)
                end = match.end()
        if not chosen:
            break
        for match in reversed(chosen):
            label_end = _label_end(title, match.start(), match.end())
            assert label_end is not None
            start = match.start() - 1 if match.start() and title[match.start() - 1] == "!" else match.start()
            title = title[:start] + title[match.start() + 1:label_end] + title[match.end():]
    title = WIKI.sub(lambda match: match.group(1).partition("|")[2] or match.group(1), title)
    if re.search(r"\$|\{#|\[[^\]]*\]|<img\b", title, re.I):
        return None
    title = re.sub(r"<[^>]*>", "", title)
    patterns = (
        r"(?<![\w\\])__(?=\S)(.+?)(?<=\S)__(?!\w)",
        r"(?<!\\)\*\*(?=\S)(.+?)(?<=\S)\*\*",
        r"(?<!\\)~~(?=\S)(.+?)(?<=\S)~~",
        r"(?<![\w\\])_(?=\S)(.+?)(?<=\S)_(?!\w)",
        r"(?<![\\*])\*(?=\S)(.+?)(?<=\S)\*(?!\*)",
    )
    for _ in range(8):
        previous = title
        for pattern in patterns:
            title = re.sub(pattern, r"\1", title)
        if title == previous:
            break
    title = re.sub(r"\x00(\d+)\x00", lambda match: literals[int(match.group(1))], title)
    return html.unescape(title)


def _slug(title: str) -> str:
    title = title.strip().lower()
    title = re.sub(r"[^\w\s-]", "", title, flags=re.UNICODE)
    return re.sub(r"\s", "-", title)


def _headings(text: str, visible: str) -> tuple[dict[str, list[str]], set[str], list[str]]:
    result: dict[str, list[str]] = {}
    used_ids: set[str] = set()
    unsupported: list[str] = []
    raw_lines = text.splitlines()
    visible_lines = visible.splitlines()
    for index, line in enumerate(visible_lines):
        match = links.ATX_HEADING_RE.match(line)
        if match:
            raw_match = links.ATX_HEADING_RE.match(raw_lines[index].lstrip("\ufeff"))
            title = raw_match.group("title") if raw_match else match.group("title")
            title = re.sub(r"\s+#+\s*$", "", title)
        elif index and links.SETEXT_HEADING_RE.fullmatch(line.strip()) and visible_lines[index - 1].strip():
            title = raw_lines[index - 1].strip()
        else:
            continue
        rendered = _render_heading(title)
        if rendered is None:
            unsupported.append(title)
            continue
        slug = _slug(rendered)
        emitted, count = slug, 0
        while emitted in used_ids:
            count += 1
            emitted = f"{slug}-{count}"
        used_ids.add(emitted)
        for key in {unicodedata.normalize("NFC", title).casefold(), unicodedata.normalize("NFC", rendered).casefold()}:
            result.setdefault(key, []).append(emitted)
    return result, used_ids, unsupported


class _HtmlTags(HTMLParser):
    """Locate active tags without interpreting tag-like text in script/style data."""

    def __init__(self, text: str) -> None:
        super().__init__(convert_charrefs=True)
        self.offsets = [0]
        self.tags: list[tuple[str, int, int]] = []
        self.raw_spans: list[tuple[int, int]] = []
        self.raw_start: tuple[str, int] | None = None
        for match in re.finditer("\n", text):
            self.offsets.append(match.end())
        self.feed(text)
        self.close()
        if self.raw_start:
            self.raw_spans.append((self.raw_start[1], len(text)))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line, column = self.getpos()
        start = self.offsets[line - 1] + column
        end = start + len(self.get_starttag_text() or "")
        self.tags.append((tag, start, end))
        if tag in ("script", "style"):
            self.raw_start = (tag, start)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if self.raw_start and self.raw_start[0] == tag:
            line, column = self.getpos()
            self.raw_spans.append((self.raw_start[1], self.offsets[line - 1] + column))
            self.raw_start = None


def _html_context(visible: str) -> _HtmlTags:
    """Hide Markdown destinations before HTML tokenization.

    A destination such as ``<assets/photo.png>`` is Markdown syntax, even
    though HTMLParser alone accepts it as a tag. Keep link-label content
    available so genuine clickable HTML images still get discovered.
    """
    _definitions, spans = links._reference_definitions(visible)
    for pattern in (links.MARKDOWN_LINK_RE, links.MARKDOWN_IMAGE_RE):
        for match in pattern.finditer(visible):
            label_end = _label_end(visible, match.start(), match.end())
            assert label_end is not None
            spans.append((label_end, match.end()))
    return _HtmlTags(_mask_ranges(visible, spans))


def _explicit_html_anchors(text: str, parser: _HtmlTags) -> set[str]:
    anchors: set[str] = set()
    for tag, start, end in parser.tags:
        for match in HTML_ATTRIBUTE.finditer(text[start:end]):
            name, raw = match.group("name").lower(), match.group("value")
            if name == "id" or (tag == "a" and name == "name"):
                value = html.unescape(raw[1:-1] if raw.startswith(('"', "'")) else raw)
                if value:
                    anchors.add(value)
    return anchors


def _used_reference_targets(visible: str) -> set[str]:
    """Include reference images nested inside inline/reference link labels."""
    ref_view = re.sub(r"(?<!\\)!\[", " [", visible)
    targets = set(links._reference_link_targets(ref_view))
    definitions, definition_spans = links._reference_definitions(visible)
    spans = list(definition_spans)
    for pattern in (links.MARKDOWN_LINK_RE, links.MARKDOWN_IMAGE_RE):
        for match in pattern.finditer(visible):
            end = _label_end(visible, match.start(), match.end())
            assert end is not None
            spans.append((end, match.end()))
    labels = _mask_ranges(visible, spans)
    for match in re.finditer(r"!\[", labels):
        if links._is_escaped(labels, match.start()) or labels.startswith("![[", match.start()):
            continue
        start = match.start() + 1
        end = links._reference_label_end(labels, start, allow_nested=True)
        if end is None:
            continue
        if end + 1 < len(visible) and visible[end + 1] == "(":
            continue
        key = links._normalize_reference_label(labels[start + 1:end])
        if end + 1 < len(labels) and labels[end + 1] == "[":
            second_end = links._reference_label_end(labels, end + 1, allow_nested=False)
            if second_end is None:
                continue
            key = links._normalize_reference_label(labels[end + 2:second_end]) or key
        if key in definitions:
            targets.add(definitions[key])
    return targets


def _checked_output(source: Path, output: Path) -> Path:
    output = Path(os.path.abspath(output.expanduser()))
    ancestor = output.parent
    missing: list[str] = []
    while not os.path.lexists(ancestor):
        missing.append(ancestor.name)
        ancestor = ancestor.parent
    ancestor = ensure_safe_directory(ancestor, create=False)
    parent = ancestor.joinpath(*reversed(missing))
    output = parent / output.name
    if os.path.lexists(output):
        raise ValueError("output already exists; choose a new directory")
    if output == source or source in output.parents or output in source.parents:
        raise ValueError("source and output directories must not overlap")
    return output


def _raise_walk_error(error: OSError) -> None:
    raise error


class Exporter:
    def __init__(self, source: Path, profile: str) -> None:
        self.root = source
        self.profile = profile
        self.native = profile in ("obsidian", "logseq-file")
        self.files: dict[str, Path] = {}
        self.notes: dict[str, str] = {}
        self.visible: dict[str, str] = {}
        self.anchors: dict[str, dict[str, list[str]]] = {}
        self.heading_ids: dict[str, set[str]] = {}
        self.html_contexts: dict[str, _HtmlTags] = {}
        self.explicit_anchors: dict[str, set[str]] = {}
        self.assets: set[str] = set()
        self.diagnostics: list[dict] = []
        self.total_bytes = 0
        self.converted = 0
        self.normalized = 0

    def issue(self, file: str, code: str, message: str, *, position: int = 0,
              target: str | None = None, candidates: list[str] | None = None) -> None:
        item: dict = {"file": file, "line": self.notes.get(file, "").count("\n", 0, position) + 1,
                      "code": code, "message": message}
        if target is not None:
            item["target"] = target
        if candidates:
            item["candidates"] = sorted(candidates)
        if item not in self.diagnostics:
            self.diagnostics.append(item)

    def read(self, path: Path, limit: int) -> bytes:
        data = read_bytes_no_follow(path, max_bytes=min(limit, MAX_TOTAL_BYTES - self.total_bytes))
        self.total_bytes += len(data)
        return data

    def scan(self) -> None:
        entry_count = 0
        for directory, dirs, names in os.walk(self.root, followlinks=False, onerror=_raise_walk_error):
            dirs.sort()
            names.sort()
            retained = []
            for name in dirs + names:
                if name.startswith("."):
                    continue
                entry_count += 1
                if entry_count > MAX_ENTRIES:
                    raise ValueError(f"source exceeds the {MAX_ENTRIES} entry limit")
                path = Path(directory) / name
                relative = path.relative_to(self.root).as_posix()
                mode = path.lstat().st_mode
                if stat.S_ISLNK(mode):
                    self.issue(relative, "symlink-skipped", "Copy the intended file into the source tree as a regular file.")
                elif stat.S_ISDIR(mode):
                    retained.append(name)
                elif stat.S_ISREG(mode):
                    self.files[relative] = path
                else:
                    self.issue(relative, "special-file-skipped", "Only regular note and attachment files can be exported.")
            dirs[:] = retained
        for relative, path in sorted(self.files.items()):
            if path.suffix.lower() not in NOTE_SUFFIXES:
                continue
            text = self.read(path, MAX_NOTE_BYTES).decode("utf-8")
            self.notes[relative] = text
            visible, unclosed = _visible_text(text)
            self.visible[relative] = visible
            parser = _html_context(visible)
            self.html_contexts[relative] = parser
            self.explicit_anchors[relative] = _explicit_html_anchors(text, parser)
            headings, ids, unsupported = _headings(text, visible)
            self.anchors[relative], self.heading_ids[relative] = headings, ids
            if not self.native:
                for heading in unsupported:
                    self.issue(relative, "unsupported-heading-markup", "This heading uses markup outside the exporter’s supported inline subset; verify its rendered anchor in the destination.", target=heading)
            if unclosed:
                self.issue(relative, "unclosed-code-or-math", "Close the fenced code or display-math block before relying on link coverage.")
        if not self.notes:
            raise ValueError("source contains no visible Markdown notes")

    def resolve(self, source: str, path: str, *, wiki: bool, position: int) -> str | None:
        path = unquote(links.unescape_markdown_destination(path))
        if "\\" in path or re.match(r"^[A-Za-z]:", path) or any(ord(c) < 32 for c in path):
            self.issue(source, "unsafe-local-path", "Use an in-source path with forward slashes.", position=position, target=path)
            return None
        if not path:
            return source
        root_relative = path.startswith("/")
        path = path.lstrip("/") if root_relative else path
        parents = [Path()] if root_relative else [Path(source).parent]
        if wiki and not root_relative:
            parents.append(Path())
        candidates: set[str] = set()
        outside = False
        for parent in parents:
            combined = Path(os.path.normpath(str(parent / path)))
            if combined.is_absolute() or (combined.parts and combined.parts[0] == ".."):
                outside = True
                continue
            if any(part.startswith(".") for part in combined.parts):
                continue
            relative = combined.as_posix()
            for candidate in (relative, relative + ".md", relative + ".markdown"):
                if candidate in self.files:
                    candidates.add(candidate)
        if wiki and not root_relative and "/" not in path and path not in (".", ".."):
            candidates.update(name for name in self.files
                              if Path(name).name == path or (name in self.notes and Path(name).stem == path))
        if len(candidates) != 1:
            code = "ambiguous-link" if candidates else "outside-source" if outside else "missing-link"
            self.issue(source, code, "Use an explicit existing in-source file path; unresolved syntax was retained.",
                       position=position, target=path, candidates=list(candidates))
            return None
        selected = next(iter(candidates))
        if selected not in self.notes:
            self.assets.add(selected)
        return selected

    def destination(self, source: str, target: str, fragment: str | None, *, wiki: bool,
                    position: int, embedded: bool = False) -> str | None:
        suffix = ""
        if fragment:
            fragment = unquote(links.unescape_markdown_destination(fragment))
            if self.profile == "notion-import":
                self.issue(source, "notion-anchor-downgraded", "Notion Markdown import does not retain anchors; recreate this navigation after import.",
                           position=position, target=fragment)
            elif fragment.startswith("^") and target in self.notes and not self.native:
                self.issue(source, "block-reference-downgraded", "The exported link opens the page; recreate the source application's block reference if needed.",
                           position=position, target=fragment)
            elif target in self.notes and not self.native:
                keys = self.anchors.get(target, {})
                key = unicodedata.normalize("NFC", fragment).casefold()
                ids = self.heading_ids.get(target, set())
                matches = keys.get(key, [])
                # A Markdown fragment names an emitted ID; a wiki fragment
                # usually names the source heading text. Keep both meanings.
                if (not wiki or not matches) and key in ids:
                    matches = [key]
                if fragment in self.explicit_anchors.get(target, set()):
                    matches = [fragment]
                if len(matches) != 1:
                    self.issue(source, "unresolved-heading", "Use an existing unambiguous heading; unresolved syntax was retained.",
                               position=position, target=fragment, candidates=matches)
                    return None
                suffix = "#" + quote(matches[0], safe="-._~")
            else:
                suffix = "#" + quote(fragment, safe="-._~")
        if embedded and target in self.notes and not self.native:
            self.issue(source, "note-transclusion-downgraded", "The export contains a page link; embedded note content is not flattened or duplicated.",
                       position=position, target=target)
        relative = os.path.relpath(target, str(Path(source).parent)).replace(os.sep, "/")
        return quote(relative, safe="/-._~") + suffix

    def markdown_target(self, source: str, raw: str, position: int) -> str | None:
        target = raw[1:-1] if raw.startswith("<") and raw.endswith(">") else raw
        logseq_page = target.startswith("[[") and target.endswith("]]")
        if logseq_page:
            target = target[2:-2]
        if re.match(r"^(?:file:|[A-Za-z]:[\\/])", target, re.I):
            self.issue(source, "outside-source", "Local machine paths are not copied; use a path inside the source tree.",
                       position=position, target=target)
            return None
        if links.is_external(target):
            return None
        marker = links._unescaped_marker_index(target)
        path = target if marker is None else target[:marker]
        suffix = "" if marker is None else target[marker:]
        query, hashmark, fragment = suffix.partition("#")
        resolved = self.resolve(source, path, wiki=logseq_page, position=position)
        if resolved is None or self.native:
            return None
        destination = self.destination(source, resolved, fragment if hashmark else None,
                                       wiki=logseq_page, position=position)
        if destination is None:
            return None
        # A query is part of the source link, not a filesystem name.
        if query.startswith("?"):
            head, separator, anchor = destination.partition("#")
            destination = head + query + (separator + anchor if separator else "")
        return destination

    def html_resources(self, source: str, replacements: list[tuple[int, int, str]]) -> list[tuple[int, int]]:
        text = self.notes[source]
        parser = self.html_contexts[source]
        occupied = [(start, end) for _tag, start, end in parser.tags] + parser.raw_spans
        for tag, start, end in parser.tags:
            raw_tag = text[start:end]
            for match in HTML_ATTRIBUTE.finditer(raw_tag):
                name, raw = match.group("name").lower(), match.group("value")
                quoted = raw.startswith(('"', "'"))
                value = html.unescape(raw[1:-1] if quoted else raw)
                supported = (tag == "img" and name == "src") or (tag == "a" and name == "href")
                if not supported and name not in ("src", "srcset", "href", "xlink:href", "poster", "data", "background", "style"):
                    continue
                position = start + match.start("value") + int(quoted)
                if name == "style":
                    if not re.search(r"url\s*\(", value, re.I):
                        continue
                    self.issue(source, "html-resource-unhandled", "CSS resource URLs are preserved; package their dependencies or replace them with ordinary image links.", position=position, target=value)
                    continue
                if not supported:
                    if name == "srcset" or (value and not links.is_external(value)):
                        self.issue(source, "html-resource-unhandled", f"HTML {tag}.{name} is preserved but not packaged automatically; use an ordinary image/file link or package its dependencies.", position=position, target=value)
                    continue
                replacement = self.markdown_target(source, value, position)
                if replacement is not None:
                    encoded = html.escape(replacement, quote=True)
                    length = len(raw) - 2 if quoted else len(raw)
                    if encoded != text[position:position + length]:
                        replacements.append((position, position + length, encoded))
                        self.normalized += 1
            if tag == "script" and not self.native:
                self.issue(source, "dynamic-html-script", "Script source is retained without execution; its runtime dependencies and rendered output require separate verification.", position=start)
        for start, end in parser.raw_spans:
            if re.match(r"<style\b", text[start:end], re.I) and re.search(r"url\s*\(", text[start:end], re.I):
                self.issue(source, "html-resource-unhandled", "Stylesheet resource URLs are preserved; package their dependencies before importing.", position=start)
        return occupied

    def extensions(self, source: str) -> bool:
        text, visible = self.notes[source], self.visible[source]
        mirror_properties = [match for match in re.finditer(r"(?m)^\s*\*\s+[^\n:]+::", text)
                             if "::" in visible[match.start():match.end()]]
        db_mirror = bool(re.match(r"\ufeff?id::\s*" + UUID + r"\s*(?:\r?\n|$)", text)
                         and mirror_properties)
        if db_mirror:
            self.issue(source, "logseq-db-mirror-unsupported", "This DB-graph mirror was copied unchanged; use Logseq's DB export/import workflow.")
            return True
        if not self.native:
            for match in re.finditer(r"\(\(" + UUID + r"\)\)|\{\{\s*embed\b[^\r\n]*?\}\}", visible):
                self.issue(source, "logseq-block-or-embed", "Logseq block references and embeds were retained as source; recreate their block relationships in the destination.",
                           position=match.start(), target=match.group())
        if self.profile != "obsidian":
            for pattern, code, message in (
                (r"(?m)^\s*\[![A-Za-z][\w-]*\][+-]?", "obsidian-callout", "Callout source is preserved; convert it to a quote or a native callout in the destination."),
                (r"(?m)(?:^|\s)\^[A-Za-z0-9-]+\s*$", "obsidian-block-id", "Obsidian block IDs remain source text outside Obsidian."),
            ):
                for match in re.finditer(pattern, visible):
                    self.issue(source, code, message, position=match.start())
            fence: tuple[str, int] | None = None
            offset = 0
            cleaned = links._mask_comment_spans(links._mask_yaml_frontmatter(text))
            for line in cleaned.splitlines(keepends=True):
                logical = re.sub(r"^(?: {0,3}>[ \t]?)+", "", line.rstrip("\r\n"))
                logical = re.sub(r"^\s*[-+*]\s+", "", logical)
                match = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", logical)
                if match:
                    token, tail = match.groups()
                    if fence:
                        if token[0] == fence[0] and len(token) >= fence[1] and not tail.strip():
                            fence = None
                    else:
                        fence = (token[0], len(token))
                        if tail.strip().lower() in ("dataview", "dataviewjs", "query"):
                            self.issue(source, "dynamic-query", "The query source is retained as code; its live results require the original application/plugin.", position=offset)
                        if self.profile == "notion-import" and tail.strip().lower() in ("mermaid", "math"):
                            self.issue(source, "notion-rich-content", "Math and diagram source is preserved; verify native block rendering after import.", position=offset)
                offset += len(line)
        if self.profile == "notion-import":
            if links._mask_yaml_frontmatter(text) != text:
                self.issue(source, "notion-frontmatter", "YAML is preserved as source; verify page properties after importing into Notion.")
            before_math = links._mask_comment_spans(links.text_without_code(links._mask_yaml_frontmatter(text)))
            if before_math != visible:
                self.issue(source, "notion-rich-content", "Math and diagram source is preserved; verify native block rendering after import.")
        return False

    def convert(self, source: str) -> bytes:
        text, visible = self.notes[source], self.visible[source]
        if self.extensions(source):
            return text.encode("utf-8")
        replacements: list[tuple[int, int, str]] = []
        occupied = [(match.start(), match.end()) for match in re.finditer(r"\{\{\s*embed\b[^\r\n]*?\}\}", visible)]
        occupied.extend(self.html_resources(source, replacements))
        rendered = _mask_ranges(visible, occupied)
        for pattern in (links.MARKDOWN_LINK_RE, links.MARKDOWN_IMAGE_RE):
            for match in pattern.finditer(rendered):
                occupied.append((match.start(), match.end()))
                label_end = _label_end(visible, match.start(), match.end())
                assert label_end is not None
                start = _skip_separator_space(visible, label_end + 2, match.end())
                assert start is not None
                raw = match.group(1)
                replacement = self.markdown_target(source, raw, start)
                if replacement is not None and replacement != raw:
                    replacements.append((start, start + len(raw), replacement))
                    self.normalized += 1
        definitions, spans = links._reference_definitions(rendered)
        occupied.extend(spans)
        used_targets = _used_reference_targets(rendered)
        for start, end in spans:
            label_start = visible.find("[", start, end)
            label_end = links._reference_label_end(visible, label_start, allow_nested=False)
            if label_end is None:
                continue
            label = links._normalize_reference_label(visible[label_start + 1:label_end])
            dest_start = links._skip_reference_whitespace(visible, label_end + 2)
            parsed = links._reference_destination_end(visible, dest_start)
            if parsed is None or parsed[0] not in used_targets or definitions.get(label) != parsed[0]:
                continue
            raw = visible[dest_start:parsed[1]]
            replacement = self.markdown_target(source, raw, dest_start)
            if replacement is not None and replacement != raw:
                replacements.append((dest_start, parsed[1], replacement))
                self.normalized += 1
        wiki_view = _mask_ranges(visible, occupied)
        for match in WIKI.finditer(wiki_view):
            if links._is_escaped(wiki_view, match.start()):
                continue
            raw = text[match.start(1):match.end(1)]
            target_part, pipe, label = raw.partition("|")
            target_part = target_part.rstrip("\\").strip()
            target, hashmark, fragment = target_part.partition("#")
            if target_part.startswith(("##", "^^")):
                self.issue(source, "dynamic-wiki-query", "Resolve this dynamic lookup to a file before exporting to a different application.",
                           position=match.start(), target=target_part)
                continue
            resolved = self.resolve(source, target, wiki=True, position=match.start())
            if resolved is None or self.native:
                continue
            embedded = match.group().startswith("!")
            destination = self.destination(source, resolved, fragment if hashmark else None,
                                           wiki=True, embedded=embedded, position=match.start())
            if destination is None:
                continue
            image = embedded and Path(resolved).suffix.lower() in IMAGE_SUFFIXES
            if embedded and not image and resolved not in self.notes:
                self.issue(source, "attachment-embed-downgraded", "The attachment is copied and linked; the destination may not support inline embedding.",
                           position=match.start(), target=resolved)
            if image and pipe and re.fullmatch(r"\d+(?:x\d+)?", label.strip()):
                self.issue(source, "image-size-dropped", "Markdown keeps the image; reapply its display dimensions in the destination.",
                           position=match.start(), target=label.strip())
                label = Path(resolved).stem
            elif not pipe:
                label = target_part or Path(source).stem
            label = label.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
            replacements.append((match.start(), match.end(), f"{'!' if image else ''}[{label}]({destination})"))
            self.converted += 1
        for start, end, replacement in sorted(replacements, reverse=True):
            text = text[:start] + replacement + text[end:]
        return text.encode("utf-8")

    def build(self) -> tuple[dict[str, bytes], dict]:
        self.scan()
        payload = {name: self.convert(name) for name in sorted(self.notes)}
        for name in sorted(self.assets):
            payload[name] = self.read(self.files[name], MAX_ASSET_BYTES)
        seen: dict[str, str] = {}
        for name in sorted(payload):
            for end in range(1, len(Path(name).parts) + 1):
                prefix = Path(*Path(name).parts[:end]).as_posix()
                key = unicodedata.normalize("NFC", prefix).casefold()
                if key in seen and seen[key] != prefix:
                    raise ValueError(f"export paths collide on case-insensitive systems: {seen[key]} and {prefix}")
                seen[key] = prefix
        if REPORT_NAME.casefold() in seen:
            raise ValueError(f"source uses the reserved export report path: {REPORT_NAME}")
        diagnostics = sorted(self.diagnostics, key=lambda item: (item["file"], item["line"], item["code"], item.get("target", "")))
        report = {
            "schema_version": 1, "profile": self.profile,
            "status": "needs-review" if diagnostics else "ready", "applied": False,
            "files": [{"source": name, "destination": name, "kind": "note" if name in self.notes else "asset"}
                      for name in sorted(payload)],
            "counts": {"notes": len(self.notes), "assets": len(self.assets),
                       "wiki_links_converted": self.converted, "markdown_links_normalized": self.normalized,
                       "diagnostics": len(diagnostics)},
            "diagnostics": diagnostics,
            "verification": "Local export only; no application import, rendering, or live synchronization was performed.",
        }
        return payload, report


def _publish(output: Path, payload: dict[str, bytes], report: dict) -> None:
    parent = ensure_safe_directory(output.parent, create=True)
    with tempfile.TemporaryDirectory(prefix=".notes-export-", dir=parent) as temporary:
        stage = Path(temporary)
        for relative, data in payload.items():
            path = stage / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(data)
        published = {**report, "applied": True}
        (stage / REPORT_NAME).write_text(json.dumps(published, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        # mkdir is exclusive even if another process creates an empty directory
        # after preflight.  rename(stage, output) alone would overwrite it on Unix.
        output.mkdir()
        created = output.stat()
        try:
            for child in sorted(stage.iterdir()):
                child.rename(output / child.name)
        except BaseException:
            current = output.lstat()
            if (current.st_dev, current.st_ino) == (created.st_dev, created.st_ino):
                shutil.rmtree(output)
            raise
        report["applied"] = True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, metavar="SOURCE_DIR")
    parser.add_argument("--output", type=Path, required=True, metavar="DEST_DIR")
    parser.add_argument("--profile", choices=PROFILES + tuple(ALIASES), default="markdown")
    parser.add_argument("--dry-run", action="store_true", help="Print the planned JSON report without writing files.")
    parser.add_argument("--strict", action="store_true", help="Refuse publication when any diagnostic needs review.")
    args = parser.parse_args(argv)
    links.configure_output_encoding()
    try:
        source = validate_input_root(args.source)
        output = _checked_output(source, args.output)
        payload, report = Exporter(source, ALIASES.get(args.profile, args.profile)).build()
        refused = args.strict and bool(report["diagnostics"])
        if not args.dry_run and not refused:
            _publish(output, payload, report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 2 if refused else 0
    except (OSError, ValueError, UnicodeError) as exc:
        print(json.dumps({"schema_version": 1, "status": "error", "applied": False, "error": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
