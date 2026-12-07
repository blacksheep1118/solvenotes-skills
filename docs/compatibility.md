# Compatibility

Verified against primary documentation and source on **2026-12-07**. The repository keeps host integration, note output, Python runtime, and actual product testing separate.

## Agent Clients

The same six skill directories use standard `SKILL.md` metadata (`name` and `description`). `agents/openai.yaml` supplies optional Codex UI information. Instructions use available tool capabilities and absolute skill-relative script paths, with no mandatory client-specific tool names or subagent APIs.

| `--agent` | User scope | Project scope | Basis |
| --- | --- | --- | --- |
| `codex` | `~/.agents/skills` | `<project>/.agents/skills` | [Codex skill documentation](https://learn.chatgpt.com/docs/build-skills) |
| `claude-code` | `${CLAUDE_CONFIG_DIR:-~/.claude}/skills` | `<project>/.claude/skills` | [Skills](https://code.claude.com/docs/en/skills), [configuration directory](https://code.claude.com/docs/en/claude-directory) |
| `deepseek-harness` | `${DSH_HOME:-~/.dsh}/skills` | `<project>/.dsh/skills` | [Official filesystem provider](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.md) |
| `codebuddy` | `~/.codebuddy/skills` | `<project>/.codebuddy/skills` | [CodeBuddy / WorkBuddy Code CLI skills](https://www.codebuddy.ai/docs/cli/skills) |
| `workbuddy` | Explicit `--destination`, or the desktop Skills import UI | Explicit `--destination` | [WorkBuddy desktop Skills](https://www.workbuddy.ai/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills) confirms import and configuration/project scopes, but does not name the filesystem roots |
| `generic` | Explicit `--destination` | Explicit `--destination` | The chosen host must support the [Agent Skills format](https://agentskills.io/specification) |

Project scope requires `--scope project --project-root PATH`, with an existing directory. User scope is the default. `--destination` is an exact skills root and cannot be combined with `--scope`, `--project-root`, or `--codex-home`. `claude`, `claudecode`, and `dsh` are accepted agent aliases. Use identical target options for installation and updates.

### Backward Compatibility

Omitting `--agent` preserves the original `${CODEX_HOME:-~/.codex}/skills` destination. Explicit `--agent codex` selects the current shared `.agents` root. `--codex-home PATH` explicitly selects a legacy Codex user root, including when paired with `--agent codex`; it is invalid for other clients or project scope. Current [Codex host-root source](https://github.com/openai/codex/blob/main/codex-rs/ext/skills/src/host_roots.rs) retains the legacy root for backward compatibility.

Keep one maintained copy of a skill in the discovery roots used by a client. If the same skill is installed in several scopes, check which copy the client loaded before diagnosing old behavior. The installer does not edit client permissions or configuration files.

DeepSeek's official provider also discovers project `.agents/skills` and user `${DSH_AGENTS_HOME:-~/.agents}/skills`. Its provider scans direct skill bundles or flat Markdown files; it does not recursively find `repo/skill/name/SKILL.md` under an arbitrary extra wrapper. Our `deepseek-harness` target uses its dedicated `.dsh` root and installs direct bundles.

### WorkBuddy Desktop

WorkBuddy desktop is not the Code CLI. Use its documented Add Skill / Upload Skill action, or supply a directory shown by the installed client. This repository does not guess `.workbuddy/skills` or reinterpret a CodeBuddy CLI path as the desktop path. File installation and a successful runtime self-check confirm the package; use the client's skill list and one actual task to verify discovery and permissions.

## Note Platforms

Note-output profiles are independent of agent selection. The default for an existing collection is its own convention. A new unspecified collection uses `markdown`. The bundled exporter prepares a new directory and does not connect to or synchronize a note service.

| Profile | File behavior | Application boundary |
| --- | --- | --- |
| `markdown` | Relative Markdown links, preserved metadata/code/math, referenced assets | Markdown renderers differ in math, Mermaid, HTML and heading anchors. |
| `github` | Relative paths and GitHub-style heading fragments | Check rendered files on GitHub before claiming visual fidelity. |
| `obsidian` | Preserve existing native syntax | Obsidian plugins and graphical layouts require application review. |
| `notion-import` | Standard Markdown/asset staging; report import incompatibilities | No live Notion writes, database conversion, or successful import is implied. |
| `logseq-file` | Preserve traditional file-graph page structure, properties and block references | Not a Logseq DB graph / Markdown Mirror migration. |

See [note platforms](note-platforms.md) for behavior, examples, and source links. Other Markdown readers can use the generic output after checking their import contract. Their native databases, history, plugins, sharing state, and account settings are outside the file exporter.

## What Validation Proves

1. **Format checks:** metadata, resource references, and package contents are well formed.
2. **Runtime checks:** installed scripts execute and their outputs satisfy assertions. Target-directory tests run from unrelated working directories, including paths with spaces and Chinese characters.
3. **Agent task trials:** a fresh agent receives raw inputs and instructions; a separate review checks whether the requested task was completed correctly.
4. **Native client/application trials:** the named product itself loads the skill or imports the output successfully.

Levels 1–3 do not automatically establish level 4. Current execution evidence and any skipped checks are recorded in [the validation report](validation-2026-12-07.md). CI defines Linux, macOS and Windows jobs; a configured job is not a claim that a particular commit has already passed it.

## Runtime And File Features

| Area | Supported | Notes |
| --- | --- | --- |
| Python | 3.9, 3.11, 3.12 | CI validates Python 3.9, 3.11, and 3.12 on Ubuntu, plus Python 3.11 on macOS and Windows. Python 3.10 is outside the current matrix. |
| Operating systems | macOS, Windows, Linux | Install, update, validation, path handling, and source collection are documented for macOS/Linux shells and Windows PowerShell. |
| Obsidian links | Markdown links, `[[wiki]]`, `[[path/to/file]]`, `[[path/to/file|alias]]` | Link checking resolves relative paths, root-relative paths, stems, anchors, queries, and URL-encoded spaces. |
| PPTX extraction | `.pptx` | Uses `python-pptx`. |
| Legacy PPT conversion | `.ppt` | Requires LibreOffice on `PATH`, a standard macOS/Windows install path, or an explicit executable path passed with `--soffice`. |
| PDF extraction | `.pdf` | Tries `pypdf`, then `pdfplumber` when installed, then the `pdftotext` command when available. |
| Web source collection | URLs, local HTML files, direct PDF/PPT/book/transcript URLs | `web-course-notes-for-obsidian` uses the Python standard library for page titles, descriptions, learning-resource link discovery, direct-resource classification, note-folder creation, and platform-aware `file://` path handling. |
| Notes-to-PPT planning | Markdown files, Obsidian notes, note folders | `notes-to-scientific-ppt` uses the Python standard library to inventory headings, links, tables, images, formulas, and source coverage before PPTX construction. |
| Validation dependencies | `pytest`, `PyYAML`, `ruff` | Installed from the root or skill-local `requirements-dev.txt` as applicable; the tool profiles require all three. |
| PPT/PDF extraction runtime | `python-pptx`, `PyYAML`, `pypdf` | Installed from `skill/ppt-to-md-for-obsidian/requirements.txt`; `pdfplumber` and the system `pdftotext` command are optional PDF fallbacks. |
| Notes-to-PPT runtime | `python-pptx` | Installed from `skill/notes-to-scientific-ppt/requirements.txt`. |
| Dependency-backed note runtime | Python 3.10+, Java 17+, pinned NumPy/PyTorch/ONNX/ONNX Runtime/ONNXScript/PySpark | Kept separate in `skill/algorithm-job-notes-for-obsidian/requirements-runtime.txt`; used only by the explicit `vault-runtime` profile. |
