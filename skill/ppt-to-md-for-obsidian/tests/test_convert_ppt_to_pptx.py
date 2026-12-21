from __future__ import annotations

import os
import shutil
import struct
import sys
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from scripts import convert_ppt_to_pptx
from scripts.convert_ppt_to_pptx import convert_one, find_soffice, iter_inputs, soffice_candidates
import scripts.safe_io as safe_io


def write_minimal_pptx(path: Path, marker: str = "fresh") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("ppt/presentation.xml", f"<presentation>{marker}</presentation>")


def staging_directory(command: list[str]) -> Path:
    return Path(command[command.index("--outdir") + 1])


def completed_run(returncode: int = 0, stdout: bytes = b"", stderr: bytes = b""):
    return SimpleNamespace(
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
        timed_out=False,
    )


def test_soffice_candidates_include_cross_platform_names():
    candidates = soffice_candidates("/custom/soffice")

    assert candidates[0] == "/custom/soffice"
    assert "soffice" in candidates
    assert "soffice.exe" in candidates
    assert "libreoffice" in candidates
    assert "libreoffice.exe" in candidates
    assert "/Applications/LibreOffice.app/Contents/MacOS/soffice" in candidates
    assert r"C:\Program Files\LibreOffice\program\soffice.exe" in candidates
    assert r"C:\Program Files (x86)\LibreOffice\program\soffice.exe" in candidates


def test_find_soffice_prefers_explicit_existing_path(tmp_path: Path):
    executable = tmp_path / "soffice"
    executable.write_text("# fake soffice\n", encoding="utf-8")

    assert find_soffice(str(executable)) == str(executable)


def test_find_soffice_uses_path_lookup(monkeypatch: pytest.MonkeyPatch):
    def fake_which(candidate: str) -> str | None:
        if candidate == "soffice.exe":
            return r"C:\LibreOffice\program\soffice.exe"
        return None

    monkeypatch.setattr(shutil, "which", fake_which)

    assert find_soffice() == r"C:\LibreOffice\program\soffice.exe"


def test_iter_inputs_finds_case_variant_legacy_ppt_extensions(tmp_path: Path) -> None:
    (tmp_path / "lower.ppt").write_bytes(b"legacy")
    (tmp_path / "UPPER.PPT").write_bytes(b"legacy")
    (tmp_path / "MiXeD.PpT").write_bytes(b"legacy")
    (tmp_path / "already.pptx").write_bytes(b"modern")
    (tmp_path / "directory.ppt").mkdir()
    outside = tmp_path / "outside.bin"
    outside.write_bytes(b"external legacy")
    (tmp_path / "linked.ppt").symlink_to(outside)

    assert {path.name for path in iter_inputs(tmp_path)} == {
        "lower.ppt",
        "UPPER.PPT",
        "MiXeD.PpT",
    }


def test_convert_one_rejects_explicit_source_symlink(tmp_path: Path) -> None:
    source = tmp_path / "source.ppt"
    source.write_bytes(b"legacy")
    alias = tmp_path / "alias.ppt"
    alias.symlink_to(source)

    with pytest.raises(ValueError, match="input path is a symlink"):
        convert_one(alias, tmp_path / "out", "soffice")


def test_convert_one_rejects_successful_noop_with_stale_expected_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "lecture.ppt"
    source.write_bytes(b"legacy")
    out_dir = tmp_path / "converted"
    out_dir.mkdir()
    expected = out_dir / "lecture.pptx"
    expected.write_bytes(b"stale")
    monkeypatch.setattr(
        convert_ppt_to_pptx,
        "run_capture",
        lambda *args, **kwargs: completed_run(),
    )

    with pytest.raises(RuntimeError, match="without producing"):
        convert_one(source, out_dir, "soffice")

    assert expected.read_bytes() == b"stale"


def test_convert_one_rejects_expected_output_symlink_before_running_converter(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "lecture.ppt"
    source.write_bytes(b"legacy")
    out_dir = tmp_path / "converted"
    out_dir.mkdir()
    sentinel = tmp_path / "sentinel.pptx"
    sentinel.write_bytes(b"sentinel")
    (out_dir / "lecture.pptx").symlink_to(sentinel)
    called = False

    def fake_run(*args, **kwargs):
        nonlocal called
        called = True
        return completed_run()

    monkeypatch.setattr(convert_ppt_to_pptx, "run_capture", fake_run)

    with pytest.raises(ValueError, match="symlink"):
        convert_one(source, out_dir, "soffice")

    assert called is False
    assert sentinel.read_bytes() == b"sentinel"


def test_convert_one_ignores_unrelated_output_symlink(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "lecture.ppt"
    source.write_bytes(b"legacy")
    out_dir = tmp_path / "converted"
    out_dir.mkdir()
    sentinel = tmp_path / "sentinel.pptx"
    sentinel.write_bytes(b"sentinel")
    (out_dir / "other.pptx").symlink_to(sentinel)

    def fake_run(command: list[str], *_args, **_kwargs):
        write_minimal_pptx(staging_directory(command) / "lecture.pptx")
        return completed_run()

    monkeypatch.setattr(convert_ppt_to_pptx, "run_capture", fake_run)

    converted = convert_one(source, out_dir, "soffice")

    assert converted == out_dir / "lecture.pptx"
    assert sentinel.read_bytes() == b"sentinel"


def test_convert_one_atomically_replaces_hardlink_without_mutating_external_inode(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "lecture.ppt"
    source.write_bytes(b"legacy")
    out_dir = tmp_path / "converted"
    out_dir.mkdir()
    sentinel = tmp_path / "sentinel.pptx"
    sentinel.write_bytes(b"sentinel")
    expected = out_dir / "lecture.pptx"
    os.link(sentinel, expected)

    def fake_run(command: list[str], *_args, **_kwargs):
        write_minimal_pptx(staging_directory(command) / "lecture.pptx")
        return completed_run()

    monkeypatch.setattr(convert_ppt_to_pptx, "run_capture", fake_run)

    converted = convert_one(source, out_dir, "soffice")

    assert converted == expected
    assert sentinel.read_bytes() == b"sentinel"
    assert expected.stat().st_ino != sentinel.stat().st_ino
    with ZipFile(expected) as archive:
        assert "ppt/presentation.xml" in archive.namelist()


def test_convert_one_rejects_invalid_staged_package_and_preserves_existing_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "lecture.ppt"
    source.write_bytes(b"legacy")
    out_dir = tmp_path / "converted"
    out_dir.mkdir()
    expected = out_dir / "lecture.pptx"
    expected.write_bytes(b"original")

    def fake_run(command: list[str], *_args, **_kwargs):
        (staging_directory(command) / "lecture.pptx").write_bytes(b"not a PPTX")
        return completed_run()

    monkeypatch.setattr(convert_ppt_to_pptx, "run_capture", fake_run)

    with pytest.raises(RuntimeError, match="invalid PPTX package"):
        convert_one(source, out_dir, "soffice")

    assert expected.read_bytes() == b"original"


def test_convert_one_does_not_return_unrelated_changed_pptx(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "lecture.ppt"
    source.write_bytes(b"legacy")
    out_dir = tmp_path / "converted"
    out_dir.mkdir()
    unrelated = out_dir / "unrelated.pptx"
    unrelated.write_bytes(b"old")

    def fake_run(command: list[str], *_args, **_kwargs):
        unrelated.write_bytes(b"changed")
        write_minimal_pptx(staging_directory(command) / "unrelated.pptx")
        return completed_run()

    monkeypatch.setattr(convert_ppt_to_pptx, "run_capture", fake_run)

    with pytest.raises(RuntimeError, match="expected output lecture.pptx"):
        convert_one(source, out_dir, "soffice")

    assert unrelated.read_bytes() == b"changed"
    assert not (out_dir / "lecture.pptx").exists()


def test_convert_one_publish_failure_preserves_existing_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    if not safe_io._supports_dir_fd():
        pytest.skip("directory-relative file operations are unavailable")
    source = tmp_path / "lecture.ppt"
    source.write_bytes(b"legacy")
    out_dir = tmp_path / "converted"
    out_dir.mkdir()
    expected = out_dir / "lecture.pptx"
    expected.write_bytes(b"original")

    def fake_run(command: list[str], *_args, **_kwargs):
        write_minimal_pptx(staging_directory(command) / "lecture.pptx")
        return completed_run()

    monkeypatch.setattr(convert_ppt_to_pptx, "run_capture", fake_run)
    monkeypatch.setattr(safe_io, "_directory_identity_matches", lambda parent_fd, parent: False)

    with pytest.raises(ValueError, match="parent directory changed"):
        convert_one(source, out_dir, "soffice")

    assert expected.read_bytes() == b"original"
    assert list(out_dir.glob(".lecture.pptx.*.tmp")) == []


def seed_streams():
    # A document followed by two slide containers, one directory and one edit.
    records = b"".join(struct.pack("<HHI", 15, kind, 0) for kind in (1000, 1006, 1006))
    directory = struct.pack("<HHII3I", 0, 6002, 16, (3 << 20) | 1, 0, 8, 16)
    edit = struct.pack("<HHI7I", 0, 4085, 28, 0, 0, 0, len(records), 1, 0, 1)
    user = struct.pack("<HHI5I", 0, 4086, 20, 20, 0xE391C05F, len(records + directory), 0, 0)
    return user, records + directory + edit


@pytest.mark.parametrize(
    ("stream", "offset", "value"),
    [
        ("user", 12, 0),
        ("user", 4, 24),
        ("user", 16, 0xFFFFFFFF),
        ("doc", -32, 32),
        ("doc", -20, 4),
        ("doc", -16, 65535),
        ("doc", -12, 2),
        ("doc", -8, 3),
        ("doc", 32, (1 << 20) | 1),
        ("doc", 32, (3 << 20) | 2),
        ("doc", 40, 0),
        ("doc", 8, (1017 << 16) | 15),
        ("doc", 20, 8),
    ],
)
def test_recovery_refuses_inconsistent_or_unsupported_records(stream, offset, value):
    user, doc = seed_streams()
    assert convert_ppt_to_pptx._seed_recovery_plan(user, doc) == (3, 2)
    changed = bytearray(user if stream == "user" else doc)
    struct.pack_into("<I", changed, offset, value)
    args = (bytes(changed), doc) if stream == "user" else (user, bytes(changed))
    with pytest.raises(ValueError):
        convert_ppt_to_pptx._seed_recovery_plan(*args)


@pytest.mark.parametrize("case", ["success", "duplicate", "missing", "verify", "short", "normal"])
def test_recovery_uses_private_copy_only(tmp_path, monkeypatch, capsys, case):
    user, doc = seed_streams()
    source = tmp_path / "lesson.ppt"
    original = user + doc
    if case == "duplicate":
        original += doc
    elif case == "missing":
        original = user + b"unknown"
    source.write_bytes(original)
    out = tmp_path / "converted"
    out.mkdir()
    expected = out / "lesson.pptx"
    expected.write_bytes(b"old")
    calls = []

    def stream(path, name):
        assert case != "normal"
        if name == "Current User":
            return user
        if path == source or case == "verify":
            return doc
        return path.read_bytes()[len(user):]

    def run(command, *args):
        path = Path(command[-1])
        calls.append(path)
        if case == "normal":
            assert path == source
        else:
            assert path.parent == staging_directory(command)
            assert path != source and path.name == source.name
            assert path.read_bytes() == original[:-8] + struct.pack("<I", 3) + original[-4:]
        write_minimal_pptx(staging_directory(command) / expected.name)
        return completed_run()

    def extracted(path):
        assert case != "normal"
        return SimpleNamespace(slide_count=1 if case == "short" else 2, partial=False)

    monkeypatch.setattr(convert_ppt_to_pptx, "read_cfb_stream", stream)
    monkeypatch.setattr(convert_ppt_to_pptx, "run_capture", run)
    monkeypatch.setattr(convert_ppt_to_pptx, "extract_pptx_result", extracted)
    if case in ("duplicate", "missing", "verify", "short"):
        with pytest.raises((ValueError, RuntimeError), match="uniquely|verification|slide count"):
            convert_one(source, out, "soffice", recover_zero_seed=True)
        assert expected.read_bytes() == b"old"
    else:
        if case == "normal":
            assert convert_one(source, out, "soffice") == expected
        else:
            assert convert_one(source, out, "soffice", recover_zero_seed=True) == expected
            assert "persistIdSeed 0 -> 3" in capsys.readouterr().err
        assert expected.read_bytes() != b"old"
    assert source.read_bytes() == original
    assert len(calls) == int(case in ("success", "normal", "short"))
    assert list(out.iterdir()) == [expected]


def test_seed_recovery_cli_refuses_directory(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["convert", str(tmp_path), "--recover-zero-seed"])
    with pytest.raises(SystemExit) as exc:
        convert_ppt_to_pptx.main()
    assert exc.value.code == 2 and "one .ppt file" in capsys.readouterr().err
