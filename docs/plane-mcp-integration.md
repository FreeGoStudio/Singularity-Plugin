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
