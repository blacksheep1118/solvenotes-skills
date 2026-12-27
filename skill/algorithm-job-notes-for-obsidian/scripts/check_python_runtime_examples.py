#!/usr/bin/env python3
"""List note fences, inspect marked Python examples or run them after review."""

from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
import hashlib
import importlib.metadata
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

try:
    from .run_with_timeout import run_capture
    from .safe_io import read_bytes_no_follow, validate_input_root
except ImportError:
    from run_with_timeout import run_capture
    from safe_io import read_bytes_no_follow, validate_input_root


MARKER_PREFIX = "<!-- runnable: python-e2e"
MARKER_RE = re.compile(
    r"<!--\s*runnable:\s*python-e2e\s+"
    r"requires=([a-z0-9_.-]+(?:,[a-z0-9_.-]+)*)\s*-->\s*$",
    re.IGNORECASE,
)
FENCE_OPEN_RE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})[^\r\n]*$")
PYTHON_FENCE_OPEN_RE = re.compile(
    r"^[ ]{0,3}(`{3,})[ \t]*(?:python|python3|py)"
    r"(?:[ \t]+[^\r\n]*)?[ \t]*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class RuntimeRequirement:
    import_name: str | None
    distribution: str | None
    minimum: str | None = None


REQUIREMENTS = {
    "python": RuntimeRequirement(None, None, "3.10"),
    "numpy": RuntimeRequirement("numpy", "numpy"),
    "torch": RuntimeRequirement("torch", "torch"),
    "onnx": RuntimeRequirement("onnx", "onnx"),
    "onnxruntime": RuntimeRequirement("onnxruntime", "onnxruntime"),
    "onnxscript": RuntimeRequirement("onnxscript", "onnxscript"),
    "pyspark": RuntimeRequirement("pyspark", "pyspark"),
    "java17": RuntimeRequirement(None, None, "17"),
}
RUNTIME_REQUIREMENTS_PATH = Path(__file__).resolve().parents[1] / "requirements-runtime.txt"
EXACT_REQUIREMENT_RE = re.compile(r"^([A-Za-z0-9_.-]+)==(\S+)$")
PASSTHROUGH_ENVIRONMENT = (
    "PATH",
    "JAVA_HOME",
    "LANG",
    "LC_ALL",
    "LC_CTYPE",
    "SYSTEMROOT",
    "WINDIR",
    "COMSPEC",
    "PATHEXT",
)


def positive_timeout(value: str) -> float:
    timeout = float(value)
    if not math.isfinite(timeout) or timeout <= 0:
        raise argparse.ArgumentTypeError("timeout must be a finite number greater than zero")
    return timeout


def version_tuple(value: str) -> tuple[int, ...]:
    match = re.match(r"^(\d+(?:\.\d+)*)", value)
    return tuple(int(part) for part in match.group(1).split(".")) if match else ()


def normalize_distribution_name(value: str) -> str:
    return re.sub(r"[-_.]+", "-", value).lower()


def exact_version_matches(installed: str, expected: str) -> bool:
    """Apply PEP 440 local-version semantics for one exact public pin."""
    candidate = installed if "+" in expected else installed.split("+", 1)[0]
    return candidate == expected


def exact_requirement_versions(path: Path = RUNTIME_REQUIREMENTS_PATH) -> dict[str, str]:
    pins: dict[str, str] = {}
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = EXACT_REQUIREMENT_RE.fullmatch(line)
        if match is None:
            raise ValueError(f"{path}:{line_number}: expected one exact plain name==version pin")
        name = normalize_distribution_name(match.group(1))
        if name in pins:
            raise ValueError(f"{path}:{line_number}: duplicate requirement {name}")
        pins[name] = match.group(2)
    return pins


def fence_end(
    lines: list[str], start: int, delimiter: str, *, strict_indent: bool = False
) -> int | None:
    character = delimiter[0]
    minimum_length = len(delimiter)
    for index in range(start + 1, len(lines)):
        raw = lines[index].rstrip("\r\n")
        if strict_indent and not re.fullmatch(r" {0,3}[`~]+[ \t]*", raw):
            continue
        candidate = raw.strip()
        if len(candidate) >= minimum_length and set(candidate) == {character}:
            return index
    return None


def list_fences(root: Path, note: Path) -> int:
    """List literal top-level fences in one saved note without loading examples."""
    if note.anchor or ".." in note.parts or note.suffix.casefold() != ".md":
        print("expected a relative Markdown file under --root", file=sys.stderr)
        return 2
    try:
        data = read_bytes_no_follow(validate_input_root(root) / note)
        text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    except (OSError, ValueError) as error:
        print(f"cannot read review input: {error}", file=sys.stderr)
        return 2

    lines = text.split("\n")
    blocks = []
    failures = []
    next_line = 0
    for index, line in enumerate(lines):
        if index < next_line:
            continue
        match = FENCE_OPEN_RE.fullmatch(line)
        if match is None:
            continue
        delimiter = match.group(1)
        info = line[match.end(1) :].strip()
        if delimiter[0] == "`" and "`" in info:
            continue
        language = info.split(maxsplit=1)[0].casefold() if info else ""
        if language and not re.fullmatch(r"[a-z0-9_+.#-]{1,64}", language):
            language = "other"
        end = fence_end(lines, index, delimiter, strict_indent=True)
        if end is None:
            failures.append(f"unclosed fence on line {index + 1}")
            break
        body = "".join(row + "\n" for row in lines[index + 1 : end])
        blocks.append({
            "language": language,
            "line": index + 1,
            "end": end + 1,
            "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        })
        next_line = end + 1

    print(json.dumps({
        "note": note.as_posix(),
        "fences": blocks,
        "executed": 0,
        "errors": failures,
    }))
    return int(bool(failures))


def parse_runtime_markdown(
    text: str,
) -> tuple[list[tuple[int, str]], list[tuple[int, str, tuple[str, ...]]]]:
    issues: list[tuple[int, str]] = []
    blocks: list[tuple[int, str, tuple[str, ...]]] = []
    lines = text.splitlines(keepends=True)
    index = 0
    while index < len(lines):
        line = lines[index].rstrip("\r\n")
        if MARKER_PREFIX in line.lower():
            marker = MARKER_RE.fullmatch(line.strip())
            if marker is None:
                issues.append(
                    (
                        index + 1,
                        "invalid python-e2e marker; expected "
                        "<!-- runnable: python-e2e requires=name[,name...] -->",
                    )
                )
                index += 1
                continue
            next_index = index + 1
            if next_index >= len(lines):
                issues.append((index + 1, "python-e2e marker is not followed by a Python fence"))
                index += 1
                continue
            opening = PYTHON_FENCE_OPEN_RE.fullmatch(
                lines[next_index].rstrip("\r\n")
            )
            if opening is None:
                issues.append(
                    (index + 1, "python-e2e marker must immediately precede a Python fence")
                )
                index += 1
                continue
            end = fence_end(lines, next_index, opening.group(1))
            if end is None:
                issues.append((next_index + 1, "marked Python fence is not closed"))
                break
            requirements = tuple(marker.group(1).lower().split(","))
            blocks.append(
                (next_index + 1, "".join(lines[next_index + 1 : end]), requirements)
            )
            index = end + 1
            continue

        fence = FENCE_OPEN_RE.fullmatch(line)
        if fence is not None:
            end = fence_end(lines, index, fence.group(1))
            index = len(lines) if end is None else end + 1
            continue
        index += 1
    return issues, blocks


def marker_issues(text: str) -> list[tuple[int, str]]:
    issues, _blocks = parse_runtime_markdown(text)
    return issues


def marked_blocks(text: str) -> list[tuple[int, str, tuple[str, ...]]]:
    _issues, blocks = parse_runtime_markdown(text)
    return blocks


def java_version() -> tuple[str | None, str | None]:
    java = shutil.which("java")
    if java is None:
        return None, "java17: java command is missing; install Java 17+ and set JAVA_HOME/PATH"
    result = run_capture([java, "-version"], 15, "java version")
    detail = (result.stderr or result.stdout).decode("utf-8", errors="replace").strip()
    if result.returncode:
        return None, f"java17: java -version exited {result.returncode}: {detail}"
    match = re.search(r'version\s+"((?:1\.)?\d+(?:\.\d+)*)', detail)
    if match is None:
        return None, f"java17: cannot parse java -version output: {detail}"
    version = match.group(1)
    major = int(version.split(".")[1] if version.startswith("1.") else version.split(".")[0])
    if major < 17:
        return version, f"java17: Java >=17 required (found {version})"
    return version, None


def probe_requirement(name: str) -> tuple[str | None, str | None]:
    requirement = REQUIREMENTS.get(name)
    if requirement is None:
        return None, f"unknown runtime requirement: {name}"
    if name == "java17":
        return java_version()
    if name == "python":
        version = ".".join(str(part) for part in sys.version_info[:3])
        assert requirement.minimum is not None
        if version_tuple(version) < version_tuple(requirement.minimum):
            return version, f"{name}: version >={requirement.minimum} required (found {version})"
        return version, None
    else:
        assert requirement.import_name is not None
        assert requirement.distribution is not None
        if importlib.util.find_spec(requirement.import_name) is None:
            return None, f"{name}: Python module {requirement.import_name!r} is missing"
        try:
            version = importlib.metadata.version(requirement.distribution)
        except importlib.metadata.PackageNotFoundError:
            return None, f"{name}: distribution {requirement.distribution!r} is missing"
    try:
        pinned_versions = exact_requirement_versions()
    except (OSError, ValueError) as exc:
        return version, f"runtime requirement pins are invalid: {exc}"
    distribution = normalize_distribution_name(requirement.distribution)
    expected = pinned_versions.get(distribution)
    if expected is None:
        return version, f"{name}: distribution {distribution!r} has no exact runtime pin"
    if not exact_version_matches(version, expected):
        return version, f"{name}: version =={expected} required (found {version})"
    return version, None


def runtime_environment(temp_root: Path) -> dict[str, str]:
    environment = {
        name: os.environ[name]
        for name in PASSTHROUGH_ENVIRONMENT
        if name in os.environ
    }
    home = temp_root / "home"
    cache = temp_root / "cache"
    home.mkdir()
    cache.mkdir()
    environment["HOME"] = str(home)
    environment["USERPROFILE"] = str(home)
    environment["XDG_CACHE_HOME"] = str(cache)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["PYTHONSAFEPATH"] = "1"
    environment["PYTHONNOUSERSITE"] = "1"
    environment["PYSPARK_DRIVER_PYTHON"] = sys.executable
    environment["PYSPARK_PYTHON"] = sys.executable
    environment["SPARK_LOCAL_IP"] = "127.0.0.1"
    environment["NO_PROXY"] = "127.0.0.1,localhost"
    environment["SPARK_LOCAL_DIRS"] = str(temp_root / "spark-local")
    environment["TMPDIR"] = str(temp_root / "tmp")
    environment["TEMP"] = str(temp_root / "tmp")
    environment["TMP"] = str(temp_root / "tmp")
    (temp_root / "spark-local").mkdir()
    (temp_root / "tmp").mkdir()
    return environment


def diagnostic_tail(payload: bytes, limit: int = 3000) -> str:
    return payload.decode("utf-8", errors="replace").strip()[-limit:]


def reports_skip(payload: bytes) -> bool:
    """Recognize an explicit status line without decoding or echoing the reason."""
    for raw in payload.splitlines():
        line = raw.strip(b" \t")
        if line == b"SKIP" or line.startswith(b"SKIP:"):
            return True
    return False


def numeric_input_sites(tree: ast.AST) -> list[tuple[int, str]]:
    """Index review sites, including guarded ones. Never evaluate expressions."""
    modules = {"numpy", "numbers"}
    imports: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in modules:
                    imports[alias.asname or alias.name] = alias.name
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module in modules:
            for alias in node.names:
                imports[alias.asname or alias.name] = f"{node.module}.{alias.name}"

    def name(expr: ast.AST) -> str:
        if isinstance(expr, ast.Name):
            return imports.get(expr.id, expr.id)
        if isinstance(expr, ast.Attribute) and isinstance(expr.value, ast.Name):
            return f"{imports.get(expr.value.id, expr.value.id)}.{expr.attr}"
        return ""

    broad_types = {
        "numpy.integer", "numpy.signedinteger", "numpy.number",
        "numbers.Integral", "numbers.Real", "numbers.Rational",
        "numbers.Complex", "numbers.Number",
    }
    sites: set[tuple[int, str]] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Name, ast.Attribute)) and name(node) in broad_types:
            sites.add((node.lineno, "scalar-type"))
        if not isinstance(node, ast.Call):
            continue
        if name(node.func) in {"numpy.asarray", "numpy.asanyarray", "numpy.array"}:
            index = 1
        elif isinstance(node.func, ast.Attribute) and node.func.attr == "astype":
            index = 0
        else:
            continue
        dtype = next((kw.value for kw in node.keywords if kw.arg == "dtype"), None)
        if dtype is None and len(node.args) > index:
            dtype = node.args[index]
        if dtype is not None and (
            name(dtype) in {"object", "numpy.object_"}
            or isinstance(dtype, ast.Constant) and dtype.value in ("O", "object")
        ):
            sites.add((node.lineno, "object-cast"))
    return sorted(sites)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="notes vault root")
    parser.add_argument("--timeout", type=positive_timeout, default=180.0)
    parser.add_argument(
        "--require-marked",
        action="store_true",
        help="fail when the vault contains no explicit python-e2e blocks",
    )
    parser.add_argument(
        "--fail-on-skip",
        action="store_true",
        help="return a nonzero status if a reviewed example reports SKIP or SKIP:",
    )
    parser.add_argument(
        "--review-numeric-inputs",
        action="store_true",
        help="with --list-marked, locate broad scalar types and explicit object array conversions",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--list-fences",
        type=Path,
        metavar="NOTE",
        help="print a JSON inventory of top-level fences in one root-relative note without execution",
    )
    mode.add_argument(
        "--list-marked",
        action="store_true",
        help="list marked locations and check syntax and requirement names without probes or execution",
    )
    mode.add_argument(
        "--reviewed-local-code",
        action="store_true",
        help="confirm that every marked block was manually reviewed and is trusted",
    )
    args = parser.parse_args(argv)
    if args.review_numeric_inputs and not args.list_marked:
        parser.error("--review-numeric-inputs requires --list-marked")
    if args.fail_on_skip and not args.reviewed_local_code:
        parser.error("--fail-on-skip requires --reviewed-local-code")
    if args.list_fences is not None:
        if args.require_marked:
            parser.error("--require-marked is for the Python marker check")
        return list_fences(args.root, args.list_fences)
    if not args.root.is_dir():
        parser.error("--root must be an existing directory")

    discovered: list[tuple[Path, int, str, tuple[str, ...]]] = []
    failures: list[str] = []
    for path in sorted(args.root.rglob("*.md")):
        if ".obsidian/templates" in path.as_posix():
            continue
        text = path.read_text(encoding="utf-8")
        label = path.relative_to(args.root)
        issues, blocks = parse_runtime_markdown(text)
        for line, issue in issues:
            failures.append(f"{label}:{line}: {issue}")
        for line, code, requirements in blocks:
            discovered.append((path, line, code, requirements))

    if args.require_marked and not discovered:
        failures.append("no explicitly marked python-e2e blocks found")
    if discovered and not args.list_marked and not args.reviewed_local_code:
        failures.append(
            "marked runtime execution requires explicit --reviewed-local-code confirmation"
        )

    for path, line, code, requirements in discovered:
        label = f"{path.relative_to(args.root)}:{line}"
        if args.list_marked:
            print(f"REVIEW {label} requirements={','.join(requirements)}")
            for name in sorted(set(requirements).difference(REQUIREMENTS)):
                failures.append(f"{label}: unknown runtime requirement: {name}")
        if len(requirements) != len(set(requirements)):
            failures.append(f"{label}: duplicate runtime requirement")
        try:
            tree = ast.parse(code, filename=label, type_comments=True)
            # Parsing alone accepts statements such as a module-level return.
            compile(tree, label, "exec", dont_inherit=True)
            if args.review_numeric_inputs:
                for offset, kind in numeric_input_sites(tree):
                    print(f"INPUT {path.relative_to(args.root)}:{line + offset} check={kind}")
        except SyntaxError as error:
            failures.append(f"{label}: {error.msg} (line {error.lineno})")
        except (ValueError, OverflowError) as error:
            failures.append(f"{label}: {error}")

    if args.list_marked:
        print(
            "python_runtime_inventory "
            f"marked_blocks={len(discovered)} executed=0 failures={len(failures)}"
        )
        for failure in failures:
            print(f"FAIL {failure}")
        return 1 if failures else 0

    required_names = sorted(
        {name for _path, _line, _code, requirements in discovered for name in requirements}
    )
    versions: dict[str, str] = {}
    for name in required_names:
        version, issue = probe_requirement(name)
        if version is not None:
            versions[name] = version
        if issue is not None:
            failures.append(issue)

    for name, version in sorted(versions.items()):
        print(f"python_runtime_dependency name={name} version={version}")

    executed = 0
    skipped = 0
    if not failures:
        with tempfile.TemporaryDirectory(prefix="solvenotes-python-e2e-") as temporary:
            root = Path(temporary)
            for index, (path, line, code, requirements) in enumerate(discovered, 1):
                example_root = root / f"example-{index}"
                example_root.mkdir()
                source = example_root / "example.py"
                source.write_text(code, encoding="utf-8")
                label = f"{path.relative_to(args.root)}:{line}"
                result = run_capture(
                    [sys.executable, "-I", str(source)],
                    args.timeout,
                    f"python-e2e {label}",
                    cwd=example_root,
                    env=runtime_environment(example_root),
                )
                if result.timed_out:
                    failures.append(f"{label}: runtime timeout")
                    continue
                if result.stdout_limit_exceeded or result.stderr_limit_exceeded:
                    failures.append(f"{label}: runtime output exceeded safety limit")
                    continue
                if result.returncode:
                    detail = diagnostic_tail(result.stderr or result.stdout)
                    failures.append(f"{label}: runtime exit {result.returncode}\n{detail}")
                    continue
                if reports_skip(result.stdout) or reports_skip(result.stderr):
                    skipped += 1
                    print(f"SKIP {label} requirements={','.join(requirements)}")
                    continue
                executed += 1
                print(
                    f"PASS {label} requirements={','.join(requirements)}"
                )

    print(
        "python_runtime_examples "
        f"marked_blocks={len(discovered)} executed={executed} failures={len(failures)}"
        + (f" skipped={skipped}" if skipped else "")
    )
    for failure in failures:
        print(f"FAIL {failure}")
    return 1 if failures or (args.fail_on_skip and skipped) else 0


if __name__ == "__main__":
    raise SystemExit(main())
