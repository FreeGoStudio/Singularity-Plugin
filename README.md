# Singularity Plugin

Singularity AI 原生开发平台的 Agent 插件仓库。当前已迁入需求原型工具链，采用 **Markdown 需求文档 + Storybook 交互原型 + 平台完整包交付**。

| 入口 | 职责 |
|---|---|
| [prd](skills/prd/SKILL.md) | 澄清需求、业务模型、PRD/BDD、Storybook 原型与需求包 |
| [prototype-publish](skills/prototype-publish/SKILL.md) | 经既有平台核验预览或固定候选的完整包交付 |

Plane 负责需求、任务和人工业务决定；GitLab 保存版本化资料、源码与技术证据；独立原型服务负责构建、预览、归档、发布和恢复。插件内置 `plane`、`plane_acceptance` 两组 MCP 入口，复用现有服务和本机鉴权；未新增 Gateway 服务或其他宿主适配。

## Codex 插件安装（推荐）

本机需有支持 `codex plugin` 的 Codex CLI、`uv`，以及已配置的两组 Plane 连接。在仓库运行：

```powershell
./scripts/install-plugin.ps1
```

安装器通过 Codex 原生命令注册本地 marketplace 并安装、查询 `singularity@singularity-local`，不是复制技能到用户 skills 目录。插件清单位于 `.codex-plugin/plugin.json`，marketplace 索引位于 `.agents/plugins/marketplace.json`；插件包含 `prd` 与 `prototype-publish` 两个技能入口及其参考资料和脚本。

安装成功后通过 `codex plugin list --marketplace singularity-local --json` 核对 `installed` 和 `enabled`。新对话使用插件入口；当前对话已有的技能和工具上下文可能仍保留。插件安装会注册包内 MCP 入口，不写入凭据或部署平台。若此前单独安装了同名技能，可将其移出用户 skills 目录，避免重复入口；安装器不会自行删除这些目录。

本地 marketplace 指向此仓库，请保留仓库路径。Codex 将本地插件目录复制到缓存，安装前不要在仓库内放置凭据或其他不应随包复制的文件。每次插件更新由代理自动递增版本号（默认补丁版本）并运行完整安装，无需重复确认；安装后核对版本、启用状态和缓存内容。具体流程见 [插件维护约定](AGENTS.md#插件更新与完整重装约定)。Windows 上运行中的 MCP 进程可能占用旧版本缓存作为工作目录，同版本重装会在备份重命名时返回“拒绝访问”；此时使用新版本目录完整安装，保留旧会话所需缓存，不修改 ACL 或强制终止会话。

## Plane MCP 能力

统一为 Singularity MCP 的推进依据与当前差异见 [覆盖与权限基线](docs/mcp-unification/README.md)。当前仍保留两组入口；候选重叠不代表已等价，尚未退出任何已有能力。

`.mcp.json` 将两组能力随插件安装，启动脚本从 `CODEX_HOME/config.toml`（默认 `~/.codex/config.toml`）读取 `mcp_servers.plane` 和 `mcp_servers.plane_acceptance`。也可用 `SINGULARITY_MCP_CONFIG` 指定仓库外的同结构 TOML 文件；不要把连接文件放进插件目录。

- `plane`：复用原有 stdio `command`、`args`、`env`、`cwd`，提供项目、工作项、周期、模块、成员等现有通用工具。
- `plane_acceptance`：复用原有 HTTP `url`、`http_headers_helper`、`http_headers`、`env_http_headers` 和 `bearer_token_env_var`，提供项目查找、仓库关联、讨论结果、WBS 生成/查询/评审等服务端能力。通过固定版本 `mcp-proxy` 转接为插件 stdio，工具清单和参数由服务端提供。

原配置的 `enabled=false` 只表示旧宿主入口禁用，不阻止插件入口启动；插件安装不修改旧入口的状态。避免同时启用两套重复入口。插件复用本机可信鉴权脚本，鉴权结果仅在进程内传递；TLS 使用系统信任库并保持证书校验。首次启动由 `uv` 从 PyPI 安装依赖，需要网络；之后可使用缓存。鉴权脚本在 MCP 启动时执行，凭据更新后重启对应连接。

业务调用继续遵循原服务权限与人工批准规则，不能用通用 CRUD 绕过 WBS 批准或验收。插件未增加自动批准、自动创建任务等行为。不同宿主可能给工具添加插件命名空间，调用前按实际工具定义发现，不硬编码完整前缀。

只读连接验证（不创建或修改业务数据）：

```powershell
uv run --index-url https://pypi.org/simple --script scripts/check-plane-mcp.py
python -X utf8 -m unittest discover -s scripts/tests -p test_plane_mcp.py -v
```

验证边界见 [MCP 集成记录](docs/plane-mcp-integration.md)。

### 配置 Plane 地址

地址是本机配置项，不随插件版本固定。在当前 `CODEX_HOME/config.toml`（默认 `~/.codex/config.toml`）已有 `[mcp_servers.plane.env]` 表中修改 `PLANE_BASE_URL`，例如：

```toml
[mcp_servers.plane.env]
PLANE_BASE_URL = "https://plane.example.com/"
```

这里只展示地址字段；编辑时保留原 `PLANE_API_KEY`、`PLANE_WORKSPACE_SLUG` 和其他字段，不要重复创建同名 TOML 表。地址应为 Plane 实例根地址，不是 `/mcp` 或 `/api/v1`。更换实例后需核对原凭据和工作空间是否仍适用，不会自动换凭据或换绑项目。

私有 CA 场景可在同一表配置 `REQUESTS_CA_BUNDLE = "C:/path/to/trusted-ca.pem"`，指向已经验证的 CA 文件；不要关闭 TLS 校验。Gateway 的地址则是 `[mcp_servers.plane_acceptance]` 的 `url`，它与 Plane 根地址是两个不同配置。配置后重启对应 MCP 连接；无需重新安装插件。也可用 `SINGULARITY_MCP_CONFIG` 指定独立 TOML 文件，结构相同。

## 首次使用：绑定业务项目

在目标业务目录使用 `singularity:prd` 或 `singularity:prototype-publish` 时，插件先读取 `.singularity/project.json`，从当前目录向上查找到 Git 仓库/工作树根目录；非 Git 目录只检查当前目录。

没有绑定时，会提示输入项目名称搜索或粘贴 Plane 链接。插件使用现有 Plane MCP 查询可访问项目，展示工作空间、名称与简称供你选择；选中后自动保存项目 UUID、工作空间及平台连接身份，无需手工截取 UUID。绑定文件不包含凭据，项目名称只作展示缓存，项目改名后仍按 UUID 识别。此流程在技能执行时由 Agent 引导，不是安装时弹窗或全局启动钩子。

已有绑定会复用并核实当前权限；连接失败、权限不足或配置损坏时保留原绑定，不自动换绑同名项目。切换项目需明确选择新目标。绑定项目不会自动创建需求或指定当前工作项。

实现与接口契约见 [项目绑定流程](skills/prd/references/project-binding.md)，接口核验及验证范围见 [项目绑定验收记录](docs/project-binding-verification.md)。

```powershell
python -X utf8 -m unittest discover -s scripts/tests -p test_project_binding.py -v
```

## 独立技能安装（兼容入口）

SING-18 的 [需求分支与固定审查输入](skills/prd/references/requirement-branches.md) 使用完整插件的 MCP 包装：登记需求不建分支，开始 PRD／原型时分别建立 Plane 需求编号同名分支及隔离 worktree；明确提交审查才推送，并由平台读回固定 SHA。该能力不启动 AI 分析（SING-12），也不合并 main。独立技能复制不包含这条 MCP 执行链路，请使用完整插件安装。

在本仓库运行 PowerShell 安装器，可用 `-CodexHome` 指定目标目录：

```powershell
./scripts/install-skill.ps1
./scripts/install-skill.ps1 -CodexHome 'D:/my-codex'
```

默认选择 CODEX_HOME，未设置时使用用户目录下 `.codex`。prd 与 prototype-publish 相互引用，因此指定任意 `-SkillName` 仍会补齐这两个技能；已有同名技能保留备份，无关技能不变。不自动修改用户当前安装，不自动配置 MCP、账号或平台。远程安装器要求显式 `-RepoUrl` 与 `-Branch`，仅在目标版本已推送后使用；每次使用独立检出目录，不重置已有仓库。

## 工作约定

- 业务文档与原型源码写入目标项目已有资料仓库和原型仓库，不写入插件技能目录。
- 新项目遵循原型平台当前 `project.config.json` 协议与初始化器；旧 `prototype.yaml` 项目保留兼容，不自动迁移。
- 开发预览与正式交付分开；正式交付绑定固定资料/源码版本、候选、真实人工确认与明确授权，发布已确认的同一完整包。
- 缺少工具或服务时继续可独立完成的本地工作，明确未验证、未回写或未发布。

## 样例、验证与来源

- [TodoList Storybook 样例](examples/storybook-todolist/README.md)：保留旧协议的双 App 兼容样例及 Markdown PRD，不是已批准的业务交付。
- `pwsh -File scripts/tests/Test-Migration.ps1`：隔离安装、备份及截图工具验证，不覆盖用户实际技能。
- `python -X utf8 scripts/verify-migration.py`：逐项核对来源迁移清单、文件摘要及技能引用。
- [适配评估](docs/prototype-skill-assessment.md)、[迁移完成记录](docs/migration-completion.md)与[逐文件清单](docs/migration-manifest.json)：记录来源、保留/适配/排除原因及实际验证边界。

旧独立 HTML 产线、平台部署副本和本地运行数据未复制；来源工作目录保持原状。项目上下文和协作要求见 [AGENTS.md](AGENTS.md)。


## Storybook 与原型状态 MCP（0.3.10）

插件新增 `singularity_prototype`，按显式项目键接入官方 Storybook MCP 与独立预览检查 MCP，提供页面发现、结构/组件/交互读取和指定浏览器会话快照；保留原有 Plane 入口。项目地址只保存在用户本机配置，不写死到插件包。服务需要在项目侧运行，插件安装不会自动启动全部项目。

接入步骤、工具顺序及可复用模板见 [原型 MCP 接入与读取](skills/prd/references/prototype-mcp.md)。源码验证命令：`uv run --script scripts/check-prototype-mcp.py --project <项目键> --page <页面ID>`。可指定 `--plugin-root` 核验已安装缓存，或指定两个不同状态的 `--session-a` / `--session-b` 核验浏览器状态隔离。

本机 KIOSK-1 已登记并通过真实 stdio → HTTP MCP 验证；其端口与目录不是其他项目的默认值。旧的独立 MCP 注册保留以兼容已有对话，加载新插件后优先使用统一入口。
