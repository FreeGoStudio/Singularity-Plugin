# Plane MCP 集成记录

日期：2026-11-18。需求依据：用户要求“将 plane, plane_acceptance mcp 的能力整合进该插件中”。

## 实现完成

原插件只有两个技能入口，没有 MCP 声明。本次新增 `.mcp.json`，由插件清单的 `mcpServers` 引用，插件版本升为 0.3.0。安装器检查 MCP 文件和 `uv`，仍使用 Codex 原生 marketplace 安装。

`scripts/plane_mcp.py` 在运行时读取仓库外的宿主连接配置；`plane` 原样启动现有 stdio 服务，`plane_acceptance` 使用 mcp-proxy 0.15.0 转接现有 Streamable HTTP 服务。复用动态鉴权脚本，凭据不写入包、不放到进程参数；系统 CA 通过 truststore 0.10.4 加载，保持 TLS 校验。服务工具、参数和业务约束由现有服务提供，没有重新实现 Plane API 或 WBS。

原宿主连接的禁用状态保持不变；插件入口独立启用。首次使用需要已有连接配置与 uv 依赖下载条件，未将本机地址或路径固化进包。动态鉴权在启动时读取，更新后需重启连接。该集成针对当前两个连接类型，不声明任意 OAuth 配置、其他宿主或公网接入兼容性。

## 自动验证与实际连接

- 17 项 Python 单元测试通过，包括配置隔离、旧入口禁用时插件启动、鉴权结果不进入参数、鉴权失败不泄露输出，以及既有项目绑定回归。
- 迁移来源记录中的 README 摘要随本次说明更新；迁移验证与 `git diff --check` 均纳入提交前检查。
- 原生安装成功，`singularity@singularity-local` 版本 0.3.0，`installed=true`、`enabled=true`。
- Codex app-server 的 `plugin/read` 确认插件清单识别 `mcpServers=[plane, plane_acceptance]` 及原有两个技能。无会话的 MCP 状态查询仍返回旧宿主禁用入口，不能替代桌面新会话加载验收。
- 从插件缓存按包内声明启动：`plane` 初始化与工具发现成功，提供 30 个工具；项目列表只读调用失败，因为既有 `PLANE_BASE_URL` 指向的 `localhost:8089` 拒绝连接（WinError 10061）。这属于当前上游服务连接条件，不修改地址或部署来掩盖失败。
- `plane_acceptance` 初始化、19 个工具发现及 `get_current_user` 只读查询成功；包含 WBS 生成/查询/评审、项目与工作项查询、仓库关联和讨论结果工具。

复查命令：`uv run --index-url https://pypi.org/simple --script scripts/check-plane-mcp.py`。脚本仅做初始化、工具发现和只读调用；业务响应不打印。任何业务探测失败返回非零，且工具返回错误时仍检查另一连接。

## 最终验收条件

插件接入实现、安装和上述协议验证已完成。`plane` 的实际业务读取待原上游连接恢复后复验；桌面新对话中的工具加载和用户业务操作尚未最终验收。未执行写入、删除、WBS 生成或人工批准操作，未声明这些业务流程已验收；未改变平台部署、网络限制或旧宿主 MCP 配置。

## 0.3.1：宿主加载修复（2026-11-18）

需求依据：用户要求检查当前聊天未直接加载 Singularity 专用工具的原因并修复。

0.3.0 的插件入口与用户配置中的旧 `plane`、`plane_acceptance` 同名。旧入口为 `enabled=false`；宿主状态查询只返回 `pluginId=null` 的旧入口。0.3.1 将插件入口改为 `singularity_plane`、`singularity_plane_acceptance`，启动参数仍读取旧连接名作为连接与鉴权来源，不改动旧入口启用状态或凭据。重新安装后，宿主识别两个入口的 `pluginId=singularity@singularity-local`。

另一个实际宿主启动问题是 Windows Python 输出编码：宿主报告 `stream did not contain valid UTF-8`，随后 `plane` 初始化连接关闭。插件启动环境明确设置 `PYTHONUTF8=1`、`PYTHONIOENCODING=utf-8` 后，同一宿主探测成功发现 30 个工具；Acceptance 成功发现 19 个工具。独立协议探测原先继承完整 shell 环境，无法覆盖这个差异，因此检查脚本也同步传入清单声明的环境。

验证：17 项 Python 测试通过；通过 Codex app-server 的 `mcpServerStatus/list` 按入口查询，两组工具均返回正确插件归属、`toolsError=null`，共 49 个工具。Acceptance 当前用户读取成功，当前绑定的 jqb / Singularity 项目详情已实际读取成功。旧 Plane 上游 localhost:8089 仍拒绝连接，这是原有业务连接问题，不影响本次工具发现验收，未修改其部署或地址。

桌面当前聊天的工具快照尚未刷新，不能将独立宿主探测替代当前聊天最终验收。尝试现有 app-server 控制通道返回 Windows socket error 10050，未强制退出正在执行工作的桌面进程。需要重新加载桌面连接（若仍无工具则重启 Codex）后，在聊天中复验专用工具。无会话状态查询的 runtimeStatus 为 null，仅代表该查询未绑定聊天；工具目录与插件归属均已实际返回。
