#!/usr/bin/env python3
"""Convert legacy .ppt files to .pptx with LibreOffice.

The script is a thin wrapper around LibreOffice/soffice. It does not modify the
source file and writes converted files to an output directory.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import struct
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

try:
    from .extract_legacy_ppt_text import MAX_LEGACY_PPT_INPUT_BYTES, read_cfb_stream
    from .extract_pptx_text import extract_pptx_result
    from .safe_io import (
        atomic_binary_writer,
        ensure_safe_directory,
        ensure_safe_input_directory,
        ensure_safe_input_file,
        ensure_safe_output_path,
        read_bytes_no_follow,
    )
    from .run_with_timeout import run_capture
except ImportError:
    from extract_legacy_ppt_text import MAX_LEGACY_PPT_INPUT_BYTES, read_cfb_stream
    from extract_pptx_text import extract_pptx_result
    from safe_io import (
        atomic_binary_writer,
        ensure_safe_directory,
        ensure_safe_input_directory,
        ensure_safe_input_file,
        ensure_safe_output_path,
        read_bytes_no_follow,
    )
    from run_with_timeout import run_capture


MACOS_SOFFICE = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
WINDOWS_SOFFICE_PATHS = (
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
)
REQUIRED_PPTX_PARTS = {"[Content_Types].xml", "ppt/presentation.xml"}


def soffice_candidates(explicit: str | None = None) -> list[str]:
    candidates = []
    if explicit:
        candidates.append(explicit)
    candidates.extend(["soffice", "soffice.exe", "libreoffice", "libreoffice.exe"])
    candidates.append(MACOS_SOFFICE)
    candidates.extend(WINDOWS_SOFFICE_PATHS)
    return candidates


def find_soffice(explicit: str | None = None) -> str:
    for candidate in soffice_candidates(explicit):
        direct = Path(candidate).expanduser()
        if direct.exists():
            return str(direct)
        found = shutil.which(candidate)
        if found:
            return found

    raise SystemExit(
        "LibreOffice was not found. Install LibreOffice or pass --soffice "
        "with the path to the soffice executable. On Windows this is often "
        r"C:\Program Files\LibreOffice\program\soffice.exe."
    )


def validate_pptx_package(path: Path) -> None:
    """Reject converter output that is not an intact PPTX package."""

    try:
        with ZipFile(path) as archive:
            corrupt = archive.testzip()
            if corrupt is not None:
                raise RuntimeError(f"LibreOffice produced a PPTX with a corrupt ZIP member: {corrupt}")
            missing = sorted(REQUIRED_PPTX_PARTS - set(archive.namelist()))
            if missing:
                raise RuntimeError(
                    "LibreOffice produced a PPTX missing required package parts: "
                    + ", ".join(missing)
                )
    except (BadZipFile, OSError) as exc:
        raise RuntimeError(f"LibreOffice produced an invalid PPTX package: {path}: {exc}") from exc


def _seed_recovery_plan(user: bytes, doc: bytes) -> tuple[int, int]:
    """Recognize a single unencrypted edit with one dense directory (MS-PPT 2.3)."""
    if len(user) < 28 or user[:4] != b"\x00\x00\xf6\x0f" or user[12:16] != b"\x5f\xc0\x91\xe3":
        raise ValueError("unsupported CurrentUserAtom")
    record_size, fixed_size = struct.unpack_from("<II", user, 4)
    if record_size < 20 or record_size + 8 > len(user) or fixed_size != 20:
        raise ValueError("invalid CurrentUserAtom lengths")
    edit = struct.unpack_from("<I", user, 16)[0]
    if edit + 36 != len(doc) or struct.unpack_from("<HHI", doc, edit) != (0, 4085, 28):
        raise ValueError("expected a single final UserEditAtom without extensions")
    previous, directory, root, seed = struct.unpack_from("<4I", doc, edit + 16)
    if previous or root != 1 or seed != 0 or directory + 12 > edit:
        raise ValueError("expected one edit with a zero persistIdSeed")
    version, kind, length, entry = struct.unpack_from("<HHII", doc, directory)
    # Low 20 bits name the first object. High 12 bits count its range.
    count = entry >> 20
    if (
        (version, kind) != (0, 6002)
        or entry & 0xFFFFF != 1
        or count < 2
        or length != 4 + 4 * count
        or directory + 8 + length != edit
    ):
        raise ValueError("expected one contiguous persist directory starting at 1")
    offsets = struct.unpack_from(f"<{count}I", doc, directory + 12)
    slides = 0
    pos = 0
    for index, offset in enumerate(offsets):
        if offset != pos or offset + 8 > directory:
            raise ValueError("unexpected persist object offset")
        version, kind, length = struct.unpack_from("<HHI", doc, offset)
        # Document, Slide, Notes and MainMaster containers only.
        allowed = (1000,) if index == 0 else (1006, 1008, 1016)
        if version != 15 or kind not in allowed:
            raise ValueError("unexpected persist object type")
        slides += int(kind == 1006)
        pos += 8 + length
    if pos != directory or not slides:
        raise ValueError("inconsistent object lengths or no slides")
    return count, slides


def _stage_seed_copy(source: Path, target: Path) -> int:
    """Change one field in a private, temporary copy. Never write to the caller's source."""
    try:
        user = read_cfb_stream(source, "Current User")
        doc = read_cfb_stream(source, "PowerPoint Document")
    except KeyError as exc:
        raise ValueError("missing legacy presentation stream") from exc
    highest, slides = _seed_recovery_plan(user, doc)
    raw = read_bytes_no_follow(source, max_bytes=MAX_LEGACY_PPT_INPUT_BYTES)
    start = raw.find(doc)
    if start < 0 or raw.find(doc, start + 1) != -1:
        raise ValueError("cannot uniquely locate a contiguous PowerPoint Document stream")
    # The final 36-byte UserEditAtom has persistIdSeed at byte 28.
    pos = start + len(doc) - 8
    seed = struct.pack("<I", highest)
    with atomic_binary_writer(target) as out:
        out.write(memoryview(raw)[:pos])
        out.write(seed)
        out.write(memoryview(raw)[pos + 4 :])
    del raw
    if (
        read_cfb_stream(target, "Current User") != user
        or read_cfb_stream(target, "PowerPoint Document") != doc[:-8] + seed + doc[-4:]
    ):
        raise ValueError("temporary stream verification failed")
    print(
        f"Recovery copy only: persistIdSeed 0 -> {highest}. "
        f"Check {slides} slides, including figures and formulas, against the source.",
        file=sys.stderr,
    )
    return slides


def convert_one(path: Path, out_dir: Path, soffice: str, *, recover_zero_seed: bool = False) -> Path:
    path = ensure_safe_input_file(path)
    if path.suffix.lower() != ".ppt":
        raise ValueError(f"expected a .ppt file, got: {path}")

    out_dir = ensure_safe_directory(out_dir, create=True)
    expected = ensure_safe_output_path(out_dir / f"{path.stem}.pptx", create_parent=False)
    with tempfile.TemporaryDirectory(prefix=".ppt-convert-", dir=out_dir) as staging_name:
        staging_dir = Path(staging_name)
        staged = staging_dir / expected.name
        input_path = path
        expected_slides = None
        if recover_zero_seed:
            input_path = staging_dir / path.name
            expected_slides = _stage_seed_copy(path, input_path)
        cmd = [
            soffice,
            "--headless",
            "--convert-to",
            "pptx",
            "--outdir",
            str(staging_dir),
            str(input_path),
        ]
        result = run_capture(cmd, 180, f"LibreOffice conversion: {path.name}")
        stdout = result.stdout.decode("utf-8", errors="replace")
        stderr = result.stderr.decode("utf-8", errors="replace")
        if result.timed_out:
            raise RuntimeError(
                "LibreOffice conversion timed out after 180 seconds\n"
                f"command: {' '.join(cmd)}\nstdout: {stdout}\nstderr: {stderr}"
            )
        if result.returncode != 0:
            raise RuntimeError(
                "LibreOffice conversion failed\n"
                f"command: {' '.join(cmd)}\n"
                f"stdout: {stdout}\n"
                f"stderr: {stderr}"
            )

        staged = ensure_safe_output_path(staged, create_parent=False)
        if not staged.exists():
            raise RuntimeError(
                f"LibreOffice finished without producing expected output {expected.name}. "
                f"stdout: {stdout}\nstderr: {stderr}"
            )
        validate_pptx_package(staged)
        if expected_slides is not None:
            extracted = extract_pptx_result(staged)
            if extracted.partial or extracted.slide_count != expected_slides:
                raise RuntimeError(f"cannot verify recovered slide count (expected {expected_slides})")
        with staged.open("rb") as converted, atomic_binary_writer(expected) as output:
            shutil.copyfileobj(converted, output)

    return ensure_safe_output_path(expected, create_parent=False)


def iter_inputs(input_path: Path) -> list[Path]:
    if input_path.is_dir():
        input_path = ensure_safe_input_directory(input_path)
        return sorted(
            ensure_safe_input_file(path)
            for path in input_path.iterdir()
            if not path.is_symlink()
            and path.is_file()
            and path.suffix.casefold() == ".ppt"
        )
    return [input_path]


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert .ppt files to .pptx.")
    parser.add_argument("input", type=Path, help="A .ppt file or directory")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("converted_pptx"),
        help="Directory for converted .pptx files",
    )
    parser.add_argument("--soffice", help="Path to LibreOffice soffice binary")
    parser.add_argument(
        "--recover-zero-seed",
        action="store_true",
        help="Try a temporary copy for one .ppt with a zero persistIdSeed and a single simple edit.",
    )
    args = parser.parse_args()
    if args.recover_zero_seed and args.input.is_dir():
        parser.error("--recover-zero-seed accepts one .ppt file only")

    soffice = find_soffice(args.soffice)
    inputs = iter_inputs(args.input)
    if not inputs:
        parser.error(f"no .ppt files found in {args.input}")

    for path in inputs:
        converted = convert_one(path, args.out_dir, soffice, recover_zero_seed=args.recover_zero_seed)
        print(converted)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
