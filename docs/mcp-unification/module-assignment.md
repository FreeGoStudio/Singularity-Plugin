# 工作项模块分配

2026-11-18 用户原文：“访问plane的能力的mcp增加工作项的模块分配的功能”。

同日补充原文：“还需要支持可以创建模块”。新增 `create_module`，源码提交 `357366b011`，沿用原生模块创建及字段校验。

随后补充原文：“把模块的修改和删除功能也补齐”。新增 `update_module`、`delete_module`，复用原生模块详情接口。

缺口：Plane 原生模块接口已存在，插件的 HTTP Gateway 未暴露关联工具，OAuth 操作表未登记对应访问范围。本次在实际服务源码 `D:/plane-source` 实现，不在插件启动器重复建设业务服务。源码提交 `f5a0db9cba`。

## 可用工具

全部要求显式 `workspace`、`project_id`，模块及工作项使用 UUID。

| 工具 | 其余参数 | 用途 |
|---|---|---|
| `create_module` | `fields`，其中 `name` 必填 | 创建项目模块 |
| `update_module` | `module_id`、`fields` | 部分更新，省略的字段保持原值 |
| `delete_module` | `module_id` | 删除模块及其关联，保留工作项本身 |
| `list_project_modules` | 可选 `query` | 列出项目活动模块，保留原生分页 |
| `list_module_work_items` | `module_id`、可选 `query` | 读取模块关联工作项 |
| `assign_module_work_items` | `module_id`、非空 `item_ids` 数组 | 单个或批量分配 |
| `remove_module_work_item` | `module_id`、`item_id` | 取消指定关联，保留工作项 |

读取沿用 `workitems:read`，创建、修改、分配和取消关联沿用 `workitems:write`；删除模块要求 `workitems:delete`。仍由 Plane 检查当前成员和角色；删除仅允许符合原生权限的管理员或创建者。旧入口继续保留。

创建支持原生字段 `name`、`description`、`start_date`、`target_date`、`status`、`lead`、`members`、`external_source`、`external_id`。目标项目须已启用模块功能。重复名称、无效日期和权限不足按原生接口返回错误，不自动复用同名模块。没有幂等回执；响应不确定时先查询模块列表核对再决定重试。

修改支持同一组原生可写字段，保留 null、空集合与省略值的区别；归档模块不可编辑。删除不存在的模块返回原生错误，不当作成功。修改/删除没有原生版本锁或幂等回执，响应不确定时须核对状态再决定重试，不能把活动模块列表中未出现直接当作已删除证明。

分配复用原生 `module-issues` POST，不承诺自动替换其他模块关联。原生接口可能过滤非本项目 ID，调用后应通过关联列表逐项核验。取消关联传工作项 ID，不是桥接记录 ID。原接口没有幂等回执或工作项版本锁，未给新工具虚构这些参数；网络响应不确定时提示先读回状态再决定重试。

## 首轮分配能力验证与部署（历史）

- 实现完成：4 个工具、Schema、说明、路由与 OAuth 操作登记；没有修改模块业务实现。
- 自动验证通过：Gateway 构建、25 项测试、Lint 零警告；隔离 PostgreSQL 上 18 项原生契约测试，包含 OAuth 读写范围、管理员/成员/访客/失效成员权限，以及移除关联不删除工作项。
- 实机验收通过：当前 PC 私网，通过插件 stdio → HTTP Gateway 发现 25 个工具。在 Singularity 项目创建唯一标记临时模块和工作项，完成分配、读回、取消关联、确认工作项保留，并清理两项临时数据。
- 仅更新 API 和 Gateway 镜像 `module-assignment-f5a0db9cba`；没有数据库迁移、网络配置或其他服务镜像变更。配置、数据库及停止后的 Gateway SQLite 已备份。运行证据位于 `D:/plane-ops/state/module-assignment`，构建证据位于 `D:/plane-ops/artifacts/module-assignment-f5a0db9cba`。
- 本次实机写入覆盖当前账号的单项关联；批量参数转发由自动测试覆盖。未声称全部角色实机、全部分页或原工具全部参数对等，也不代表用户最终业务签收。覆盖基线继续保持 `parity_verified=false`。

复验命令（会创建、修改并删除临时模块和工作项；须有对应项目权限及删除授权）：

```powershell
uv run --index-url https://pypi.org/simple --script scripts/check-module-assignment.py --workspace <工作空间> --project-name <项目名称> --output <仓库外报告.json>
```

工具契约已重新实连采集，并逐项确认原有工具 Schema 未变；模块的 3 项原 action 新增候选映射，不删除旧操作。

## 创建模块增量验证与部署（历史）

- 实现完成：新增 `create_module` 与原生创建操作的 OAuth 范围登记；项目模块开关、角色及字段校验沿用原生实现。
- 自动验证通过：26 项 Gateway 测试、构建及零警告 Lint；23 项后端契约测试，包括只读授权拒绝、读写字段、重名拒绝、无效日期、模块未启用，以及管理员/成员/访客/失效成员权限。初次测试因夹具默认关闭模块导致 3 项失败，明确启用测试项目模块后全量通过，未改变业务规则。
- 实机验收通过：当前 PC 私网通过 `create_module` 创建唯一标记临时模块，再分配工作项、读回、取消关联；工作项保留，临时模块和工作项已清理。工具发现为 26 项，原有 25 项 Schema 无变化；不代表用户最终业务签收。
- 固定源码提交 `357366b011`，API/Gateway 镜像标签 `module-create-357366b011`，仅更新这两个服务，无迁移和网络配置变更。复用既有部署脚本；备份 `D:/plane-ops/backups/20261118-083556-module-assignment`。
- 证据：`D:/plane-ops/state/module-assignment/create-live-result.json`、`create-tool-contracts.json` 和 `deployment.json`；构建记录 `D:/plane-ops/artifacts/module-create-357366b011/build.json`。首轮部署与实测证据已分别保留为 `assignment-deployment.json`、`assignment-live-result.json`。
- 复验脚本现通过 Gateway 创建模块，原入口仅用于清理测试模块；仍不宣称完整旧工具参数对等。

## 修改与删除增量验证与部署（当前）

- 实现完成：`update_module` PATCH、`delete_module` DELETE 及 OAuth 操作登记，源码提交 `9c26157d3f`，无模块业务实现变更。
- 自动验证通过：27 项 Gateway 测试、构建及零警告 Lint；29 项后端契约测试，覆盖部分修改、空值、归档拒绝、读写/删除授权分离、管理员/创建者/其他成员/访客/失效成员规则、删除关联且保留工作项、重复删除返回 404。初次角色测试重复使用同名夹具导致 3 项失败，改为两条连接使用独立名称后通过，未修改业务规则。
- 实机验收通过：当前 PC 私网通过 MCP 创建临时模块、修改并读回、分配和取消关联，重新关联后删除模块，确认工作项仍存在；全部临时数据清理完成。工具列表为 28 项，原有 26 项 Schema 未变。首次采集发生在服务切换期而连接关闭，就绪后复验成功。
- 固定镜像标签 `module-edit-delete-9c26157d3f`，仅更新 API/Gateway；无迁移、网络或其他服务配置变更。备份 `D:/plane-ops/backups/20261118-084304-module-assignment`；构建记录 `D:/plane-ops/artifacts/module-edit-delete-9c26157d3f/build.json`。
- 实测证据：`D:/plane-ops/state/module-assignment/lifecycle-live-result.json`、`lifecycle-tool-contracts.json`、`deployment.json`。前一轮部署记录保留为 `create-deployment.json`。
- 复验脚本现在仅连接 Gateway，完整覆盖模块增改删及关联，不再依赖旧 Plane 入口清理模块。当前账号实机结果不替代全角色实机或用户最终业务签收；旧工具全面对等仍保持未验证。
