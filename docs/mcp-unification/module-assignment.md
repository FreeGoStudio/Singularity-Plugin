# 工作项模块分配

2026-11-18 用户原文：“访问plane的能力的mcp增加工作项的模块分配的功能”。

缺口：Plane 原生模块接口已存在，插件的 HTTP Gateway 未暴露关联工具，OAuth 操作表未登记对应访问范围。本次在实际服务源码 `D:/plane-source` 实现，不在插件启动器重复建设业务服务。源码提交 `f5a0db9cba`。

## 可用工具

全部要求显式 `workspace`、`project_id`，模块及工作项使用 UUID。

| 工具 | 其余参数 | 用途 |
|---|---|---|
| `list_project_modules` | 可选 `query` | 列出项目活动模块，保留原生分页 |
| `list_module_work_items` | `module_id`、可选 `query` | 读取模块关联工作项 |
| `assign_module_work_items` | `module_id`、非空 `item_ids` 数组 | 单个或批量分配 |
| `remove_module_work_item` | `module_id`、`item_id` | 取消指定关联，保留工作项 |

读取沿用 `workitems:read`，分配和取消关联沿用 `workitems:write`；仍由 Plane 检查当前成员和角色。没有开放模块创建/修改/删除的 OAuth 操作。旧入口继续保留。

分配复用原生 `module-issues` POST，不承诺自动替换其他模块关联。原生接口可能过滤非本项目 ID，调用后应通过关联列表逐项核验。取消关联传工作项 ID，不是桥接记录 ID。原接口没有幂等回执或工作项版本锁，未给新工具虚构这些参数；网络响应不确定时提示先读回状态再决定重试。

## 验证与部署

- 实现完成：4 个工具、Schema、说明、路由与 OAuth 操作登记；没有修改模块业务实现。
- 自动验证通过：Gateway 构建、25 项测试、Lint 零警告；隔离 PostgreSQL 上 18 项原生契约测试，包含 OAuth 读写范围、管理员/成员/访客/失效成员权限，以及移除关联不删除工作项。
- 实机验收通过：当前 PC 私网，通过插件 stdio → HTTP Gateway 发现 25 个工具。在 Singularity 项目创建唯一标记临时模块和工作项，完成分配、读回、取消关联、确认工作项保留，并清理两项临时数据。
- 仅更新 API 和 Gateway 镜像 `module-assignment-f5a0db9cba`；没有数据库迁移、网络配置或其他服务镜像变更。配置、数据库及停止后的 Gateway SQLite 已备份。运行证据位于 `D:/plane-ops/state/module-assignment`，构建证据位于 `D:/plane-ops/artifacts/module-assignment-f5a0db9cba`。
- 本次实机写入覆盖当前账号的单项关联；批量参数转发由自动测试覆盖。未声称全部角色实机、全部分页或原工具全部参数对等，也不代表用户最终业务签收。覆盖基线继续保持 `parity_verified=false`。

复验命令（会创建并清理临时模块和工作项；须有对应项目权限，旧 Plane 默认工作空间须一致）：

```powershell
uv run --index-url https://pypi.org/simple --script scripts/check-module-assignment.py --workspace <工作空间> --project-name <项目名称> --output <仓库外报告.json>
```

工具契约已重新实连采集，并逐项确认原有工具 Schema 未变；模块的 3 项原 action 新增候选映射，不删除旧操作。
