# Singularity 插件仓库

同一仓库维护两个 Codex 插件，共用项目协议、连接配置和 MCP 实现。

| 插件 | 安装 ID | 职责 |
|---|---|---|
| Singularity需求 | `singularity-requirements@singularity-local` | 需求登记与澄清、PRD/BDD、Storybook 原型、评审和固定包交付 |
| Singularity开发 | `singularity-development@singularity-local` | 平台任务执行、局部代码检查、调试、审查、测试与验收证据 |

当前两个插件及共享运行时版本为 **0.4.44**。Storybook 初始化使用个人 Plane 授权克隆公司项目绑定的文档和原型仓库。GitLab 读取凭据由服务端按需签发和保管。

在 Singularity需求 中输入 `初始化`，会复用个人账号并核实文件夹绑定；未绑定时自动选择唯一可访问项目，多个项目只需选择一次，然后准备 Storybook 工程和依赖。新电脑可由管理员预设用户环境变量 `SINGULARITY_GATEWAY_URL`（组织的 HTTPS MCP 地址）；未预设时首次提供该地址。首次个人授权使用系统浏览器，登录凭据留在系统凭据库。[初始化与项目选择](skills/prd/references/project-binding.md#初始化时的账号与文件夹绑定)。

0.4.22 约定 Storybook 独立评审面板承载模拟操作，开发默认采集业务画面、结构与反馈。

0.4.19 明确 PRD 审查通过现有 MCP 按固定 SHA 与运行查询，在对话中展示结果；保留仅查询、异常重试与采用授权边界。[验证说明](docs/prd-review-display-verification.md)。

0.4.18 允许指定本地资料在远端未核实时进行只读分析，仅推荐下一任务不再默认建立状态记录；保留项目写入、实施检查、平台审批与交付约束。[验证说明](docs/readonly-recommendation-verification.md)。

0.4.17 将 PRD 入口改为按操作加载阶段规则，保留既有业务约束，修正默认提示词和安装约定中的 manifest 路径。

0.4.16 修正文档审查授权、离线包校验与发布资料前置，统一需求恢复记录定位，并补齐已有文档验收范围更新流程。[核验记录](docs/skill-conflict-verification.md)。

0.4.15 补齐需求与开发技能的[本地提交收尾](references/commit-closeout.md)：按有效需求核对历史差异、阻塞解除后补提交，并核对验证与拟提交状态。规则单一源码随两个插件分发，不改变推送和发布授权。

0.4.14 增加原型标注共享运行模块、三种阅读模式接线与固定索引读取工具 `prototype_documentation`。沿用 YAML 需求包，模块按原型工作台固定提交分发，旧项目不自动迁移。使用与边界见 [原型标注](skills/prd/references/prototype-annotations.md)，实施和验证见 [记录](docs/annotation-implementation.md)。

## 安装

需要 Codex CLI、Python 和 uv。在仓库运行：

```powershell
./scripts/install-plugin.ps1
```

默认完整安装两个插件。可用 `-Plugin requirements` 或 `-Plugin development` 单独安装；任一个都会配置共享运行时。不要只执行 `codex plugin add` 就认为共享 MCP 已安装。安装后刷新宿主 MCP 或重启 Codex，保留原对话即可。

安装器先从白名单源码构建 `.dist/<版本>/`，调用原生 Codex CLI 安装插件，再配置用户目录 `singularity/runtime/<版本>/`。不会分发整个仓库、`.git`、`.local`、凭据、构建输出或运行状态。已安装同版本且启用时跳过重复安装；验证脚本核对缓存字节，不原地覆盖已有运行时版本。

## 共享 MCP 与重复注册

两个插件包不各自声明 MCP。安装器在宿主配置中维护唯一的三组注册：

- `singularity_plane`：保留原 Plane 的完整接口覆盖。
- `singularity_plane_acceptance`：现有平台 Gateway，包括项目、工作项、WBS 和验收相关接口。
- `singularity_prototype`：多项目 Storybook 与独立预览结构、交互和会话状态读取。

旧 `singularity@singularity-local` 迁移后禁用，缓存保留供旧会话退出与回滚；原 `plane` / `plane_acceptance` 配置保留凭据但禁用直接注册。与已登记原型 MCP URL 完全相同的直接注册也禁用，避免 KIOSK-1 等重复暴露。其他插件与无关 MCP 不改动。更新配置前在用户目录保存备份，不将备份写入仓库。

两个插件的分工是技能和工作流边界，不是平台权限隔离；真正权限由上游服务执行。卸载一个插件不会移除共享运行时或影响另一个插件；二者均不用时，共享 MCP 需另行显式移除。插件安装不自动启动项目 Storybook/预览服务。

## 源码布局

- `plugins/requirements`、`plugins/development`：两个独立 manifest。
- `skills/prd`、`skills/prototype-publish`：需求侧技能。
- `skills/development`、`skills/task-list-development`：开发侧技能。
- `scripts/plane_mcp.py`、`scripts/prototype_mcp.py`、根 `.mcp.json`：唯一维护的共享实现与注册模板。
- `scripts/build-plugins.py`：按职责生成独立包；生成副本不手工维护。
- `.agents/plugins/marketplace.json`：仅两个新插件入口，指向生成包。

清单开发技能来自本机已使用的同名技能快照，已纳入本仓库独立版本管理，运行不依赖用户原技能目录。0.4.1 已从开发插件移除 WBS 技能和全面代码差距核验职责；个人原有 WBS 技能与旧缓存不受影响。接入说明见 [拆分与验收](docs/plugin-split.md)。

## 使用与交接

需求阶段按 [prd](skills/prd/SKILL.md) 工作，发布固定包按 [prototype-publish](skills/prototype-publish/SKILL.md)；开发阶段从 [development](skills/development/SKILL.md) 进入。需求按 [L1/L2/L3 交付规格](skills/prd/references/requirement-levels.md) 生成材料：L1 工作项与验收条件，L2 轻量说明及按需原型，L3 完整需求与验收场景、涉及用户交互时提供原型。三种等级分别使用工作项、轻量说明和完整 PRD 模板，按需读取，保留共同的验收条件与确认来源。按实际产物准备仓库，显式初始化双仓库仍自动完成。交接包括项目/需求标识、等级及依据、确认来源、实际需求材料、验收点及待确认项；文档与已交付原型引用固定版本。平台 AI 负责全面代码差距核验与 WBS；开发插件仅检查当前任务相关实现，普通差距在授权范围内实现，范围或规则冲突反馈平台重新核验。平台现有 WBS 源码尚未接入仓库读取，不能将文本任务生成当作已完成源码核验，详见 [能力核对](docs/platform-code-gap-audit.md)。

原型接入、AI 查询顺序、当前会话与初始状态区别见 [原型 MCP](skills/prd/references/prototype-mcp.md)。当前 KIOSK-1 连接保留在本机注册表，项目地址不写死进插件。新项目须按协议接入，不能把任意静态网页当作实时状态服务。

## 验证

```powershell
uv run --with tomlkit==0.13.3 python -m unittest discover -s scripts/tests
uv run --with "authlib>=1.6,<2" --with "httpx>=0.28,<0.29" --with truststore==0.10.4 --with "keyring>=25,<26" --with "filelock>=3.16,<4" python scripts/tests/account_gateway_checks.py
python skills/task-list-development/scripts/test_state.py
python scripts/check-plugin-install.py
uv run --script scripts/check-plane-mcp.py --plugin-root <共享运行时目录>
uv run --script scripts/check-prototype-mcp.py --plugin-root <共享运行时目录> --project <项目键> --page <页面ID>
```

检查插件包隔离、技能链接、无重复 MCP、重复执行幂等、凭据保留及安装缓存一致性；实连只读调用与业务写入验收分开。既有迁移记录见 [迁移说明](docs/migration-completion.md)，Plane 能力覆盖见 [覆盖基线](docs/mcp-unification/README.md)。历史迁移清单中未改动文档的摘要失配不代表本次插件验证通过或失败，应分别报告。
