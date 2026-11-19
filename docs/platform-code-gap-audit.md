# 平台 AI 代码差距核验能力核对

日期：2026-11-19。范围：核对现有 Plane/Hatchet WBS 链路是否会读取业务代码并对照需求；不开发平台功能，不发起新 WBS 或人工批准。

## 结论

现有实现具备基于需求文本生成 WBS 草稿、覆盖验收项、记录 existing/gap/unknown、人工评审和创建子任务的能力，但没有接入业务仓库源码读取、固定代码提交或逐验收项代码证据采集。因此不能把它当作已经具备全面代码差距核验能力。

分工仍按用户确认执行：全面代码核验与 WBS 归平台 AI；Singularity开发仅执行已确认任务并做局部实现检查。平台缺口不能转化为客户端自动全面扫描或重建 WBS。本轮只记录缺口，不新增平台开发任务。

## 已读取的原始证据

以下为本机证据定位，非插件运行依赖；其他环境按相同仓库相对路径核对。

| 证据 | 发现 |
|---|---|
| `D:/plane-source/apps/api/plane/singularity/wbs.py`，`source_snapshot`（57 行起）及 `start` 中技能文件注入（114 行起） | 模型输入冻结的是需求名称/正文/更新时间、验收编号、已有子任务和技能 Markdown；没有代码仓库、分支、提交或源码内容 |
| `D:/plane-source/apps/api/plane/singularity/wbs_generation.py`，`generate`（91 行起） | 直接把快照作为模型输入；提示词明确“未提供源码，不得宣称已检查源码或编造实现路径”；没有工具调用循环或仓库读取步骤 |
| 同文件 `Coverage`、`Task`、`validate_draft` | existing/gap/unknown 和 basis 是生成结果字段；校验覆盖、引用、重复与依赖环，不证明模型核验过代码 |
| `D:/plane-source/apps/api/plane/db/management/commands/wbs_worker.py` | Hatchet 接收 run_id，执行上述 generate 链路；没有增加源码获取流程 |
| `D:/plane-source/apps/mcp-gateway/docs/wbs.md`，Current scope | 明确第一版不自动读取项目仓库，不声称源码检查；模型没有工具或 shell 能力 |
| `D:/plane-ops/scripts/wbs-README.md`，Boundaries and recovery | 部署记录同样明确源码获取不在当前生成范围内 |

WBS 生成文件最后一次 Git 变更：`d0f732d319e55fe9a19bc128917e2cd894b5fd26`（2026-11-17）。核查时 `wbs.py` 与 `wbs_generation.py` 无未提交修改。

## 在线证据边界

共享 Gateway 近期实连可发现 `start_wbs`、`get_wbs`、`review_wbs` 及独立的仓库读取接口。但“仓库接口存在”不等于 WBS worker 使用了该接口。

本轮只读查询部署记录中的历史 WBS run，接口返回 404。该历史记录在当前连接下不可读，不能借此重新确认历史运行，也不能据此断言 WBS 服务不可用。本轮没有发起新模型执行、部署检查或运行镜像校验；关于未接入代码核验的结论来自上列当前可读源码与部署文档，不冒充对最新部署镜像的运行验证。

## 平台待补能力（缺口说明，非已授权实施）

需要按项目权限取得相关代码仓库并固定分支/提交；围绕验收项检索实现和测试，输出可追溯的文件/符号与版本证据；区分已满足、待实现、待核实和需求冲突，再据此生成任务。任务交接应包含需求版本、代码版本、缺口证据、范围、依赖与验证要求。外部代码不可读时标为待核验，不能输出伪造的“已完成代码核验”。
