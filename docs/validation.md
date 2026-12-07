# Validation


GitHub Actions runs the full repository-hygiene and root-test suite on Ubuntu,
with targeted root smoke tests on macOS and Windows. Skill-local tests run in a
separate Ubuntu matrix where each job installs only that skill's own
`requirements-dev.txt`, so missing skill dependencies are not hidden by another
skill's requirements.

Before committing, run:

```bash
python3 scripts/check_repo_hygiene.py
python3 -m ruff check . --no-cache
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q
python3 scripts/validate_all.py --quick
```

```powershell
py scripts\check_repo_hygiene.py
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD="1"; py -m pytest -q
py scripts\validate_all.py --quick
```

The root `python -m pytest` entry point is the fast repository check and only collects tests from the root `tests/` directory. Disable external pytest plugin autoload for the most stable local root run. `scripts/validate_all.py --quick` runs compile, repo hygiene, root tests, metadata sync, and skill validators without sample pipeline or deck smoke runs.

`validate_all.py` runs its pytest subprocesses with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` so unrelated globally installed pytest plugins do not change local or CI validation behavior. Set `VALIDATE_ALL_ENABLE_PYTEST_PLUGIN_AUTOLOAD=1` only when intentionally debugging with external pytest plugins.

If `python3` points to an interpreter without the repository's development dependencies, select the validated interpreter explicitly, for example `SOLVENOTES_PYTHON_BIN=/path/to/python3 python3 scripts/validate_all.py --quick`. The override is checked before any child validation command runs.

`scripts/check_repo_hygiene.py` checks Git-tracked files by default, which is the right mode for CI and pre-push validation. Run `python3 scripts/check_repo_hygiene.py --scan-worktree` when you want a local deep-clean check that also reports ignored or untracked caches, logs, scratch files, and generated outputs.

When a skill changes, also run that skill's isolated test and validator commands below after installing only that skill's `requirements-dev.txt`. This mirrors the GitHub Actions skill matrix and catches missing per-skill dependencies before push.

To debug the validation suite, list stable step ids or run one skill only:

```bash
python3 scripts/validate_all.py --list-steps
python3 scripts/validate_all.py --skill notes
python3 scripts/validate_all.py --skill notes-to-scientific-ppt
python3 scripts/validate_all.py --skill algorithm-job-notes-for-obsidian
```

```powershell
py scripts\validate_all.py --list-steps
py scripts\validate_all.py --skill notes
py scripts\validate_all.py --skill notes-to-scientific-ppt
py scripts\validate_all.py --skill algorithm-job-notes-for-obsidian
```

Full validation, including skill tests and sample smoke runs:

```bash
python3 scripts/validate_all.py
```

```powershell
py scripts\validate_all.py
```

Focused checks are also available:

```bash
python3 scripts/check_repo_hygiene.py
python3 scripts/check_repo_hygiene.py --scan-worktree
python3 scripts/check_openai_yaml_sync.py
python3 scripts/sync_shared_resources.py --check
python3 scripts/update_installed_skills.py --all --dry-run --prune --self-check
```

```powershell
py scripts\check_repo_hygiene.py
py scripts\check_repo_hygiene.py --scan-worktree
py scripts\check_openai_yaml_sync.py
py scripts\sync_shared_resources.py --check
py scripts\update_installed_skills.py --all --dry-run --prune --self-check
```

The update dry-run expects the selected Skills to be installed already. For an
absent destination, use the first-install dry-run shown under **Install**.

To validate a single skill in isolation, use a fresh environment when possible, install only that skill's `requirements-dev.txt`, then run that skill's tests and validator:

```bash
cd skill/ppt-to-md-for-obsidian
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
python3 scripts/validate_skill_repo.py
```

```powershell
cd skill\ppt-to-md-for-obsidian
py -m pip install -r requirements-dev.txt
py -m pytest -q
py scripts\validate_skill_repo.py
```

```bash
cd skill/obsidian-vault-organizer
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
python3 scripts/validate_skill.py
```

```powershell
cd skill\obsidian-vault-organizer
py -m pip install -r requirements-dev.txt
py -m pytest -q
py scripts\validate_skill.py
```

```bash
cd skill/web-course-notes-for-obsidian
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
python3 scripts/validate_skill.py
```

```powershell
cd skill\web-course-notes-for-obsidian
py -m pip install -r requirements-dev.txt
py -m pytest -q
py scripts\validate_skill.py
```

```bash
cd skill/notes-to-scientific-ppt
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
python3 scripts/validate_skill.py
```

```powershell
cd skill\notes-to-scientific-ppt
py -m pip install -r requirements-dev.txt
py -m pytest -q
py scripts\validate_skill.py
```

```bash
cd skill/algorithm-job-notes-for-obsidian
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
python3 scripts/validate_skill.py
```

```powershell
cd skill\algorithm-job-notes-for-obsidian
py -m pip install -r requirements-dev.txt
py -m pytest -q
py scripts\validate_skill.py
```

```bash
cd skill/solvenotes-vault-maintainer
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
python3 scripts/validate_skill.py
```

```powershell
cd skill\solvenotes-vault-maintainer
py -m pip install -r requirements-dev.txt
py -m pytest -q
py scripts\validate_skill.py
```

The Solvenotes maintainer tests use the bundled non-sensitive mini vault by
default so a fresh GitHub checkout is self-contained. Set
`SOLVENOTES_VAULT_ROOT=/absolute/path/to/notes` only when intentionally running
the test suite against a real vault.
