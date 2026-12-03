> 2026-12-03 归属更正：本文提交、来源路径及测试结果仅为历史证据，不再据此将开发任务指派到旧独立服务。后续平台能力从 `D:/workspace/ai-native-platform` 进入，按实际服务归属实施。

# prototype-design-deepening 适配评估与迁入记录

日期：2026-11-17（Asia/Shanghai）。需求来源：用户要求分析 Requirement-AI-Toolkit 中的 prototype-design-deepening 是否满足本插件需求原型工具部分，满足则拷贝逻辑。

后续明确确认（2026-11-17）：用户决定采用“Markdown 需求文档 + Storybook 交互原型 + 平台完整包交付”。迁入技能据此作为本项目需求原型工作的正式模式；下述运行验证限制仍然成立。

后续迁移状态：用户进一步要求完成迁移，已补齐安装/环境准备、独立完整包发布入口、截图参考工具及 Storybook 样例，见 [迁移完成记录](migration-completion.md)。下文保留第一轮选择性迁入的范围和验证快照；其中“未迁入安装脚本/技术样例”等描述不再代表最终状态。

## 结论与验收范围

核心流程满足需求原型 Skill 的职责，可选择性迁入并适配。它不是完整插件，也不提供 Singularity MCP Gateway；不能因复制技能就宣称完成宿主安装、远程工具接入或平台端到端交付。

本轮验收单元是：保留需求澄清、PRD/BDD、Storybook 原型、验证及平台完整包交付逻辑，迁入自包含的技能入口，排除冲突的旧 HTML 流程，保持当前平台业务边界。不新增 WBS 服务、Gateway、构建执行器、发布器或安装体系。

## 审查来源

- `D:/workspace/Requirement-AI-Toolkit` 当前检出 `codex/html-prototype-output`，不是用户指定的设计深化版本。
- 实际来源 worktree：`D:/workspace/Requirement-AI-Toolkit-codex/prototype-design-deepening`；审查时 HEAD 为 `9fb8929b89eeae470793029c48dd9e2f1237d58b`，工作区干净。
- `prototype-design-deepening` 是工作目录/分支相关名称，实际技能是 `skills/prd`，不是同名独立 Skill。
- 平台核对源码：`D:/workspace/ai-native-workbench`，HEAD `3d934790487557fba1eee9542c803db92c28f2bd`，工作区干净。读取 AGENTS.md、README.md、IMPORT.md、`docs/design-system-integration.md`、模板构建脚本和协议 Schema。
- 当时平台源码采用独立维护；该历史定位现已失效，后续以 AI 原生平台最新 AGENTS.md 为准，运行部署副本仍不是开发目录。

## 能力对照

| 能力 | 来源证据 | 结论 |
|---|---|---|
| 需求澄清、对象、状态、范围与确认 | prd/SKILL.md、requirement-discovery.md | 可复用探索逻辑；清理其仍要求低模和 HTML 的段落 |
| PRD、BDD 与流程 | SKILL.md 已要求 Markdown，但模板仍输出编号 HTML | 可复用内容结构；改为 Markdown 与 Mermaid/Gherkin |
| Storybook 交互原型 | storybook-workflow.md | 核心适用；源版本主要针对 prototype.yaml，需要识别当前结构化项目协议 |
| 需求与原型版本关联 | output-artifacts.md | 复用双仓库、固定资料 SHA、统一需求包 |
| 平台生成和设计索引 | 当前平台 design-system-integration.md、schemas.mjs、build.mjs | 新项目使用 project.config.json 2.0，旧项目兼容；不能原样沿用旧项目初始化说明 |
| 预览、人工评审、同包交付 | prd 与 prototype-publish 的技能正文 | 复用现有服务，保留候选、确认、授权和固定包；无需复制另一个发布 Skill |
| MCP 与宿主接入 | 来源未提供本插件 Gateway 或宿主包装 | 不属于已完成能力；发现真实工具后才能调用 |

## 迁入文件与必要适配

保留 `skills/prd` 名称。以下文件复制后做针对性适配：

- `SKILL.md`、`agents/openai.yaml`：定位为 Singularity 需求原型能力；去掉固定 storybook 分支要求及对未迁入 prototype-publish 的依赖，增加工具发现与缺失状态说明。
- `references/output-artifacts.md`、`references/storybook-workflow.md`：保留双仓库、需求包、状态、验证与同包交付；补充结构化协议、动态 Target、业务与组件入口、设计索引及旧协议兼容。
- `references/requirement-discovery.md`：保留事实/假设/建议/确认区分、成熟度分流和范围收敛；清理旧低模及 HTML 门槛。
- `references/prd-template.md`、`references/bdd-template.md`：保留业务与场景内容，统一 Markdown，按需提供源文件。

不做这些适配会导致当前需求原型能力生成错误格式、使用过时项目协议或引用未提供的技能，直接影响可用性。改动仅针对迁入逻辑，不修改来源仓库或平台。

未迁入旧 HTML 治理/发布脚本、低高模清单与布局快照规范、安装脚本、平台源码、运行数据和技术演示工程。其测试主要验证旧 HTML 流程，不能作为本次 Storybook Skill 的验证证据。完整包交付规则已包含在本技能 workflow 中，没有建立新发布通道。

## 验证与限制

已通过 skill-creator `quick_validate.py` 检查；5 个本地 Markdown 引用均可解析，UI YAML 的默认调用、描述长度与自动选择配置通过检查。

以下为按迁入指令完成的规则走查结果：

| 输入 | 预期处理与核对结果 |
|---|---|
| 只有“增加批量审批” | 先核对痛点和未知规则，不自动生成已确认方案；探索指引覆盖 |
| 已批准原型只改按钮文案 | 复用确认，只修改和验证受影响入口，不重启审批或全量设计；入口与 workflow 已对齐 |
| 新建结构化项目 | 使用当前初始化器和 project.config.json，不复制旧配置冒充新工程；生成步骤覆盖 |
| 继续旧 prototype.yaml 项目 | 沿用旧协议与应用壳，不运行缺失的结构化工具，不自动迁移；两种路径明确区分 |
| 缺少 MCP 或浏览器 | 可继续独立本地工作，回写/发布或真实交互记录为未完成；不编造成功 |
| 固定候选等待正式交付 | 保留候选、人工确认与交付授权，不重建替换包或代签；交付流程覆盖 |

以上为技能静态验证与人工规则走查，不是独立 Agent 行为测试。未生成业务原型，未运行平台测试，未调用真实 Plane/GitLab/MCP 写入，未安装到宿主。实际宿主调用、真实构建/交互及平台完整链路仍需在具体业务任务中验收。
