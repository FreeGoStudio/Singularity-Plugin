# prototype-design-deepening 迁移完成记录

日期：2026-11-17（Asia/Shanghai）。用户原始要求：分析并迁入需求原型逻辑；随后确认“Markdown 需求文档 + Storybook 交互原型 + 平台完整包交付”，并要求完成迁移。

后续调整：用户确认 prd-setup 原为 Figma 配置使用，并明确要求删除。已移除该技能及专用安装入口，通用安装器仅提供 prd 与 prototype-publish；必要环境检查沿用 prd 工作流。此处范围与清单已同步更新，源文件与旧迁入状态仍可从 Git 历史追溯。

旧模式专项清理：受版本管理的文件中未发现活动 Figma 接口或独立 HTML 发布器；移除了固定 POS 映射与固定 Knowledge 目录解析器，清除 Skill 对旧低/高模阶段、InterfaceBaseline、编号 HTML 及已不存在的发布命令的指引。通用截图读取与 PNG 元数据工具保留为可选设计参考能力。Storybook HTML/Vite、播放器页面、完整包静态资源及 prototype.yaml 兼容逻辑仍属于当前模式；历史来源说明和已排除源文件的迁移清单保留，不作为执行入口。

## 完成范围

完成的是该工作目录中适用于已确认模式的需求原型工具链迁移，不是复制平台服务、历史运行数据或将旧 HTML 产线重新启用。来源目录 `D:/workspace/Requirement-AI-Toolkit-codex/prototype-design-deepening` 保持原状，固定来源提交为 `9fb8929b89eeae470793029c48dd9e2f1237d58b`。

| 能力 | 迁入落点 | 处理 |
|---|---|---|
| 需求澄清、PRD/BDD、流程、原型生成 | skills/prd | 保留第一轮迁入及当前平台协议适配 |
| 参考图片与元数据 | prd/references/screenshot-knowledge-workflow.md、Sync/Test-ScreenshotManifest.ps1 | 按项目明确路径读取参考，通用 PNG 元数据工具按需使用，无默认产品或目录限制 |
| 必要环境检查 | skills/prd/references/storybook-workflow.md | 随具体任务核对项目协议、构建、浏览器与平台条件，不再提供独立 setup 技能 |
| 独立原型交付入口 | skills/prototype-publish | 迁入并复用 prd 的完整包契约，兼容结构化 Target，不新增发布器 |
| 本地/Git 安装入口 | scripts/install-skill.ps1、scripts/install-from-git.ps1 | 支持两个技能工具组，默认备份；远程需明确来源/分支，使用新检出目录，保留失败退出 |
| 双 App 技术样例 | examples/storybook-todolist | PRD、需求包、Storybook 源码、锁文件和包内 SDK/播放器保留；README 更新来源与验证边界 |
| 可重复验证 | scripts/tests/Test-Migration.ps1、scripts/verify-migration.py、样例 verify-smoke.mjs | 安装/参考工具实测、逐文件追溯、真实浏览器冒烟 |

源分支安装器会默认拉取旧仓库 main，并可能 reset/删除已有检出目录；直接复制将无法保证安装迁移后的工具组。迁入版要求显式来源与分支、使用独立目录、检查 Git 失败，并将安装目标限制在源码目录之外，旧技能目录保留备份。

## 源文件逐项归属

[migration-manifest.json](migration-manifest.json) 覆盖固定来源提交的全部 Git 跟踪文件。每项记录源路径、规范化换行后的 SHA-256、目标、处理状态和原因。

- copied：内容直接迁入；包括样例源码/锁文件和截图元数据脚本。
- adapted：保留功能并修改平台、输出或安装契约。
- superseded：原逻辑由当前协议/流程承接，不复制过时文件。
- excluded：旧产线专属、历史探索或来源仓库指令，不属于当前模式。

未迁入旧低高模 HTML 清单、PrototypeSpec、HTML 治理脚本/fixtures，以及旧状态展示探索输出。其业务规则追溯、稳定标识、设计复用和实际视觉验证由当前技能与平台协议承接；不声称旧结构导出/布局快照产线已实现或迁入。源 AGENTS.md 的过时平台路径不覆盖本仓库指令。

所有未跟踪内容（包括缓存、node_modules、凭据、数据库及本地输出）均不属于复制来源。迁入清单按 Git 跟踪文件生成，不遍历复制整个工作目录。源文件可继续从原提交追溯。

## 本次验证

- 保留的两个 Skill 的 quick_validate 检查通过；本地引用检查通过。
- 隔离测试通过：两个技能依赖补齐，不安装且拒绝选择已移除的 setup 技能；重复安装保留旧版本备份并移除新目录中的陈旧文件；无关技能保持；非法名称/源码重叠路径被拒绝。
- 截图工具通过：真实 PNG 宽高/大小同步；人工语义保留；错误宽度被拒绝。固定产品知识库解析器已按后续清理要求移除。
- Git 安装器通过隔离本地 Git 来源实测，仅安装保留的技能；不存在的分支返回失败且没有安装技能。未访问远程私有仓库进行安装。
- TodoList 样例 `npm ci --no-audit --no-fund` 与 `npm run build` 通过，两个 Storybook 应用和播放器静态资源生成；Storybook 大 chunk 提示为非阻断构建警告。
- 使用已有 Playwright 与 Edge 157.0.4341.60 真实验证：必填反馈、新增、完成、筛选、跨页面状态和草稿保留、删除、390px 视口、Manager 实际画布、设置应用切换；pageerror 为 0。证据位于忽略目录 `.local/storybook-smoke/result.json` 与截图。
- 逐文件迁移清单、来源摘要和目标摘要通过校验；Git 差异格式检查通过。

复验命令见根 README；浏览器冒烟需已有 Playwright 和浏览器。这里的安装测试只写入系统临时测试目录，没有覆盖用户实际技能。隔离测试目录保留供检查，不属于提交内容。

## 完成与待验收的区分

迁移实现完成，安装、参考脚本、样例构建和本地浏览器验证通过。以上不等于真实项目的最终业务验收：未调用 Plane/GitLab 写入，未完成真实候选人工评审或平台完整包发布，也未验证 ChatGPT/Codex 宿主自动加载和 MCP Gateway。平台链路继续复用现有服务，在具体业务任务具备关联、连接和授权后验收；不为完成源码迁移新增服务或开放公网。
