# 笔记平台与迁移

技能的内容流程可以复用于不同平台：阅读来源、核对事实、组织解释、维护导航、检验结果。平台差异集中在链接、附件、属性和特殊块。新建笔记默认采用通用 Markdown；整理现有笔记时先保留原有约定，只有用户要求迁移才转换。

## 输出档案

| Profile | 适合的场景 | 主要约定 |
| --- | --- | --- |
| `markdown` | 本地 Markdown、文件交换、其他支持 Markdown 导入的平台 | 相对文件链接、常规标题和列表；保留公式和代码源文 |
| `github` | 在 GitHub 仓库中阅读笔记 | 处理相对链接和 GitHub 风格标题锚点；保留 LaTeX 和 Mermaid |
| `obsidian` | 继续使用已有 Obsidian 仓库 | 保留原来的 Markdown/双链、属性、块标识、callout 和嵌入 |
| `notion-import` | 准备导入 Notion 的笔记目录 | Markdown 与引用附件；指出锚点、插件、嵌入等需要检查的内容 |
| `logseq-file` | 传统 Logseq 文件图谱的复制和检查 | 保留文件层级、列表缩进、`property::`、页面链接和块 UUID |

`notion` 和 `logseq` 是两个长名称的命令别名。`logseq-file` 不会把普通 Markdown 自动变成完整的 Logseq 数据库，也不负责 DB 图谱 Markdown Mirror 的身份映射。

## 生成可检查的副本

在仓库根目录运行，或者将脚本路径替换为安装后的技能绝对路径：

```bash
python3 scripts/export_notes.py "/absolute/path/to/notes" --output "/absolute/path/to/export" --profile github --dry-run
python3 scripts/export_notes.py "/absolute/path/to/notes" --output "/absolute/path/to/export" --profile github
```

Windows 使用 `py` 或已配置的 `python`。路径可以包含中文和空格。源目录必须存在；输出目录必须尚未存在，并位于源目录之外。不要将一个导出再次写进原笔记目录。

导出工具会枚举 Markdown 笔记，保留相对目录结构，并复制引用到的本地附件。可确定的双链会按目标档案转换；同名歧义或缺失目标需要人工处理，不会自动选择第一个候选。代码片段、数学表达式和元数据不会按正文链接改写。隐藏配置和 Git 元数据不会随笔记导出。

结果报告输出到终端，并保存为导出目录的 `export-report.json`。检查以下信息：

- 实际导出的文件、附件和路径映射。
- `status` 是 `ready` 还是 `needs-review`，以及是否实际写入。
- 每项诊断对应的文件、目标和原因。

`needs-review` 表示副本已准备，但存在兼容性事项。加 `--strict` 时，任何诊断都会阻止发布，返回非零状态；修复后选择同一个尚不存在的目标重新执行。`--dry-run` 始终只分析，不创建目录或报告文件。已有输出不会被覆盖。

## 常见迁移问题

### 双链和同名笔记

`[[线性代数|先修知识]]` 在目标唯一时可转换为带有正确相对路径的 Markdown 链接。两个课程目录都有 `绪论.md` 时，需要根据上下文决定指向，不能把文件名相同当作主题相同。已有 Markdown 链接也应检查中文、空格、大小写和路径层级。

### 标题锚点和块引用

GitHub 标题锚点与 Obsidian 的块引用不是同一种能力。Notion 的 Markdown 导入对锚点不提供完整支持，因此锚点转换和可能损失会进入报告。不要把 `#^block-id` 改成看似可用但不存在的普通标题。

### 嵌入、查询和附件

图片可使用 Markdown 图片语法，并保留实际附件。笔记嵌入、Dataview 查询、动态看板、画布和数据库视图需要独立处理。导出工具提供文件与诊断，不执行这些插件，也不把动态查询的代码冒充已经生成的结果。

### 公式、代码和属性

保留公式与代码源文，检查目标阅读器的渲染结果。YAML frontmatter 保留不等于 Notion 已建立数据库字段；`property::` 和块 UUID 的保留也不等于 Logseq DB 图谱已完成迁移。

## 在应用中直接写入

当用户要求直接更新 Notion 或其他应用时，技能应使用当前可用且获授权的连接器，读取目标页面约定后完成任务。只有文件访问能力时，先完成导入准备，并明确剩余步骤。安装技能、生成文件和成功导入是三个分别验证的结果。

## 依据与参考

核实日期：2026-12-07。以下均为平台官方文档或官方仓库：

- [Obsidian internal links](https://help.obsidian.md/links)：Markdown 与双链均可用，块链接属于专有扩展。
- [Notion import](https://www.notion.com/help/import-data-into-notion)：支持 Markdown 和目录 ZIP 导入，锚点与非标准扩展存在限制。
- [Logseq existing Markdown](https://github.com/logseq/docs/blob/master/pages/How%20to%20create%20a%20Logseq%20graph%20using%20existing%20Markdown%20files.md)：传统文件图谱可使用已有 Markdown 目录。
- [Logseq Markdown Mirror](https://github.com/logseq/logseq/blob/master/docs/logseq-markdown-syntax.md)：DB 图谱的身份和属性格式单独定义。
- [GitHub mathematical expressions](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/writing-mathematical-expressions) 与 [diagrams](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams)：支持数学和 Mermaid 渲染。

报告中的静态检查与脚本验证，均不代替目标应用中的实际导入与渲染检查。
