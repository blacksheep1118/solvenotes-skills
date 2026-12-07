from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from agent_targets import resolve_destination  # noqa: E402
from install_skill import default_destination  # noqa: E402


@pytest.mark.parametrize(
    ("agent", "directory"),
    [
        ("codex", ".agents"),
        ("claude-code", ".claude"),
        ("deepseek-harness", ".dsh"),
        ("codebuddy", ".codebuddy"),
        ("claude", ".claude"),
        ("claudecode", ".claude"),
        ("dsh", ".dsh"),
    ],
)
def test_user_discovery_roots(tmp_path: Path, agent: str, directory: str) -> None:
    user_home = tmp_path / "home"
    assert resolve_destination(agent=agent, home=user_home, environ={}) == user_home / directory / "skills"
    assert not user_home.exists()


@pytest.mark.parametrize(
    ("agent", "variable"),
    [("claude-code", "CLAUDE_CONFIG_DIR"), ("deepseek-harness", "DSH_HOME")],
)
def test_verified_environment_override(tmp_path: Path, agent: str, variable: str) -> None:
    configured = tmp_path / "自定义 agent home"
    environment = {variable: str(configured), "CODEX_HOME": str(tmp_path / "unrelated")}
    assert resolve_destination(agent=agent, home=tmp_path, environ=environment) == configured / "skills"
    assert not configured.exists()


def test_codex_legacy_default_and_modern_opt_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    user_home = tmp_path / "user"
    configured = tmp_path / "old codex home"
    assert resolve_destination(home=user_home, environ={}) == user_home / ".codex" / "skills"
    assert resolve_destination(home=user_home, environ={"CODEX_HOME": str(configured)}) == configured / "skills"
    assert resolve_destination(agent="codex", home=user_home, environ={"CODEX_HOME": str(configured)}) == user_home / ".agents" / "skills"
    assert resolve_destination(agent="codex", codex_home=configured) == configured / "skills"
    monkeypatch.setenv("CODEX_HOME", str(configured))
    assert default_destination() == configured / "skills"
    assert default_destination(tmp_path / "explicit") == tmp_path / "explicit" / "skills"


@pytest.mark.parametrize("agent", ["codex", "claude-code", "deepseek-harness", "workbuddy", "codebuddy", "generic"])
def test_explicit_destination_wins_without_guessing(tmp_path: Path, agent: str) -> None:
    destination = tmp_path / "Configured Skills"
    assert resolve_destination(agent=agent, destination=destination) == destination
    assert not destination.exists()


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"agent": "unsupported"}, "unknown agent"),
        ({"scope": "invalid"}, "--scope must be"),
        ({"scope": "project"}, "--project-root"),
        ({"project_root": Path("notes")}, "requires --scope project"),
        ({"destination": Path("skills"), "scope": "user"}, "cannot be combined"),
        ({"destination": Path("skills"), "project_root": Path("notes")}, "cannot be combined"),
        ({"destination": Path("skills"), "codex_home": Path("codex")}, "mutually exclusive"),
        ({"agent": "claude-code", "codex_home": Path("codex")}, "only valid for Codex user"),
        ({"agent": "codex", "scope": "project", "codex_home": Path("codex")}, "only valid for Codex user"),
        ({"agent": "workbuddy"}, "reported by your client"),
        ({"agent": "generic"}, "explicit --destination"),
    ],
)
def test_ambiguous_or_unsupported_target_arguments(kwargs: dict, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        resolve_destination(**kwargs)


def test_project_root_must_exist(tmp_path: Path) -> None:
    project = tmp_path / "missing"
    with pytest.raises(ValueError, match="existing directory"):
        resolve_destination(agent="claude-code", scope="project", project_root=project)
    assert not project.exists()


def run_cli(
    script: str,
    *arguments: str,
    cwd: Path,
    check: bool = True,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    # Even a target-resolution regression must never reach a developer's real
    # home. Environment changes apply only to the test subprocess.
    for variable in ("HOME", "USERPROFILE", "CODEX_HOME", "CLAUDE_CONFIG_DIR", "DSH_HOME"):
        environment[variable] = str(cwd / "isolated-user" / variable.lower())
    if extra_env:
        environment.update(extra_env)
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *arguments],
        cwd=cwd,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=check,
        timeout=60,
        env=environment,
    )


def snapshot(root: Path) -> dict[str, str]:
    return {
        file.relative_to(root).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest()
        for file in root.rglob("*")
        if file.is_file()
    }


@pytest.mark.parametrize(
    ("agent", "directory"),
    [("codex", ".agents"), ("claude-code", ".claude"), ("deepseek-harness", ".dsh"), ("codebuddy", ".codebuddy")],
)
def test_project_install_update_runtime_from_unrelated_cwd(tmp_path: Path, agent: str, directory: str) -> None:
    project = tmp_path / "中文 笔记 project"
    project.mkdir()
    unrelated = tmp_path / "different working directory"
    unrelated.mkdir()
    arguments = (
        "--agent", agent, "--scope", "project", "--project-root", str(project),
        "--skill", "obsidian-vault-organizer", "--self-check-level", "runtime",
    )
    destination = project / directory / "skills"
    dry_run = run_cli("install_skill.py", *arguments, "--dry-run", cwd=unrelated)
    assert "DRY-RUN install" in dry_run.stdout
    assert not destination.exists()

    result = run_cli("install_skill.py", *arguments, cwd=unrelated)
    assert "install_self_check ok skills=1" in result.stdout
    installed = destination / "obsidian-vault-organizer"
    assert (installed / "SKILL.md").is_file()
    assert not (installed / "tests").exists()
    assert not any(file.is_symlink() for file in destination.rglob("*"))
    initial = snapshot(destination)

    update_preview = run_cli("update_installed_skills.py", *arguments, "--dry-run", "--prune", cwd=unrelated)
    assert "added=0 changed=0" in update_preview.stdout
    assert "stale=0" in update_preview.stdout
    assert snapshot(destination) == initial
    updated = run_cli("update_installed_skills.py", *arguments, "--prune", cwd=unrelated)
    assert "install_self_check ok skills=1" in updated.stdout
    assert snapshot(destination) == initial
    repeated = run_cli("update_installed_skills.py", *arguments, "--dry-run", cwd=unrelated)
    assert "added=0 changed=0" in repeated.stdout
    assert snapshot(destination) == initial
    assert list(unrelated.iterdir()) == []


@pytest.mark.parametrize("script", ["install_skill.py", "update_installed_skills.py"])
def test_cli_discovery_listing_does_not_install(tmp_path: Path, script: str) -> None:
    result = run_cli(script, "--list-targets", cwd=tmp_path)
    for agent in ("codex", "claude-code", "deepseek-harness", "workbuddy", "generic"):
        assert agent in result.stdout
    assert "CLAUDE_CONFIG_DIR" in result.stdout
    assert "WorkBuddy Code CLI" in result.stdout
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("script", ["install_skill.py", "update_installed_skills.py"])
@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (("--agent", "workbuddy"), "WorkBuddy desktop requires --destination"),
        (("--agent", "generic"), "explicit --destination"),
        (("--scope", "project"), "requires --project-root"),
        (("--agent", "claude-code", "--codex-home", "unused"), "only valid for Codex user"),
        (("--destination", "unused", "--scope", "project"), "cannot be combined"),
    ],
)
def test_cli_invalid_arguments_fail_before_writing(tmp_path: Path, script: str, arguments: tuple, message: str) -> None:
    result = run_cli(script, *arguments, cwd=tmp_path, check=False)
    assert result.returncode == 2
    assert message in result.stderr
    assert list(tmp_path.iterdir()) == []


def test_workbuddy_explicit_destination_supports_all_installed_validators(tmp_path: Path) -> None:
    destination = tmp_path / "WorkBuddy 用户配置" / "Skills"
    result = run_cli(
        "install_skill.py", "--agent", "workbuddy", "--all", "--destination", str(destination),
        "--self-check-level", "runtime", cwd=tmp_path,
    )
    assert "install_self_check ok skills=6" in result.stdout
    assert len(list(destination.glob("*/SKILL.md"))) == 6
    check = run_cli(
        "install_skill.py", "--agent", "generic", "--all", "--destination", str(destination),
        "--self-check-only", "--self-check-level", "runtime", cwd=tmp_path,
    )
    assert "install_self_check ok skills=6" in check.stdout


@pytest.mark.parametrize(
    ("arguments", "variable"),
    [
        ((), "CODEX_HOME"),
        (("--agent", "claude-code"), "CLAUDE_CONFIG_DIR"),
        (("--agent", "deepseek-harness"), "DSH_HOME"),
    ],
)
def test_cli_user_environment_install_update_parity(tmp_path: Path, arguments: tuple, variable: str) -> None:
    configured = tmp_path / "用户设置 with spaces"
    environment = {variable: str(configured)}
    selection = (*arguments, "--skill", "obsidian-vault-organizer", "--self-check-level", "runtime")
    install = run_cli("install_skill.py", *selection, cwd=tmp_path, extra_env=environment)
    assert "install_self_check ok skills=1" in install.stdout
    installed = configured / "skills" / "obsidian-vault-organizer"
    assert (installed / "SKILL.md").is_file()
    initial = snapshot(configured)
    update = run_cli("update_installed_skills.py", *selection, "--dry-run", cwd=tmp_path, extra_env=environment)
    assert "added=0 changed=0" in update.stdout
    assert snapshot(configured) == initial
    assert not (tmp_path / "isolated-user").exists()
