"""Resolve documented skill roots without probing or modifying agent settings.

An omitted --agent retains the original Codex installer destination. Explicit
profiles use current discovery roots; WorkBuddy desktop and unknown clients
require a destination reported by the client instead of a guessed directory.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Mapping


AGENTS = ("codex", "claude-code", "deepseek-harness", "workbuddy", "codebuddy", "generic")
ALIASES = {"claude": "claude-code", "claudecode": "claude-code", "dsh": "deepseek-harness"}
PROJECT_DIRECTORIES = {
    "codex": ".agents",
    "claude-code": ".claude",
    "deepseek-harness": ".dsh",
    "codebuddy": ".codebuddy",
}


def normalize_agent(value: str) -> str:
    normalized = ALIASES.get(value, value)
    if normalized not in AGENTS:
        raise ValueError(f"unknown agent {value!r}; choose from: {', '.join(AGENTS)}")
    return normalized


def add_target_arguments(parser: argparse.ArgumentParser) -> None:
    """Keep installation and update target selection identical."""

    parser.add_argument(
        "--agent",
        type=normalize_agent,
        choices=AGENTS,
        help=(
            "Client discovery profile. Explicit codex uses ~/.agents/skills; "
            "omitting --agent preserves CODEX_HOME/skills or ~/.codex/skills. "
            "Aliases: claude, claudecode, dsh."
        ),
    )
    parser.add_argument(
        "--scope",
        choices=("user", "project"),
        help="Install for the user (default) or one project. Project scope requires --project-root.",
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        help="Existing project directory. Use with --scope project; never inferred from the checkout.",
    )
    parser.add_argument(
        "--destination",
        type=Path,
        help=(
            "Explicit skills directory, including for WorkBuddy desktop and other clients. "
            "Do not combine with --scope, --project-root, or --codex-home."
        ),
    )
    parser.add_argument(
        "--codex-home",
        type=Path,
        help="Explicit legacy Codex home; installs under its skills/ directory (user scope only).",
    )
    parser.add_argument(
        "--list-targets",
        action="store_true",
        help="Show supported discovery roots and exit without reading or writing skill installations.",
    )


def target_listing() -> str:
    return "\n".join(
        (
            "Agent               User skills root                         Project skills root",
            "codex               ~/.agents/skills                         .agents/skills",
            "claude-code         ${CLAUDE_CONFIG_DIR:-~/.claude}/skills   .claude/skills",
            "deepseek-harness    ${DSH_HOME:-~/.dsh}/skills               .dsh/skills",
            "codebuddy           ~/.codebuddy/skills                      .codebuddy/skills",
            "workbuddy           explicit --destination from the desktop client or Skills UI import",
            "generic             explicit --destination required",
            "",
            "Without --agent: ${CODEX_HOME:-~/.codex}/skills (legacy compatibility).",
            "--codex-home explicitly selects that legacy Codex home for user installs.",
            "Project installs require --scope project --project-root PATH.",
            "WorkBuddy desktop and WorkBuddy Code CLI are distinct; codebuddy is the CLI profile.",
        )
    )


def resolve_destination(
    *,
    agent: str | None = None,
    scope: str | None = None,
    project_root: Path | None = None,
    destination: Path | None = None,
    codex_home: Path | None = None,
    home: Path | None = None,
    environ: Mapping[str, str] | None = None,
) -> Path:
    """Return a root without filesystem mutation, rejecting ambiguous arguments.

    ``home`` and ``environ`` are injectable so tests never need to change the
    actual user's home or agent configuration. Security checks on the selected
    tree remain the installer's responsibility.
    """

    selected_agent = normalize_agent(agent) if agent is not None else "codex"
    if scope not in (None, "user", "project"):
        raise ValueError("--scope must be user or project")
    if destination is not None:
        if codex_home is not None:
            raise ValueError("--destination and --codex-home are mutually exclusive")
        if scope is not None or project_root is not None:
            raise ValueError("--destination cannot be combined with --scope or --project-root")
        return destination.expanduser()
    if project_root is not None and scope != "project":
        raise ValueError("--project-root requires --scope project")
    if codex_home is not None and (selected_agent != "codex" or scope == "project"):
        raise ValueError("--codex-home is only valid for Codex user installs")
    if selected_agent in {"workbuddy", "generic"}:
        if selected_agent == "workbuddy":
            raise ValueError(
                "WorkBuddy desktop requires --destination with the skills directory reported "
                "by your client, or import a local skill package through its Skills UI. "
                "For WorkBuddy Code CLI use --agent codebuddy."
            )
        raise ValueError("--agent generic requires an explicit --destination")
    if scope == "project":
        if project_root is None:
            raise ValueError("--scope project requires --project-root; the working directory is not assumed")
        project = project_root.expanduser().absolute()
        if not project.is_dir():
            raise ValueError(f"--project-root must be an existing directory: {project}")
        return project / PROJECT_DIRECTORIES[selected_agent] / "skills"

    user_home = home if home is not None else Path.home()
    environment = environ if environ is not None else os.environ
    if codex_home is not None:
        return codex_home.expanduser() / "skills"
    if agent is None:
        legacy_home = environment.get("CODEX_HOME")
        return (Path(legacy_home).expanduser() if legacy_home else user_home / ".codex") / "skills"
    if selected_agent == "codex":
        return user_home / ".agents" / "skills"
    if selected_agent == "claude-code":
        configured = environment.get("CLAUDE_CONFIG_DIR")
        return (Path(configured).expanduser() if configured else user_home / ".claude") / "skills"
    if selected_agent == "deepseek-harness":
        configured = environment.get("DSH_HOME")
        return (Path(configured).expanduser() if configured else user_home / ".dsh") / "skills"
    return user_home / ".codebuddy" / "skills"


def destination_from_args(args: argparse.Namespace) -> Path:
    return resolve_destination(
        agent=args.agent,
        scope=args.scope,
        project_root=args.project_root,
        destination=args.destination,
        codex_home=args.codex_home,
    )
