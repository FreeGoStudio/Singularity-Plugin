# 工作项分类防遗漏：能力调查与首批范围

日期：2026-11-18（Asia/Shanghai）。本文件保留实施说明第 7 节第 1 步的调查结果，并按最新确认更新后续设计，不代表分类校验已经实现或生产规则已经启用。

## 需求来源与当前验收单元

- 用户原文：“按修改后的实施说明开始实施，先调查现有能力和缺口，明确首批项目及入口范围，再按验收单元推进。”
- 当前执行依据：[实施说明 1.2](implementation-spec.md)。1.1 原文保存在提交 `672b390`；1.2 按本聊天后续明确澄清修订，并同步下载目录中的实施说明。
- 前次确认：“无默认标签；创建时明确选标签或明确无标签（建议）”。其作用对象是首批安卓自助机项目，不推广到其他项目。
- 最新澄清：使用单一标签表达工作项业务类别；需求、任务、测试、设计操作按类别映射标签；紧急程度、模块、周期是独立字段。当前单元为据此调整设计和验收。未修改业务代码、部署或线上项目规则，未修复 KIOSK-3。

源码基线：插件 `f84ebdc57c5aa3f5670a0fe65940f16920316b22`，Plane `9c26157d3f`（preview）。插件进入时已有 `docs/mcp-unification/module-assignment.md`、`scripts/check-module-assignment.py` 未提交改动，本次不纳入；Plane 进入时工作区干净。

## 首批项目与实际配置

首批业务目标：工作空间 `jqb`，项目“安卓自助机”，标识 `KIOSK`，UUID `a40243ed-21a9-41ba-95f1-2301c1eeded1`。UUID 仅为本轮范围证据，不写死运行时代码。

本轮通过运行中的 `plane-app-api-1`，在 PostgreSQL `SET TRANSACTION READ ONLY` 事务内读取模型与配置：

| 项目事实 | 本轮读取结果 | 实施含义 |
|---|---|---|
| 原生类型开关 | `Project.is_issue_type_enabled=false` | 仅指原生类型不适用；业务类别通过标签表达，仍可创建需求 |
| 项目类型关联 | `ProjectIssueType` 0 条 | 不创建或发明类型，不把标签“需求”当成原生类型 |
| 项目标签 | 1 个，名称“需求” | 可作为显式选择项，不自动设为默认 |
| 讨论归档配置 | 当前项目 `SINGULARITY_PROJECT_CONFIG` 条目为空 | 初始状态缺配置不自动修复；旧 type_labels 评估复用，不能与新类别映射维护两份事实 |
| KIOSK-3 | `type_id=null`、标签集合为空 | 与案例一致；不能据此判定应该补成哪种业务分类，不修改历史项 |

首批目标策略（尚未写入）：业务类别到单个项目标签的显式映射，不配置默认类别。明确创建需求时由映射写入一个“需求”标签；通用单标签创建反向识别类别并走同一规则；无类别也无标签输入时拒绝。此前允许的显式无标签继续表示未分类。任务、测试、设计尚缺项目标签及映射，不自动新增或借用“需求”。原生 type_id 不用于表达本方案业务类别，既有参数兼容与业务标签治理分开。

一个已分类工作项恰好一个标签；多标签新建输入拒绝。历史多标签只报告无法唯一识别，不自动修复或阻止无关标题更新。

测试项目使用既有隔离 PostgreSQL 测试栈中的 fixture，避免在业务项目产生崩溃、并发或故意校验失败的测试残留。严格模式上线仅针对首批明确配置的项目；其他项目先保留现状并列为未启用，不以兼容模式冒充本项目完成。

MCP `list_accessible_projects` 本轮未在等待窗口内返回，已终止等待；上述数据库读取不等同于当前 MCP 主体的端到端权限验证。工具链实连仍列入后续验收，不据此改网络、换凭据或宣称 MCP 不可用。

## 已有能力与缺口

以下 Plane 路径均相对于实际源码仓库 `D:/plane-source`；该绝对路径只用于本机定位，不是插件运行依赖。

| 能力 | 实际位置与现有行为 | 原始验收缺口 / 处理 |
|---|---|---|
| 插件连接 | 插件 `scripts/plane_mcp.py` | 只转接现有 stdio / HTTP MCP，不在此建立策略数据库 |
| 创建工具 | `apps/mcp-gateway/src/core.ts` 的 `inputs.create_work_item`、创建分发分支；`src/main.ts` 工具描述 | fields 原样转发原生 API，已有可选幂等键；缺业务 category 输入、映射上下文、版本与分类结果说明；以 1.2 验收为准 |
| 原生创建 | `apps/api/plane/api/views/issue.py::IssueListCreateAPIEndpoint.post` | 复用 `plane.api.serializers.IssueSerializer`，返回顶层原生对象；须保留字段路径 |
| API 分类解析 | `apps/api/plane/api/serializers/issue.py::IssueSerializer` | labels 有项目归属校验，但缺类别映射和单标签限制。原生 type_id 的全局查询及 null 套默认是调查发现，1.2 不再将其列为本任务修复要求 |
| 默认类型 | 同上 create；`db/models/issue_type.py` | 已有两处默认标志，API 取 IssueType.is_default；这是独立原生类型模块，本版不调整默认来源或扩建其治理 |
| 标签写入 | 两套创建序列化器的 IssueLabel.bulk_create | 现有 IntegrityError 被吞掉，不能仅凭 serializer.save 返回判定分类成功；严格路径需事务内保证分类关联并核验，关联 A06、A13 |
| 项目设置 | `db/models/project.py` 原生类型开关；`singularity/api.py` 读取 settings.SINGULARITY_PROJECT_CONFIG | 原生没有本任务要求的单标签类别规则和 policy_version；归档已有 type_labels 必须评估复用/适配，不作为默认类别 |
| 原生幂等 | `singularity/mutations.py::idempotent_mutation`，`db/models/delegation.py::APIMutationReceipt` | 已有 credential+key 唯一约束、原请求摘要、事务与 select_for_update、成功响应持久化；直接复用，不重建 Gateway 幂等库。无键请求不具备相同重试保证 |
| 更新 | `IssueDetailAPIEndpoint.patch`、两套 serializer.update | 省略标签不修改；创建策略必须只作用于新建，A14 保留现有语义 |
| 分类元数据 | `core.ts::get_project_metadata` 仅 states/labels/members；`db/models/issue_type.py` 有类型与项目关联 | 类型模型存在不等于管理 API 可用；本轮源码路由中未找到类型管理入口。增加受现有权限约束的业务类别与标签映射上下文，不建设原生类型管理模块 |
| 页面创建 | `app/views/issue/base.py::IssueViewSet.create` → `app/serializers/issue.py::IssueCreateSerializer` | 与 API 是两套序列化器；页面标签使用 label_ids，外项目标签当前会被过滤。必须接入同一策略校验，避免 API 修好而页面仍遗漏 |
| 讨论归档 | `singularity/api.py::Items.post`、`prepare_archive`、DiscussionReceipt | 已有事务与固定决定回执；work_item_type 实际映射标签，不是原生 type_id。缺通用业务类别输入、一致映射及规则版本，须纳入原决定摘要；当前 KIOSK 初始状态缺配置是既有启用条件，不自动修复 |
| WBS | `singularity/wbs.py::start_run/review_run`、`wbs_generation.py::Task/validate_draft` | 已有草稿摘要、版本核对、事务批量创建及重复批准保护；任务契约没有分类输入或规则快照。需补充分类元数据/输入与版本，实际创建前重验，保留原批准链 |
| 核验 | API serializer.to_representation 从关联读取 labels；页面 create 再查聚合结果 | 尚无可追踪预期分类、来源、核验时点、pending/mismatch 恢复记录；A12、A13、A25 未满足 |

## 首批入口覆盖与字段映射

“首批范围内”表示必须完成接入和验证，不表示当前已覆盖。

| 入口 | 输入映射 / 现有回执 | 本轮范围结论 |
|---|---|---|
| Gateway create_work_item | category→fields.labels；原生 Idempotency-Key；不拿 type_id 表达业务类别 | 首批范围内，主要回归入口 |
| 原 Plane MCP 创建 / 原生 POST work-items | 同一原生 API；原工具幂等能力不自动视作等价 | 首批范围内，验证不能绕过共享规则 |
| 页面普通新建 / 子工作项新建 | IssueCreateSerializer 的 label_ids 归一化为单标签/业务类别；type 保留原生语义 | 首批范围内；保留页面原字段及已有返回结构，不能要求用户手工调用 MCP 才能创建 |
| 讨论归档新建 | 旧 work_item_type→项目标签映射；评估适配为同一类别映射，保留旧参数兼容 | 首批代码范围内，在隔离项目配置既有初始状态后验证；KIOSK 当前归档缺初始状态为外部启用条件 |
| WBS 页面/MCP 批准创建 | tasks 当前只有范围、产出、验收、依赖等；WbsRun.result/children 已持久化 | 首批范围内，批量前验证全部子项，保持同包候选批准与原子性 |
| 更新标题等部分更新 | API labels / 页面 label_ids 未传均不修改 | 回归范围，不加入创建默认 |
| 页面 intake、草稿转正式 | intake/base.py、workspace/draft.py 也调用 IssueCreateSerializer | 同序列化器受影响入口：接入时必须核对并回归，不得默默改变既有草稿语义；暂不计为已验收 |
| 原生 intake、导入及种子数据 | api/views/intake.py 直接 Issue.objects.create；bgtasks/dummy_data_task.py bulk_create；其他导入路径需独立调查 | 本批不承诺覆盖，不改写这些流程或扩大任务；全平台防遗漏尚不能宣称完成 |

公共 ORM 的所有 create/bulk_create 不在本轮改成通用拦截器；这样会影响导入、草稿和内部系统记录，不是本次必要修改。共享校验应由明确列入范围的创建服务调用。

## 后续实施落点与契约

1. 在 Plane `singularity` 业务层提供“类别解析/规则分派 → 共享创建”的能力；需求、任务、测试、设计第一版只设置单一标签，不复制四套 CRUD，也不建设通用规则引擎。
2. 类别是操作参数和标签的派生解释，不新增每工作项类别字段。项目映射是规则配置，原生标签关联是当前工作项类别的权威表达；创建回执仅保存历史意图与版本证据。
3. 优先核对既有归档 type_labels 的配置管理与值域，复用或显式迁移到权威项目配置；管理员维护类别→标签映射及未分类策略。配置变化和创建使用一致事务/版本机制，不在插件另建策略库。
4. get_work_item_creation_context 返回业务类别、映射标签、可创建状态及缺失原因、未分类策略、版本和分页；权限沿用项目成员及 workitems:read。原生类型关闭不能阻止通过标签创建需求。
5. create_work_item 增量接收 category，沿用 fields 和幂等键。旧单标签入口反向映射同一类别规则；多标签、冲突及无映射标签不能绕过。响应保留原字段路径，附派生类别及实际标签核验。
6. 复用 APIMutationReceipt 同事务回执，持久化原类别意图、映射版本和预期单标签；get_work_item/原生详情提供实际标签和可恢复的核验状态，原键重放不重复创建。
7. WBS 和讨论候选携带业务类别及映射版本，绑定既有摘要与批准；实际创建前重验。类别规则不能暗中触发生成 WBS、执行测试或生成设计。
8. 紧急程度、模块、周期等既有字段保持独立。历史多标签/无映射项仅报告识别状态，本版不新增类别变更流程或历史清洗。

以上是实现说明范围内的技术落点，尚未编码或验证。若接入实证要求新增公共架构或其他业务规则，先说明依赖和范围，不按此记录擅自扩大。

## 验证与后续验收单元

本轮已完成源码核对和只读项目配置核对。隔离测试基线：在 Plane 仓库运行 `docker compose -f docker-compose-test.yml run --rm --no-deps api-tests pytest plane/tests/contract/api/test_mcp_native_parity.py plane/tests/contract/api/test_wbs.py -q`，40 项通过（38.81 秒）。测试使用 test-db/test-redis/test-mq/test-minio，不在业务数据库运行测试；未删除或重建已有依赖容器。不把现有回归测试通过作为新分类契约通过。

前次调查时下载的 1.1 原文文件 SHA-256 为 `80e5b2cbef06c30b7e4e7e5269f497aadeebddd084c228f2952edc6644fcaea7`。当时固定副本仅规范空白，正文未改。该结论及 40 项测试仅适用于前次基线；本轮 1.2 是明确的需求修订，不能沿用旧测试编号结论作为新功能通过。调查期间初始两处插件改动由其他工作提交消失，未对其进行暂存、回退或修改；本次仅提交本目录两份调查/需求文档。

按 1.2 实施顺序继续（以下编号使用 1.2 语义）：

| 验收单元 | 原文对应 | 交付边界 |
|---|---|---|
| 调查与首批范围（本轮） | 第 2 节、第 7 节步骤 1 | 本文及固定需求原文；项目身份、实际能力、入口清单与字段映射 |
| 分类上下文与策略 | 第 7 节步骤 2，A01–A09、A16、A18、A19 | 业务类别到单标签映射、权限、未分类语义与可分页上下文；不宣称创建已防遗漏 |
| 原生创建与核验 | 第 7 节步骤 3，A01–A14、A17、A20–A22、A24–A25 | 写前校验、同事务幂等、兼容响应与核验恢复 |
| 页面、讨论与 WBS 接入 | 第 7 节步骤 4，A15、A23、A26–A31 | 全部范围内入口与受影响共享调用方回归；固定版本批准保留 |
| 插件契约、兼容迁移及实机验收 | 第 7 节步骤 5–6、第 9 节 | 同步 schema/说明；严格模式验证 A17 和正常创建；只对有证据的入口记完成 |

实现完成、自动验证通过、最终验收完成分别记录。当前只完成调查单元，后续新能力及最终业务验收均未完成。

本轮文档修订验收：业务类别以一个标签持久化；四类操作只映射标签；其他字段独立；通用明确未分类保留；原生类型治理移出；映射缺失不伪造；历史数据不清洗。新增 A28–A31 并重写受影响旧场景，未运行业务代码测试或宣称新能力已实现。
