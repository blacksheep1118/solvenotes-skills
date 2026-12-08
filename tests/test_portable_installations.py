from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
SKILLS = sorted(path.name for path in (ROOT / "skill").iterdir() if (path / "SKILL.md").is_file())
PROFILES = ("markdown", "github", "obsidian", "notion-import", "logseq-file")


@pytest.fixture(scope="module")
def installed_bundle(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path, Path]:
    workspace = tmp_path_factory.mktemp("portable standalone")
    destination = workspace / "技能 packages"
    unrelated = workspace / "unrelated"
    unrelated.mkdir()
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/install_skill.py"), "--all", "--agent", "generic",
         "--destination", str(destination), "--self-check-level", "runtime"],
        cwd=unrelated, text=True, encoding="utf-8", capture_output=True,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    notes = workspace / "学习 notes"
    notes.mkdir()
    (notes / "assets").mkdir()
    (notes / "index.md").write_bytes(
        "# Index\r\n\r\n[[Topic|学习]]\r\n![图](assets/example.svg)\r\n".encode("utf-8")
    )
    (notes / "Topic.md").write_text("# Topic\n\nA useful explanation.\n", encoding="utf-8")
    (notes / "assets/example.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8")
    return destination, notes, unrelated


@pytest.mark.parametrize("skill", SKILLS)
def test_each_independent_skill_exports_all_profiles_from_unrelated_cwd(
    installed_bundle: tuple[Path, Path, Path], skill: str,
) -> None:
    installed, notes, unrelated = installed_bundle
    before = {p.relative_to(notes).as_posix(): p.read_bytes() for p in notes.rglob("*") if p.is_file()}
    for profile in PROFILES:
        output = unrelated.parent / (skill + "-" + profile)
        result = subprocess.run(
            [sys.executable, str(installed / skill / "scripts/export_notes.py"), str(notes),
             "--output", str(output), "--profile", profile, "--strict"],
            cwd=unrelated, capture_output=True, text=True, encoding="utf-8", timeout=30,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
        assert result.returncode == 0, result.stdout + result.stderr
        report = json.loads(result.stdout)
        assert report["status"] == "ready" and report["applied"]
        assert report["counts"]["notes"] == 2 and report["counts"]["assets"] == 1
        assert json.loads((output / "export-report.json").read_text(encoding="utf-8")) == report
        assert (output / "assets/example.svg").read_bytes() == before["assets/example.svg"]
        expected_index = before["index.md"]
        if profile not in {"obsidian", "logseq-file"}:
            expected_index = expected_index.replace(
                "[[Topic|学习]]".encode("utf-8"), "[学习](Topic.md)".encode("utf-8")
            )
        assert (output / "index.md").read_bytes() == expected_index
    after = {p.relative_to(notes).as_posix(): p.read_bytes() for p in notes.rglob("*") if p.is_file()}
    assert after == before


def test_scenario_manifest_references_real_skills_and_fixtures() -> None:
    data = json.loads((ROOT / "evals/scenarios.json").read_text(encoding="utf-8"))
    cases = data["cases"]
    assert len({case["id"] for case in cases}) == len(cases)
    for case in cases:
        if case["skill"]:
            assert case["skill"] in SKILLS
        if case["fixture"]:
            assert (ROOT / case["fixture"]).is_dir()
        assert case["prompt"] and case["rubric"]
