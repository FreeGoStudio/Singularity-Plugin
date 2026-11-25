# Singularity Plugin 项目上下文与协作约束

本文用于后续会话恢复项目背景与定位相关资料。初次整理日期：2026-11-17（Asia/Shanghai）。记录的状态是当时的仓库与文档事实，不代表实时部署状态。

## 当前生效：双插件与共享运行时（0.4.1）

2026-11-19 用户明确确认拆成 **Singularity需求** 与 **Singularity开发**，同仓维护、共用底层代码、同时安装不重复注册 MCP，并完成安装验证。

- 两个 manifest 位于 `plugins/requirements/.codex-plugin/plugin.json` 与 `plugins/development/.codex-plugin/plugin.json`，不再使用根单插件 manifest。修改批次同时递增两者及共享运行时版本；marketplace 生成目录同步版本。
- 安装器 `scripts/install-plugin.ps1` 构建白名单包并原生安装两个插件，在用户目录配置一份共享 MCP；插件包不各自注册服务。生成目录 `.dist` 不作为源码维护或提交。
- 0.4.1 用户确认：WBS 与全面代码差距核验归平台 AI；开发插件移除 WBS，仅保留开发入口、清单执行与执行前当前任务局部检查。平台能力缺口记录于 `docs/platform-code-gap-audit.md`，不自动转回客户端或扩展平台开发。当前原型/需求技能保留；开发侧保留清单开发技能与开发入口。读原型是两阶段共用能力，制作/发布归需求阶段。项目/连接代码保持单一源码，不能因拆分复制两套手工维护实现。
- 旧单插件禁用且缓存保留；宿主原始连接保留鉴权配置但停用重复注册。不得删除用户凭据。无关插件/MCP 不改变。
- 后文单插件安装路径和版本为历史状态。本段覆盖旧包装约定，业务范围、人工确认和平台交付约束继续有效。验证命令与说明见 README 和 `docs/plugin-split.md`。

## 项目定位与需求依据

- 用户明确说明：本仓库是 ChatGPT 的 Singularity 插件仓库，Singularity 是 AI 原生开发平台；相关平台信息可从 `D:/workspace/ai-native-platform` 获取。
- 用户提出的待分析结构为：ChatGPT / Codex / 其他 Agent → Singularity Plugin；Plugin 包含 Skills 与 Singularity MCP Gateway；Skills 覆盖需求分析 / WBS、原型管理、研发 / 代码审查、测试 / 验收；Gateway 连接 Plane、GitLab、研发能力服务，后者连接 Hatchet / Agent Workers。
- 上述结构是用户提出的设计讨论输入，不代表已经实现或各宿主已经兼容。用户本次授权保存有用信息和创建本文件，不等于批准实施全部架构建议。
- 本文件创建前，仓库仅有 `.gitattributes`，尚无插件代码、构建配置或测试。后续以实际仓库内容为准。

## 当前生效：按需求等级按需交付（0.4.5）

2026-11-23 当前 PRD 与 WBS 输入约定：每个明确交付范围目录固定主 `prd.md`，正文维护当前规范，Git 保存历史；旧文档是否替换按有效范围和完整覆盖判断，不以“非迭代”自动删除，不堆历史备份。WBS 输入与完整文档验收范围分开，默认主 PRD 加明确必要补充；真实仓库、目录与固定 SHA 必须核实，缺失或多义不猜测。L1 无文档路径保留，历史项目仅按授权整理。规则原文与验证见 `skills/prd/references/current-prd.md`、`docs/current-prd-verification.md`。

2026-11-20 用户确认实施 L1/L2/L3 按需交付：L1 工作项描述与验收条件、截图按需；L2 轻量说明、原型或标注按需；L3 完整 PRD、规则和验收场景，涉及用户交互时提供原型。等级表示材料深度，不代表优先级、开发难度或审批状态。

先初判再生成材料，按实际产物准备仓库，取代此前 prd 绑定后无条件准备双仓库的约定；用户明确初始化双仓库时仍自动完成。开发读取本等级实际交付的已确认依据，不强求无需的文档或原型。历史需求不自动迁移；正式原型仍满足文档固定 SHA、审查采用、固定候选、人工确认与同包发布契约。详见 `skills/prd/references/requirement-levels.md`。

## 已确认的需求原型模式

2026-11-17 用户明确确认：采用“Markdown 需求文档 + Storybook 交互原型 + 平台完整包交付”。这是当前需求原型工具的正式工作模式，不再属于待采纳建议。

- Markdown 保存需求澄清、业务模型、PRD、BDD 与流程说明，按既有资料仓库契约关联固定版本。
- Storybook 承载交互原型及组件展示，按目标项目协议生成业务入口与需求包，复用已有设计资产。
- 通过现有原型平台完成完整包构建、验证、预览及交付；正式交付沿用固定候选、人工确认、交付授权与同包发布规则。
- 此决定确认工作模式，不代表具体业务需求已批准、平台链路已验收或历史项目已获准迁移。后续具体要求优先，其他架构建议仍维持原确认状态。

## 平台资料与源码入口

本仓库已迁入需求原型技能：`skills/prd/SKILL.md`。来源、适配原因及验证边界见 `docs/prototype-skill-assessment.md`；其范围是需求澄清、Markdown PRD/BDD、Storybook 原型与既有平台交付流程，不代表 Gateway 或插件宿主接入已实现。制作业务原型时读取该技能及目标项目协议，勿使用来源仓库遗留的 HTML 分支规则。

2026-11-17 完成工具链迁移后，用户明确说明 `prd-setup` 原为 Figma 配置而设，并要求删除。当前保留 `prd`、`prototype-publish` 两个入口及通用安装脚本、截图参考工具和 TodoList Storybook 兼容样例；构建、浏览器及平台条件检查保留在 prd 工作流，不再单设环境准备技能。范围与验证见 `docs/migration-completion.md`，逐文件来源见 `docs/migration-manifest.json`。来源仓库及用户实际技能目录未改动，发布能力仍复用原型平台。

后续旧模式清理已移除固定 POS 知识库映射和固定 Knowledge 目录解析器，参考图片按目标项目明确路径读取。Skill 仅描述当前 Markdown/Storybook/完整包流程；迁移文档中的旧模式名称用于来源追溯。Storybook HTML/Vite 适配器、播放器 HTML 和 prototype.yaml 兼容样例属于有效原型能力，不因含 HTML 或采用旧协议而删除。

优先读取相关原文，核对更新时间、实施状态与最新用户确认；摘要只用于定位。

| 位置 | 用途与注意事项 |
|---|---|
| `D:/workspace/ai-native-platform/AGENTS.md` | 平台维护约束、源码分仓说明与访问限制 |
| `D:/workspace/ai-native-platform/docs/architecture.md` | 总体架构、事实归属、能力调用可靠性、人工评审及执行边界；当前文档日期为 2026-11-12，部分接入状态已被后续记录更新 |
| `D:/workspace/ai-native-platform/docs/architecture-phases.md` | 分阶段业务范围与验收要求；区分已确认阶段和建议阶段 |
| `D:/workspace/ai-native-platform/deploy/hatchet/README.md` | Hatchet 部署和业务接入记录；顶部包含 2026-11-17 WBS 接入更新 |
| `D:/workspace/ai-native-platform/services/plane-sync/README.md` | GitLab 技术证据核对与 Plane 同步边界；其中 Temporal 描述为历史表述，现行目标引擎以更新的总体架构为准 |
| `D:/workspace/ai-native-platform/deploy/local-validation/README.md` | TodoList 试点与验收证据，不能推定整个平台已经验收 |
| `D:/workspace/ai-native-workbench` | 原型服务独立源码仓库；进入后先读取其本地指令 |
| `D:/plane-source` | 2026-11-17 部署记录指向的 Plane 业务源码位置，实施前核实 |
| `D:/plane-ops/scripts/wbs-README.md`、`D:/plane-ops/state/wbs` | 部署记录指向的 WBS 脚本说明与验证材料，使用前核实 |

以上绝对路径是当前机器的资料定位信息，不应写死为插件运行时依赖。

平台维护前，按平台仓库要求读取其 `platform-info.local.txt`。该文件包含敏感凭据，不得复制到本仓库、回复或日志。公网不可访问是用户主动设置的限制，不能因插件接入或排障擅自开放端口、改变网络限制。

## 已知平台能力与边界

以下依据相关仓库文档，本次未做实时服务验证：

- Plane 管理需求、WBS、任务、成员职责与人工业务评审；GitLab 管理版本化文档、源码、MR 与 CI 证据。
- 2026-11-17 Hatchet 部署记录：Plane 页面与 MCP 共用 WBS 服务端接口；先保存需求版本及提交意图，由专用 Worker 投递并执行 `plane-wbs-generate`；草稿保存在 Plane，明确人工批准后才创建子工作项。
- 同一记录包含真实模型生成、页面批准和驳回、Worker 重启及重复批准的验证结果；验证范围限本机私网桌面与原生 MCP，不代表所有宿主兼容或用户最终签收。
- 原型服务已有固定提交构建、设计索引、质量验证、人工确认、GitLab 合并、同包发布、历史恢复及 Plane inbox/outbox 等能力。新增接入前先审查已有实现，不重复建设。
- 截至上述部署记录，原型任务与其他流程尚未迁移至 Hatchet；不能因 WBS 已接入就推定所有研发流程已接入。
- `plane-sync` 已承担技术证据核对及专用链接同步，不自动合并、不自动确认业务验收、不覆盖 Plane 人工字段。
- 平台仓库的 `services/prototype-platform` 是暂存的运行部署副本，不能在那里继续开发，也不能因分仓而删除。原型源码修改应在独立仓库完成。
- 既有总体架构范围不包含正式软件生产发布、上线监控和缺陷回流；原型静态包发布属于已有原型能力。新增范围须有用户明确依据。

## 架构分析建议：尚未作为实施方案确认

以下是本次分析得出的建议，供后续设计讨论；不得据此自动创建任务或扩大开发范围。

1. **区分交付与运行边界。** 插件侧承载 Skills、MCP 连接配置和必要宿主适配；Gateway 作为平台服务端能力入口。最终打包及部署方式需结合宿主能力确定。
2. **Skills 指导 Agent，服务端执行业务约束。** Skills 描述工作方法和工具使用流程；权限、版本有效性、批准条件、幂等和状态转换不能只依靠提示词保证。
3. **Gateway 复用已有业务接口。** WBS 优先复用 Plane 现有服务端链路；受业务流程约束的写入不能绕过已有规则。业务能力层是逻辑边界，不意味着必须新增微服务。
4. **区分调度与执行。** Hatchet 负责调度、重试和持久等待；Workers 执行业务任务，其中可包含确定性步骤或 Agent 适配。不要将所有 Worker 都视为模型 Agent。
5. **保留两种执行路径。** 会话内 Agent 可分析、开发并登记结果；长任务可提交后台执行。二者共享任务、版本与证据契约，不要求每次分析都进入 Hatchet。既有平台架构不以 Hatchet 直接控制桌面 Codex。
6. **提供业务动作与可追踪结果。** 工具可围绕提交 WBS 生成、查询操作状态、登记评审和提交任务证据设计，而非仅映射底层 CRUD；具体名称与参数尚未确定。
7. **优先验证已有 WBS 链路。** 可用 Skills 引导分析 → MCP 提交生成 → 查询草稿 → 按既有批准规则创建任务，作为插件首个候选验证单元；此建议不是已授权开发任务。

## 接入时需保留的平台契约

以下来自已有总体架构，实施相关接入时应回到原文核对：

- 需求与人工决定、执行运行记录、代码与 CI、原型包分别保留各自权威来源，不以 Gateway 或对话历史建立第二套业务事实。
- 长任务关联业务操作 ID、执行 ID、项目 / 需求、输入版本、源码 SHA 和产物证据；请求重复或响应丢失时能对账，不重复产生业务副作用。
- 持久化提交意图与调度提交分开处理。已有 Plane Outbox 只负责其原定写入，不直接改作通用调度队列。
- 人工决定绑定真实操作者与明确版本；旧批准不能放行新候选。模型提案、引擎成功、自动验证通过和人工业务验收完成分别记录。
- 保留原型固定包、质量门禁、历史恢复及已有幂等机制；接入新入口不得重置这些能力。
- 凭据留在受控配置中，不进入仓库、工具结果、工作流历史或产物。

## 本仓库工作方式

- 2026-11-18 用户进一步确认：以现有 Gateway 为基础统一成 Singularity MCP，先核对能力覆盖和权限差异、保留已有能力、逐步合并。执行原文与 U1–U4 状态见 `docs/mcp-unification/README.md`，逐操作覆盖及实连 Schema 位于同目录。已明确统一方向，但不能把候选映射当作对等验收，不能直接删除原入口或扩建目标实例没有的业务模块。用户确认原 Plane 根地址为 `https://192.168.3.56:8445/`；地址通过本机配置读取，不写死运行代码。

- 2026-11-18 用户要求将 `plane`、`plane_acceptance` MCP 整合进插件。0.3.0 通过 `.mcp.json` 和 `scripts/plane_mcp.py` 复用本机现有连接配置，包含两组 MCP 入口；不再仅依赖宿主单独启用的工具。接入与实际验证边界见 `docs/plane-mcp-integration.md`。这不是新增 Gateway 服务；`plane` 上游连接失败不得记为业务验收通过。

- 2026-11-17 用户明确要求补齐并安装 Codex 完整插件。当前 `.codex-plugin/plugin.json` 与 `.agents/plugins/marketplace.json` 提供 Codex 插件及本地 marketplace 包装，`scripts/install-plugin.ps1` 使用原生 CLI 安装 `singularity@singularity-local`。此前关于“宿主包装尚未实现”的记录是历史状态；Gateway 和其他宿主适配仍未实现。仅复制到用户 skills 目录不能作为完整插件安装验收。
- 2026-11-17 用户确认目录项目绑定：首次使用从业务当前目录读取绑定；未绑定则按名称搜索或粘贴链接，选择后自动保存 UUID。两个技能共用 `skills/prd/references/project-binding.md` 与 `scripts/project_binding.py`；名称不是身份，连接异常不触发重新绑定。接口与验收证据见 `docs/project-binding-verification.md`。

- 先审查已有实现与相关资料，再做修改。每项业务变更须对应用户原始要求及实现缺口，关联缺陷默认记录，不自动扩展修复。
- 多步骤任务按明确验收单元推进；计划、摘要、审查发现和本文件中的建议不能自行升级为需求。不自动创建 Goal 或任务。
- 缺少环境、账号、契约或实机证据时，明确标为待验收；文档记载不等于本次运行验证。
- 汇报分别说明实现完成、自动验证通过与最终验收完成；不得以运行成功代替业务验收。
- 用户已持续授权本地 Git 提交：完成一个独立修改并通过对应验证后，仅暂存本次相关改动并提交，报告哈希和验证结果；不得混入或回退其他改动。推送远程需按用户要求执行。无变更、非 Git 仓库或用户明确暂不提交时跳过；验证或提交受阻时说明原因，不绕过检查。
- 如需 Visual Studio 运行时调试，优先使用 `http://localhost:3001/sdk/` 的 MSVC MCP SDK Server。按 MCP JSON-RPC 调用 `initialize`、`tools/list`，先用 `DebugGetMode` 确认状态；求值与调用栈检查需处于 Break。未注册工具或 GET 返回 405 均不能据此判定服务不可用。

## 插件更新与完整重装约定

2026-11-19 用户持续授权：以后每次完成插件更新，代理自动递增版本号并完整重装，无需再次询问。此流程包含技能、参考文档、MCP 包装、安装脚本及维护约定的更新；用户明确要求暂不安装或暂不提交时遵从。

1. 先核对源码状态、`plugins/requirements/.codex-plugin/plugin.json`、`plugins/development/.codex-plugin/plugin.json` 和当前已安装版本，完成本次相关验证。每个可交付更新批次默认递增补丁版本一次；用户指定版本或变更需要其他版本级别时按实际要求处理。安装版本必须未占用现有缓存，不对运行中的同版本缓存原地覆盖。
2. 使用 `scripts/install-plugin.ps1` 经 Codex 原生 CLI 完整安装；不得用单独复制技能或缓存文件代替完整重装。安装前检查包内没有凭据及不应分发的本地产物。
3. 验证 `codex plugin list --marketplace singularity-local --json` 返回的版本与清单一致，且 `installed=true`、`enabled=true`；核对新版本缓存中的相关内容与源码一致，并运行适用的技能或脚本验证。报告版本、验证结果和本地提交哈希，当前会话仍可能保留旧上下文。
4. Windows 缓存备份出现“拒绝访问”时，先核实目录权限与进程占用。运行中的 MCP 可能将缓存作为工作目录；保留旧会话缓存，改用未占用的新版本完整安装，不以扩大 ACL、强杀会话或手工覆盖缓存作为常规更新方式。安装失败明确记录，不将源码修改或部分文件同步宣称为安装成功。
5. 完成验证后仅提交本次相关修改与版本号；不自动推送远程。已成功安装且内容未变化的重试只核验状态，不重复递增版本或重装。


## 原型 MCP 集成

2026-11-19 用户要求将 KIOSK-1 已验证的 Storybook 与独立预览结构/状态读取能力整合进插件。0.3.10 新增 `singularity_prototype`，由 `scripts/prototype_mcp.py` 按本机项目注册表路由；不写死项目路径/端口、不取代 Plane、不自动修改上游业务状态。技能参考与可复用项目侧适配模块位于 `skills/prd/references/prototype-mcp.md` 和 `skills/prd/assets/prototype-inspection`。保持显式项目/会话、快照新鲜度和只读边界；不要把代理可达当作宿主已加载或人工验收。
