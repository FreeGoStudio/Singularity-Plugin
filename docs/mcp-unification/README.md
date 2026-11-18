# Singularity MCP 渐进统一：覆盖与权限基线

日期：2026-11-18。本次授权原文：“按你的建议，以现有 Gateway 为基础统一成 Singularity MCP，先核对两组能力的覆盖和权限差异，保留已有能力，再逐步合并。”

最新增量（2026-11-18）：用户要求“访问plane的能力的mcp增加工作项的模块分配的功能”，随后补充“还需要支持可以创建模块”“把模块的修改和删除功能也补齐”。已增加模块创建、修改、删除、查询、关联读取、批量分配和取消关联 7 个工具，实连 Gateway 为 **28 个工具**；原有工具 Schema 全部保留不变。当前覆盖登记为 207 个原操作、19 个候选映射及 28 个 Gateway 工具。下文 U1/U2 数字为当时历史记录。实现、部署和验证边界见 [工作项模块分配](module-assignment.md)。

后续用户确认原 Plane 地址应为 `https://192.168.3.56:8445/`，并要求地址可配置。本文记录第一个验收单元 U1：能力及权限核对。不会把工具发现成功等同于操作对等、把源码实现等同于部署完成。

## U1 结果

- 已实连获取完整工具 Schema：[tool-contracts.json](tool-contracts.json)。仅保存公开协议定义，不保存身份资料、业务响应、连接配置或凭据。
- 原 Plane 有 30 个工具，按 `action` 展开为 206 个 action，加上独立的 PQL 参考操作，共 **207 个操作单元**。
- 当前 Gateway 实连 **21 个工具**；本轮初次发现 19 个，复核时 `resolve_project_repository`、`read_bound_project_repository` 已上线，最终基线按 21 个记录。
- 13 个原操作找到 Gateway 候选，**尚无一项完成同身份的端到端等价证明**。其余 194 项仍保留原入口；不是认定这些操作都在当前实例可用。
- [覆盖表](coverage.md)列出全部 30 个工具，[coverage.json](coverage.json)逐项记录 207 个原操作及 21 个必须保留的 Gateway 工具。
- 本阶段没有删除、禁用、重命名任一业务入口，没有将失败操作静默转到另一份凭据。统一入口尚未完成。

## 覆盖差异与优先次序

1. **已有候选，先做字段及权限对等**：项目列表/详情，当前用户/项目成员，状态/标签列表，工作项列表/详情/标识符定位/搜索/创建/更新/删除。候选关系不是直接别名：旧项目列表使用 projects-lite；Gateway 可见项目搜索结果、分页和字段不同。旧工作项可使用 PQL、工作空间列表、归档、统计等参数，不能只迁移名称相近的 CRUD。
2. **原生 API 已有相关家族，Gateway 未覆盖**：评论、链接、活动、周期、模块、收件箱，项目/状态/标签管理，以及附件、关系的部分操作。必须核对具体 action：关系原生路由只有 GET/POST，不能据此承诺旧工具的 DELETE 或关系定义管理；附件元数据接口不等于上传和下载全链路。
3. **当前原生 API 根路由没有注册对应家族**：客户及属性/请求、initiative、milestone、page/collection、project_estimate、release 及标签、template、work_log、workitem_property/type、workspace 设置等。工具声明来自通用 Plane MCP，不能自动视作当前平台已具备能力。保留原入口并核实原实例/版本支持；禁止为了完成合并自行开发这些业务模块。
4. **Gateway 独有能力完整保留**：WBS 提交/状态/版本绑定评审、讨论 prepare/commit、授权能力提示、仓库关联/读取及资料/原型仓库绑定读取。原生工作项 CRUD 不强制套用讨论归档的二阶段流程；WBS 批准也不能用直接创建子项代替。

## 权限与行为差异

| 项目 | 原 Plane 连接 | 现有 Gateway | 合并要求 |
|---|---|---|---|
| 凭据来源 | 本机 PLANE_API_KEY；SDK 发送 X-Api-Key | HTTP bearer；每次调用检查原授权并交换独立 Plane audience 的短期凭证 | 先核对真实主体及实例；不能复制另一份凭据作为无提示兜底 |
| 工作空间 | PLANE_WORKSPACE_SLUG 提供默认上下文 | 多数业务参数显式携带 workspace；项目解析受当前可见范围限制 | 保留明确工作空间，不能把旧默认值自动换成另一个可访问空间 |
| 业务权限 | 由目标实例 API 及当前用户权限决定 | 调用原生 API 或既有扩展服务，服务端重验成员/角色 | 同用户、同资源、同操作对等；不能只用管理员成功证明 |
| OAuth 范围 | 当前 stdio 配置使用 API Key | 原生 PAT 保留原生权限；OAuth 受明确 scopes 限制 | 新工具须登记操作范围，旧 OAuth 不自动扩权 |
| 范围覆盖 | 30 个聚合工具的声明不证明目标 API 支持 | operations.py 当前仅登记部分原生读及工作项写操作；PAT 与 OAuth 路径不同 | 新封装工具不能仅通过 PAT 测试而忽略 OAuth 拒绝或错误授权 |
| 幂等 | 原工具参数未提供 Gateway 的幂等键 | 工作项写支持 idempotency_key；原生业务持久化回执 | 保留原本可选语义，不增加所有操作必须人工批准的规则 |
| 并发 | manage_assignee/manage_label 为读集合、改集合、写回 | 工作项 PATCH/DELETE 可带 expected_updated_at，原生共享锁与冲突响应 | 不因转接丢失版本冲突，不盲目重试写入 |
| 字段/结果 | action 聚合参数，SDK 构造请求和返回 | 明确业务工具、fields/query，原生字段校验 | 核对空值/省略值、默认值、字段、分页与结构，不能只转换工具名 |
| TLS | requests 默认信任与 Windows 系统库不同 | 已使用系统信任库的 HTTP 转接 | 使用受信任 CA，不能关闭校验来通过验收 |

源码证据：Plane 仓库提交 `bc2c1ea5130bf74ccde427321a8d3ad9e7567f7b`，`apps/mcp-gateway/src/core.ts`、`src/main.ts`、`apps/api/plane/singularity/operations.py`、`authentication.py`、`apps/api/plane/api/urls/__init__.py` 及其导入路由。原连接 SDK 的 `plane_mcp/client.py`、`tools/workitem.py` 与 `plane/api/base_resource.py` 用于核对默认空间、凭据和集合修改行为。历史 `native-api-parity.md` 证明已有实现背景，不替代本次实机验证。

## 初次核对的连接问题（已恢复，见下节）

原地址 localhost:8089 在本轮复测仍无法完成查询。收到用户明确地址后，仅更新本机连接的 `PLANE_BASE_URL`，并给原 SDK 配置已核对 SHA256、系统已信任的现有公司 CA 文件为 `REQUESTS_CA_BUNDLE`；不更换 API Key 或工作空间，不改变平台服务或网络配置。

新地址可达；使用现有旧 API Key 的原生当前用户查询返回 **HTTP 403**。配置 CA 后原 MCP 的项目列表查询仍返回 403，服务明确报 `Given API token is not valid`，证书错误已消除，不能宣称身份一致。原 workspace 配置也未确认属于新实例。Gateway 的当前用户查询成功，且最新 tools/list 返回 21 个工具；过程中曾出现初始化连接关闭，末次复核成功，未修改其服务。必须通过受控本机配置更新旧连接的有效令牌并确认工作空间，才能完成同身份等价验证；不要求在聊天中发送密钥。

自动验证：21 项 Python 测试通过（含原项目绑定和启动器回归、遗漏操作/遗漏 WBS/将未验证候选标为对等的拒绝检查）；覆盖验证登记全部 207 + 21 项，迁移摘要验证通过。实连检查因原 Plane 的 403 返回非零，未隐藏失败或标为最终验收完成。

## 同日后续：授权恢复及只读样本

用户提供新的令牌并明确确认“改为 jqb”。仅在本机配置更新 API Key 和默认工作空间；令牌、用户 ID、项目 ID、成员资料和业务正文不进入本仓库。

实连两个 MCP 的 `member.me` / `get_current_user` 返回同一用户 ID，当前用户结果字段和值一致。两边的项目列表调用均成功，样本包含相同的 3 个项目 ID。此前的无效令牌和默认工作空间问题已解决，不能继续作为当前阻塞理由。

进入 U2 后，新增 `scripts/check-plane-parity.py`，对同用户的只读样本作比较。报告只保存布尔结果、计数和字段名称，不保存响应值：

- [Singularity 项目样本](read-samples-singularity.json)：7 组读取全部调用成功。5 个状态和 4 个标签结果完全一致；项目详情原工具多出 `sort_order` 字段；5 个成员、10 个工作项的 ID 集合一致，但完整结果不相同；项目列表的完整结果也不相同。
- [首个可见项目样本](read-samples.json)：项目列表和详情可读，状态/标签/工作项读取在两侧均被拒绝。拒绝是该资源上的权限结果，不能推断为全局令牌无效；该样本不能作为对应操作的正向验收。
- 原 `member.list_project` 不接受 `per_page`，虽然聚合工具 Schema 列出该参数；采样器按 action 契约调用。不能仅凭聚合 Schema 推定所有参数适用于所有 action。

这证明当前用户和部分资源读取一致，不代表两份授权范围完全一致、全部角色和分页等价，也不覆盖写入、删除、幂等、版本冲突、WBS 批准等行为。`coverage.json` 的 `parity_verified` 全部保持 false，所有原能力继续保留。下一步应按原参数及返回契约适配和验证这些差异，不能通过丢字段或删功能直接替换。

复核样本命令：`uv run --index-url https://pypi.org/simple --script scripts/check-plane-parity.py --workspace jqb --project-name Singularity --output <候选报告.json>`。省略项目名称时只取第一页第一个可见项目；显式名称在第一页不唯一或不存在则失败，不自动换项目。采样成功退出只表示调用和比较完成，报告中的 `full_parity_verified=false` 不因退出码为零而改变。

本次验证：26 项 Python 测试、207 + 21 项覆盖登记、迁移摘要检查均通过。Singularity 正向采样退出码为 0；首个可见项目的受限读取采样保留非零退出码。未执行业务写入，也未移除任何旧工具。

## 后续合并单元及退出条件

| 单元 | 对应用户要求 | 当前状态与退出条件 |
|---|---|---|
| U1 覆盖与权限基线 | 先核对，保留已有能力 | 已完成契约、源码差异和当前两连接同身份核对；不等于所有角色权限矩阵通过 |
| U2 重叠能力收敛 | 以现有 Gateway 为基础 | 已完成同用户 7 组只读样本，发现结构差异；仍需验证 13 项候选的全部原参数和副作用；禁止按候选数删除旧工具 |
| U3 原入口独有能力迁入 | 保留已有能力、逐步合并 | 按真实已注册 API 操作逐项扩展 Gateway；沿用原服务权限及 scopes，验证后才退出对应旧操作；未提供的业务模块不自动新增 |
| U4 统一入口切换 | 统一成 Singularity MCP | 全部需要保留的操作有可用路径；处理现有项目绑定中的 mcp_server 别名、宿主重名和旧会话兼容；再切换单入口并撤下旧入口 |

上述阶段来自本次用户明确授权，不等于已实现。U2/U3 的每个原子单元分别验证与提交；不因账号或环境缺证扩大业务范围。

复核：

```powershell
uv run --index-url https://pypi.org/simple --script scripts/audit-plane-mcp.py --output <仓库外的候选快照.json>
python -X utf8 scripts/verify-mcp-coverage.py
uv run --index-url https://pypi.org/simple --script scripts/check-plane-mcp.py
```

更新基线前审核契约差异；不能覆盖旧快照来掩盖工具减少。`verify-mcp-coverage.py` 确保每项原操作和 Gateway 工具都被登记，不证明业务权限等价。
