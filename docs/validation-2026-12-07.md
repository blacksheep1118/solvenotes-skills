# 跨客户端、跨笔记平台改进与验证

日期：2026-12-07。基线：`34bcb84cdb232a2f2d1ac37819b377aefb76a454`。

这次改进将客户端安装位置、技能执行流程、笔记输出格式分别处理，保留六个已有技能 ID 和旧版安装接口。本文记录实际执行的检查与任务试用，不把脚本通过率换算成主观的技能质量分数。

## 完成的改进

- 安装器和更新器共用目标解析，支持 Codex、Claude Code、DeepSeek Harness、CodeBuddy / WorkBuddy Code CLI、WorkBuddy 桌面显式目录及通用目录；支持已明确指定的项目级安装。
- 六个技能从实际加载的技能目录解析脚本和资料，按工具能力执行，不依赖某个客户端的工具名称、子代理 API 或当前工作目录。
- 六个 `SKILL.md` 主文件合计由 1,204 行降至 790 行，较长的课程、学习和维护流程移入直接链接的参考资料。原有来源核对、学术正确性和项目专用规则保留。行数只说明组织方式的变化，不代表质量增幅。
- 新笔记未指定平台时采用通用 Markdown；现有笔记保留原有约定。新增 `markdown`、`github`、`obsidian`、`notion-import`、`logseq-file` 五种导出 profile。
- 每个独立技能都包含同一导出器及依赖。导出生成源目录外的新副本，处理相对链接、标题锚点和已引用附件，保留代码及公式，并生成明确的兼容性诊断。
- 新增真实任务评测入口、合成笔记样例和回归测试；跨系统 CI 包含新增的目标安装与导出测试。

## 自动化验证

本地执行环境为 Linux、Python 3.12.16。依赖包含 pytest 8.4.2、PyYAML、Ruff、python-pptx、pypdf，以及用于实际 PDF 渲染的 LibreOffice / Poppler。先对未修改基线运行完整验证，再对修改后的工作树反复运行相关检查和完整检查。

最终命令：

```bash
python scripts/sync_shared_resources.py --write
python scripts/validate_all.py
```

最终完整验证退出码为 0，末行是 `validate_all ok`。

| 测试集合 | 通过 | 跳过 |
| --- | ---: | ---: |
| 根目录测试 | 375 | 0 |
| algorithm-job-notes-for-obsidian | 59 | 0 |
| notes-to-scientific-ppt | 134 | 1 |
| obsidian-vault-organizer | 138 | 0 |
| ppt-to-md-for-obsidian | 540 | 0 |
| solvenotes-vault-maintainer | 592 | 0 |
| web-course-notes-for-obsidian | 145 | 0 |
| **合计** | **1,983** | **1** |

唯一跳过项要求大小写不敏感的文件系统；当前 Linux 文件系统大小写敏感。对应的大小写敏感分支实际执行。未修改基线为 1,866 项通过、1 项跳过；本次新增 117 个测试实例：48 项客户端目标测试、62 项导出测试、7 项独立安装/评测清单测试。

完整检查还通过了 Python 编译、整仓 Ruff、元数据、共享资料同步、六个技能验证器、安装/更新及来源记录检查、课件提取与网页收集样例。科研汇报样例实际生成 15 页 PPTX，重新打开后验证页数与页面尺寸，并经 LibreOffice 渲染为 15 页 PDF。此项确认产物可生成、可打开、可渲染，不代表人工逐页版面审美评价。

### 安装后的真实执行

- 在临时用户目录中检查各客户端的默认路径、环境变量覆盖、旧 Codex 路径和参数冲突；没有改动运行环境中真实用户的技能目录。
- 从无关工作目录向含中文和空格的项目路径安装，执行复制后的验证器，检查更新及无变化的重复更新。
- 六个独立技能各运行五种导出 profile，合计 **30 次实际导出**。逐次核对输出 JSON、真实文件、附件字节和源文件不变。
- 验证 `--dry-run` 不创建目标目录；`--strict` 在有诊断时拒绝写入；歧义文件、越界路径、符号链接及跨系统路径冲突得到明确处理。

## 独立任务试用

执行者只获得原始任务、输入、输出位置及实际技能路径；没有获得评分规则或预期修改。复核时直接读取产物并检查来源、链接、公式和最终声明。任务使用公开合成样例，不涉及私人笔记。

### 1. 依据讲义整理已有学习笔记

使用 `obsidian-vault-organizer`，处理三篇笔记和相邻的只读讲义。

- 将线性层公式修正为 `Y = XW^T + b`，解释各矩阵维度和偏置广播。
- 将含偏置参数量修正为 `d_in * d_out + d_out`；示例由错误的 5 修正为 8，并说明参数量不随 batch size 改变。
- 更新总览中的重复错误，修复旧版梯度下降链接，补齐返回导航。
- 实际检查 7 个链接，断链由 1 降至 0，自链为 0；笔记质量检查为 0 项问题。
- 来源、项目指导文件、frontmatter 和字面代码块保持不变；没有新增审计页或改动相邻来源。

结果：完成指定编辑与检查。

### 2. 本地课件转通用 Markdown 学习笔记

使用 `ppt-to-md-for-obsidian`，从三页合成 PPTX 直接开始。

- 完成课程总览、章节、详细版和精简版共四篇笔记，保留三页来源映射、两条原公式及所有七个关键术语。
- 对补充的三个例子明确标注解释性补充，并重新计算；期望值示例用精确有理数枚举核对。
- 检查 15 个链接，断链和自链均为 0；来源文件哈希不变。
- 针对短课件采用与内容规模匹配的深度阈值，没有把默认长篇课件行数当作填充目标。

结果：完成四篇有实际解释的笔记。文本提取不能证明原课件视觉信息完整；没有声称完成 OCR 或客户端渲染检查。

此试用暴露了两个操作容易混淆的地方，已写入课程参考流程：编辑范围与链接解析根目录可以不同；外部来源清单应按实际格式检查，不能为了迎合某个历史严格检查器而往笔记内塞入额外审计文件。

### 3. 准备 Notion 导入文件，保持知识内容不变

使用 `obsidian-vault-organizer`，按 `notion-import` profile 输出到新的目录。

- 生成三篇 Markdown 与导出报告，保持源文件哈希、原有知识内容、frontmatter 和代码不变。
- 自动阶段转换四个链接；随后根据唯一目标和上下文修复输出副本中一个旧文件名链接，并在报告中分别记录自动处理与人工后处理。
- 最终五个链接均保留，断链为 0。报告仍保持 `needs-review`，列出锚点与 YAML 属性的导入后检查项。
- 没有把格式迁移扩大为知识纠错，也没有把文件准备声称为已上传或已导入 Notion。

结果：完成导入前文件准备，目标应用内导入仍需实际验证。

### 4. 只改一篇算法面试笔记

使用 `algorithm-job-notes-for-obsidian`，用户明确只允许修改线性层一篇笔记。

- 依据现有讲义纠正形状、前向公式和参数量，补充面试速答、逐元素解释，以及一个关于批次变化和去掉偏置的追问与答案。
- 仅目标笔记哈希改变；其他两篇笔记、来源、项目指导文件保持不变，没有展开为九方向知识库重建。
- 保留 frontmatter、来源路径和原有代码块，核对目标笔记链接及 Python 语法。
- 全目录扫描仍发现未获授权修改的总览中的原有断链；执行者如实标明，没有为获得全绿结果而扩大修改范围。

结果：完成单篇改进，并准确区分目标笔记的检查结果与范围之外的既存问题。

## 独立代码复核与迭代修复

在初版脚本测试通过后，由另一执行者独立构造输入、检查 CLI 返回和真实输出，发现并修复了以下六类问题：

| 问题 | 修复与验证 |
| --- | --- |
| 点击式图片中嵌套的引用式图片可能漏带附件 | 正确收集引用目标，检查复制后的附件字节。 |
| 普通 Markdown 标题链接未按目标锚点处理 | 对普通链接与 wiki 链接统一验证并按各自语义转换。 |
| 标题强调、实体和重复标题影响锚点 | 根据支持的行内渲染子集生成锚点，解决重复 ID；未支持的复杂标记有诊断。 |
| HTML 图片资源可能未复制却报告完成 | 收集支持的 `img.src` 与 `a.href`；不支持的资源引用进入报告。 |
| HTML 解析误吞 `<assets/x.png>` 形式的 Markdown 目标 | 在 HTML 分析前保护有效 Markdown 目标和引用定义；五种 profile 均覆盖。 |
| 显式 HTML 锚点被误报为不存在 | 支持真实 `id` 和 `<a name>`，保留大小写；代码、注释及 `href` 不被当作锚点声明。 |

最新两项修复由复核者另行执行九个 CLI 用例验证：图片真实复制、尖括号标题目标规范化、合法锚点成功、伪锚点在严格模式拒绝且不创建目录，全部通过。导出器定向测试最终为 62 项通过，并已同步到六个技能。

## 验证范围

- **已实际执行：**本地脚本、安装后运行、文件转换、来源与内容复核、上述独立任务试用、PPTX 生成/重新打开/PDF 渲染。
- **独立记录：**GitHub Actions 的 Linux / macOS / Windows 与 Python 版本矩阵。每个提交的实际状态见 [Actions](https://github.com/blacksheep1118/codex-obsidian-skills/actions/workflows/validate.yml)，不能仅凭配置文件认定已通过。
- **尚未执行：**在 Codex、Claude Code、DeepSeek Harness、WorkBuddy 桌面客户端内逐一加载并完成任务；在 Obsidian、Notion、Logseq 等原生应用中逐一导入并检查视觉效果。当前兼容结论依据官方格式/路径、安装执行与文件级验证。
- **明确边界：**Notion 导出是导入准备；Logseq profile 面向传统文件图谱，不是 DB 图谱迁移；通用 Markdown 不是原生数据库、历史记录或同步服务迁移。

评测清单共定义十个场景，定义场景不等于运行场景；只将本文列出并实际执行的试用算作执行证据。此次按用户要求在当前改进中迭代验证，没有创建周期维护任务。

## 复现与依据

```bash
python -m pip install -r requirements-dev.txt -r skill/ppt-to-md-for-obsidian/requirements-dev.txt -r skill/notes-to-scientific-ppt/requirements-dev.txt
python scripts/validate_all.py
python scripts/sync_shared_resources.py --check
```

定向调试：

```bash
python -m pytest -q tests/test_agent_targets.py tests/test_export_notes.py tests/test_portable_installations.py -p no:cacheprovider
```

任务复现方式见 [评测说明](../evals/README.md)，平台官方依据见 [客户端兼容性](compatibility.md) 与 [笔记平台](note-platforms.md)。技能组织方式参考 [Agent Skills 标准](https://agentskills.io/specification)、[Obsidian 官方技能](https://github.com/obsidianmd/obsidian-skills) 和 [Anthropic skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator)。
