# Portable Learning & Research Skills

[![Validate Skills](https://github.com/blacksheep1118/codex-obsidian-skills/actions/workflows/validate.yml/badge.svg)](https://github.com/blacksheep1118/codex-obsidian-skills/actions/workflows/validate.yml)

一套从资料到可用笔记、再到研究汇报的技能。适配 **Codex、Claude Code、DeepSeek Harness、WorkBuddy** 等 Agent Skills 客户端；笔记可保留 **Obsidian** 约定，也可面向 **通用 Markdown、GitHub、Notion 导入、Logseq 文件图谱**。

仓库名和六个技能 ID 保持兼容。每个 `skill/<name>/` 都包含完整的指令、脚本与必要资料，单独安装后仍能运行。运行工具与笔记平台独立选择，例如用 Claude Code 维护 Obsidian，或用 Codex 准备 Notion 导入文件。

## 先选任务

| 任务 | 技能 | 交付内容 |
| --- | --- | --- |
| 从课程网址、书籍网页或在线 PDF 开始 | [web-course-notes-for-obsidian](skill/web-course-notes-for-obsidian/SKILL.md) | 来源清单、可追溯的学习笔记、阅读导航 |
| 从本地 PPT/PPTX/PDF 或论文开始 | [ppt-to-md-for-obsidian](skill/ppt-to-md-for-obsidian/SKILL.md) | 原文提取、公式和来源核对、章节或论文笔记 |
| 整理现有笔记、修复链接、合并重复主题 | [obsidian-vault-organizer](skill/obsidian-vault-organizer/SKILL.md) | 连贯的目录导航、链接修复、可读性改进、可选平台导出 |
| 从笔记生成科研汇报 | [notes-to-scientific-ppt](skill/notes-to-scientific-ppt/SKILL.md) | 论点和证据梳理、逐页规划、可编辑 PPTX；骨架仍需填充与视觉检查 |
| 建设算法岗学习和面试笔记 | [algorithm-job-notes-for-obsidian](skill/algorithm-job-notes-for-obsidian/SKILL.md) | 方向划分、学习路线、代码验证、岗位和项目证据 |
| 维护已有 Solvenotes 工作区 | [solvenotes-vault-maintainer](skill/solvenotes-vault-maintainer/SKILL.md) | 项目专用验证、来源检查、干净导出和技能协作 |

普通笔记整理用 organizer；Solvenotes maintainer 只在相应项目约定成立时使用。详细边界与组合任务见 [Skill Routing](docs/routing.md)。

## 安装

需要 Git 和 Python 3.9+。先克隆仓库：

```bash
git clone https://github.com/blacksheep1118/codex-obsidian-skills.git
cd codex-obsidian-skills
```

从下面选择与你的工具对应的一条命令。Windows PowerShell 将 `python3` 换成 `py`，没有 Python launcher 时用 `python`。

| 工具 | 用户级安装命令 |
| --- | --- |
| Codex | `python3 scripts/install_skill.py --agent codex --all --self-check-level runtime` |
| Claude Code | `python3 scripts/install_skill.py --agent claude-code --all --self-check-level runtime` |
| DeepSeek Harness | `python3 scripts/install_skill.py --agent deepseek-harness --all --self-check-level runtime` |
| CodeBuddy / WorkBuddy Code CLI | `python3 scripts/install_skill.py --agent codebuddy --all --self-check-level runtime` |

只需一个技能时，将 `--all` 换成 `--skill obsidian-vault-organizer` 等。安装器会补齐已声明的必要技能依赖。`runtime` 会从无关工作目录运行安装后的验证器，检查复制后的技能是否能独立工作。

**WorkBuddy 桌面版：**使用客户端“添加技能 → 上传技能”的导入入口；若客户端明确显示了技能目录，也可执行：

```bash
python3 scripts/install_skill.py --agent workbuddy --all --destination "/absolute/path/from/workbuddy" --self-check-level runtime
```

桌面版与 Code CLI 的安装位置分别处理；没有确认目录时，安装器会给出明确说明。其他客户端使用 `--agent generic --destination "/absolute/skills/path"`。完整目录、环境变量与官方来源见 [兼容说明](docs/compatibility.md)。

### 只在一个项目里使用

项目目录须已存在，安装位置不从当前工作目录猜测：

```bash
python3 scripts/install_skill.py --agent claude-code --scope project --project-root "/absolute/path/to/project" --all --self-check-level runtime
```

`codex`、`deepseek-harness`、`codebuddy` 同样支持项目级安装。所有客户端均复制普通文件，不要求符号链接或管理员权限。

### 旧安装和更新

未传 `--agent` 的旧命令仍写入 `${CODEX_HOME:-~/.codex}/skills`。显式 `--agent codex` 使用当前 `.agents/skills` 目录。更新时必须沿用原来的目标参数，避免误更新另一份安装。

```bash
git pull --ff-only
python3 scripts/update_installed_skills.py --agent codex --all --dry-run
python3 scripts/update_installed_skills.py --agent codex --all --self-check-level runtime
```

安装器不会覆盖已有技能目录；已有安装使用更新器。更新默认保留旧文件，可在检查预览后显式增加 `--prune` 清除过期文件。`--dry-run` 不写文件。查看所有目标：

```bash
python3 scripts/install_skill.py --list-targets
```

## 怎么用

直接描述目标、输入和输出即可；不需要记住当前客户端采用 `$skill`、`/skill` 还是菜单入口。需要明确指定时写出技能名。

```text
使用 obsidian-vault-organizer 整理 /absolute/path/to/notes。
保留现有笔记习惯，修复断链、合并重复主题，核对公式推导。
不要改动相邻的课件源文件。完成后检查目录导航和链接。
```

```text
把这些课程 PPT 和 PDF 整理成中文学习笔记，输出为通用 Markdown。
解释公式的变量和适用条件，补充必要例子；按来源核对后更新总览。
```

```text
把这套 Obsidian 笔记准备成 Notion 可导入的 Markdown 目录。
保留附件和相互链接，列出需要重建的块引用、嵌入或查询。
```

```text
根据这些科研笔记做一份组会汇报 PPT。
先梳理论点、实验和证据，再完成每页内容，最后检查版面。
```

技能先读取项目约定与代表性笔记，再选择流程。新笔记未指定平台时默认通用 Markdown；现有笔记保留原平台习惯。执行脚本时从实际加载的技能目录解析路径，避免把用户的笔记目录误当成技能目录。

## 跨笔记平台输出

| 输出 profile | 用途 |
| --- | --- |
| `markdown` | 通用 Markdown 文件和相对链接，适合本地编辑器和其他 Markdown 导入器 |
| `github` | 仓库中的相对链接和标题锚点，保留数学与 Mermaid 源文 |
| `obsidian` | 保留原有双链、属性、callout、块标识和嵌入约定 |
| `notion-import` | 为 Notion 准备 Markdown 与附件；列出锚点及专有块的兼容问题 |
| `logseq-file` | 保留传统 Logseq 文件图谱的列表缩进、属性和身份；不迁移 DB 图谱 |

已完成的 Markdown 笔记可以通过导出工具生成一份独立副本：

```bash
python3 scripts/export_notes.py "/absolute/path/to/notes" --output "/absolute/path/to/export" --profile markdown --dry-run
python3 scripts/export_notes.py "/absolute/path/to/notes" --output "/absolute/path/to/export" --profile markdown
```

输出目录须不存在，且位于源目录之外。工具保留源文件，解析可确定的链接，复制引用到的本地附件，并生成 `export-report.json`。同名歧义、缺失文件、块引用和插件查询会进入报告。需要零诊断导出时加 `--strict`，有问题即停止写入。独立安装后的技能也包含同一工具。

详见 [笔记平台与迁移](docs/note-platforms.md)。导入准备与应用内导入验证分别记录；公式、图表、插件块的渲染以目标应用的实际能力为准。

## 验证与改进

每次改动先验证所涉及的行为，再运行仓库完整检查。安装后的技能、脚本和实际产物都需要验证；技能说明缩短了多少不代表效果提高了多少。

```bash
python3 -m pip install -r requirements-dev.txt -r skill/ppt-to-md-for-obsidian/requirements-dev.txt -r skill/notes-to-scientific-ppt/requirements-dev.txt
python3 scripts/validate_all.py
```

完整检查覆盖六个技能的测试、元数据、独立安装、示例提取和幻灯片产物。按任务使用的依赖分别安装；日常笔记整理和平台导出使用 Python 标准库。项目专用的 PyTorch 等运行时验证单独启用。

- [验证命令与检查范围](docs/validation.md)
- [真实任务评测与持续改进方法](evals/README.md)
- [兼容性依据及验证层级](docs/compatibility.md)
- [本次改进与验证记录](docs/validation-2026-12-07.md)
- [脚本命令参考](docs/skill-command-reference.md) · [全部内置工具](docs/bundled-tools.md)

公共 CI 只运行公开代码和合成样例，不依赖私人 Solvenotes 笔记或其来源映射。缺少必须的来源材料时，技能会区分“无法核对来源”和“已完成的独立事实、链接及结构检查”。

## 开发与来源

通用技能仅使用 `name` 和 `description` frontmatter；`agents/openai.yaml` 是额外的 Codex UI 元数据。公共脚本和平台指南由 `scripts/sync_shared_resources.py` 同步到各技能，避免复制品逐渐不一致。技能 ID、旧安装接口和安装来源记录保持兼容。

本次结构设计参考了 [Agent Skills 标准](https://agentskills.io/specification)、[Obsidian 官方技能](https://github.com/obsidianmd/obsidian-skills) 与 [Anthropic skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator) 的按需加载、工具能力检查和任务评测方式。实现与测试在本仓库中维护；平台行为依据见兼容说明。

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [License policy](docs/license-policy.md)

MIT，见 [LICENSE](LICENSE)。
