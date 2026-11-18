# 工作项分类防遗漏：能力调查与首批范围

日期：2026-11-18（Asia/Shanghai）。本文件交付实施说明第 7 节第 1 步的调查结果，不代表分类校验已经实现或生产规则已经启用。

## 需求来源与当前验收单元

- 用户原文：“按修改后的实施说明开始实施，先调查现有能力和缺口，明确首批项目及入口范围，再按验收单元推进。”
- 需求原文固定副本：[实施说明 1.1](implementation-spec.md)。原文件来自用户 Downloads/Singularity-implementation，副本用于仓库内追溯；后续变更仍以用户明确确认为准。
- 本轮最新确认：“无默认标签；创建时明确选标签或明确无标签（建议）”。其作用对象是首批安卓自助机项目，不推广到其他项目。
- 当前单元：定位既有能力和差距，确定项目、入口、字段映射、共享校验落点、返回兼容和核验查询方案。未修改业务代码、部署或线上项目规则，未修复 KIOSK-3。

源码基线：插件 `f84ebdc57c5aa3f5670a0fe65940f16920316b22`，Plane `9c26157d3f`（preview）。插件进入时已有 `docs/mcp-unification/module-assignment.md`、`scripts/check-module-assignment.py` 未提交改动，本次不纳入；Plane 进入时工作区干净。

## 首批项目与实际配置

首批业务目标：工作空间 `jqb`，项目“安卓自助机”，标识 `KIOSK`，UUID `a40243ed-21a9-41ba-95f1-2301c1eeded1`。UUID 仅为本轮范围证据，不写死运行时代码。

本轮通过运行中的 `plane-app-api-1`，在 PostgreSQL `SET TRANSACTION READ ONLY` 事务内读取模型与配置：

| 项目事实 | 本轮读取结果 | 实施含义 |
|---|---|---|
| 原生类型开关 | `Project.is_issue_type_enabled=false` | 首批类型为 not_applicable；依据原生开关，不是凭空类型列表推断不支持 |
| 项目类型关联 | `ProjectIssueType` 0 条 | 不创建或发明类型，不把标签“需求”当成原生类型 |
| 项目标签 | 1 个，名称“需求” | 可作为显式选择项，不自动设为默认 |
| 讨论归档配置 | 当前项目 `SINGULARITY_PROJECT_CONFIG` 条目为空 | 不为此次任务新增初始状态或 type_labels 业务映射 |
| KIOSK-3 | `type_id=null`、标签集合为空 | 与案例一致；不能据此判定应该补成哪种业务分类，不修改历史项 |

首批目标策略（尚未写入）：按原生开关返回类型不适用；类型省略或 null 可接受，非空类型 ID 拒绝；标签无默认规则、允许显式 []，但省略标签在严格模式下拒绝。用户已确认标签规则，不再需要重复索取该决定。

测试项目使用既有隔离 PostgreSQL 测试栈中的 fixture，避免在业务项目产生崩溃、并发或故意校验失败的测试残留。严格模式上线仅针对首批明确配置的项目；其他项目先保留现状并列为未启用，不以兼容模式冒充本项目完成。

MCP `list_accessible_projects` 本轮未在等待窗口内返回，已终止等待；上述数据库读取不等同于当前 MCP 主体的端到端权限验证。工具链实连仍列入后续验收，不据此改网络、换凭据或宣称 MCP 不可用。

## 已有能力与缺口

以下 Plane 路径均相对于实际源码仓库 `D:/plane-source`；该绝对路径只用于本机定位，不是插件运行依赖。

| 能力 | 实际位置与现有行为 | 原始验收缺口 / 处理 |
|---|---|---|
| 插件连接 | 插件 `scripts/plane_mcp.py` | 只转接现有 stdio / HTTP MCP，不在此建立策略数据库 |
| 创建工具 | `apps/mcp-gateway/src/core.ts` 的 `inputs.create_work_item`、创建分发分支；`src/main.ts` 工具描述 | fields 原样转发原生 API，已有可选幂等键；缺上下文、规则版本与分类结果说明，关联 A01–A09、A17、A24 |
| 原生创建 | `apps/api/plane/api/views/issue.py::IssueListCreateAPIEndpoint.post` | 复用 `plane.api.serializers.IssueSerializer`，返回顶层原生对象；须保留字段路径 |
| API 分类解析 | `apps/api/plane/api/serializers/issue.py::IssueSerializer` | labels 有项目归属校验；type_id 只查询全局 IssueType，未校验项目关联；create 使用 `if not issue_type`，把显式 null 与缺省同样套默认，违反 A03、A06、A18 |
| 默认类型 | 同上 create；`db/models/issue_type.py` | 已有 IssueType.is_default 与 ProjectIssueType.is_default 两处标志，现有 API 取前者；必须核对并显式映射，不能悄悄切换默认来源。首批无类型关联，不受歧义影响 |
| 标签写入 | 两套创建序列化器的 IssueLabel.bulk_create | 现有 IntegrityError 被吞掉，不能仅凭 serializer.save 返回判定分类成功；严格路径需事务内保证分类关联并核验，关联 A06、A13 |
| 项目设置 | `db/models/project.py` 原生类型开关；`singularity/api.py` 读取 settings.SINGULARITY_PROJECT_CONFIG | 原生没有本任务要求的严格标签规则、显式空类型默认和 policy_version；环境配置只用于讨论归档状态/标签映射，不是通用分类策略 |
| 原生幂等 | `singularity/mutations.py::idempotent_mutation`，`db/models/delegation.py::APIMutationReceipt` | 已有 credential+key 唯一约束、原请求摘要、事务与 select_for_update、成功响应持久化；直接复用，不重建 Gateway 幂等库。无键请求不具备相同重试保证 |
| 更新 | `IssueDetailAPIEndpoint.patch`、两套 serializer.update | 省略标签不修改；创建策略必须只作用于新建，A14 保留现有语义 |
| 分类元数据 | `core.ts::get_project_metadata` 仅 states/labels/members；`db/models/issue_type.py` 有类型与项目关联 | 类型模型存在不等于管理 API 可用；本轮源码路由中未找到类型管理入口。增加受现有权限约束的创建上下文读取，不建设类型管理模块 |
| 页面创建 | `app/views/issue/base.py::IssueViewSet.create` → `app/serializers/issue.py::IssueCreateSerializer` | 与 API 是两套序列化器；页面标签使用 label_ids，外项目标签当前会被过滤。必须接入同一策略校验，避免 API 修好而页面仍遗漏 |
| 讨论归档 | `singularity/api.py::Items.post`、`prepare_archive`、DiscussionReceipt | 已有事务与固定决定回执；work_item_type 实际映射标签，不是原生 type_id。缺原生分类输入与规则版本，须纳入原决定摘要；当前 KIOSK 初始状态缺配置是既有启用条件，不自动修复 |
| WBS | `singularity/wbs.py::start_run/review_run`、`wbs_generation.py::Task/validate_draft` | 已有草稿摘要、版本核对、事务批量创建及重复批准保护；任务契约没有分类输入或规则快照。需补充分类元数据/输入与版本，实际创建前重验，保留原批准链 |
| 核验 | API serializer.to_representation 从关联读取 labels；页面 create 再查聚合结果 | 尚无可追踪预期分类、来源、核验时点、pending/mismatch 恢复记录；A12、A13、A25 未满足 |

## 首批入口覆盖与字段映射

“首批范围内”表示必须完成接入和验证，不表示当前已覆盖。

| 入口 | 输入映射 / 现有回执 | 本轮范围结论 |
|---|---|---|
| Gateway create_work_item | fields.type_id、fields.labels；原生 Idempotency-Key | 首批范围内，主要回归入口 |
| 原 Plane MCP 创建 / 原生 POST work-items | 同一原生 API；原工具幂等能力不自动视作等价 | 首批范围内，验证不能绕过共享规则 |
| 页面普通新建 / 子工作项新建 | IssueCreateSerializer 的 type（模型关系）及 label_ids，归一化为 type_id/labels | 首批范围内；保留页面原字段及已有返回结构，不能要求用户手工调用 MCP 才能创建 |
| 讨论归档新建 | 旧 work_item_type→项目标签映射；需兼容新增显式分类输入 | 首批代码范围内，在隔离项目配置既有初始状态后验证；KIOSK 当前归档缺初始状态为外部启用条件 |
| WBS 页面/MCP 批准创建 | tasks 当前只有范围、产出、验收、依赖等；WbsRun.result/children 已持久化 | 首批范围内，批量前验证全部子项，保持同包候选批准与原子性 |
| 更新标题等部分更新 | API labels / 页面 label_ids 未传均不修改 | 回归范围，不加入创建默认 |
| 页面 intake、草稿转正式 | intake/base.py、workspace/draft.py 也调用 IssueCreateSerializer | 同序列化器受影响入口：接入时必须核对并回归，不得默默改变既有草稿语义；暂不计为已验收 |
| 原生 intake、导入及种子数据 | api/views/intake.py 直接 Issue.objects.create；bgtasks/dummy_data_task.py bulk_create；其他导入路径需独立调查 | 本批不承诺覆盖，不改写这些流程或扩大任务；全平台防遗漏尚不能宣称完成 |

公共 ORM 的所有 create/bulk_create 不在本轮改成通用拦截器；这样会影响导入、草稿和内部系统记录，不是本次必要修改。共享校验应由明确列入范围的创建服务调用。

## 后续实施落点与契约

1. 在 Plane 的 `singularity` 业务层提供共享分类解析/校验能力，两套序列化器及 WBS/讨论入口调用；Gateway 保持转接，不新增微服务。
2. 类型能力复用原生 `Project.is_issue_type_enabled`，可选类型通过当前项目有效关联及 IssueType.is_active 读取，不能将查询失败伪装为 disabled。规则需显式持久化在 Plane，支持按项目启用；原生模型尚无对应策略字段，拟采用项目一对一策略记录，避免把用户显示偏好或归档 type_labels 当成新事实源。
3. 规则维护沿用项目管理员角色，创建工具不提供修改规则的快捷路径。修改与创建使用同一项目锁/事务顺序；版本包含规则和影响分类的原生配置，创建时锁定并重验。分类实体有效性也在落库事务内核对。
4. 分类上下文采用专用读取入口，返回项目、原生类型开关、项目策略、版本、可选项与分页。Gateway 新增 get_work_item_creation_context；保留 get_project_metadata 既有枚举，避免改旧工具语义。读权限沿用项目成员及 workitems:read，不能用管理员数据库读取替代权限测试。
5. API 创建继续返回原生顶层对象，以无冲突 classification 附加字段提供结果；页面/讨论/WBS 保留各自外层契约。若发现真实字段冲突，再采用明确版本化，不能直接改成示例 work_item 包装。
6. 复用原生 APIMutationReceipt 的事务内提交，分类预期、来源与版本随创建事实持久化。按工作项 ID 复用 get_work_item/原生详情提供核验查询，读取后更新 pending 状态；重放仍指向原工作项，可附最新核验信息。详情未提供分类字段时显式请求完整分类投影，不能把字段投影造成的省略当作保存失败。
7. WBS 分类快照与结果摘要一起绑定原候选；首次生成时提供真实选项与规则，未知选择必须反馈，不能伪造“无标签”的业务判断。旧草稿缺分类决定/规则版本时不自动补成已批准；用户重新生成/审阅沿用既有机制，不增加第二套审批。

以上是实现说明范围内的技术落点，尚未编码或验证。若接入实证要求新增公共架构或其他业务规则，先说明依赖和范围，不按此记录擅自扩大。

## 验证与后续验收单元

本轮已完成源码核对和只读项目配置核对。隔离测试基线：在 Plane 仓库运行 `docker compose -f docker-compose-test.yml run --rm --no-deps api-tests pytest plane/tests/contract/api/test_mcp_native_parity.py plane/tests/contract/api/test_wbs.py -q`，40 项通过（38.81 秒）。测试使用 test-db/test-redis/test-mq/test-minio，不在业务数据库运行测试；未删除或重建已有依赖容器。不把现有回归测试通过作为新分类契约通过。

下载原文的文件 SHA-256 为 `80e5b2cbef06c30b7e4e7e5269f497aadeebddd084c228f2952edc6644fcaea7`。仓库固定副本仅规范行尾和行末空白以通过格式检查，逐行去除行末空白后与原文一致，未改变需求正文；下载原文件未改动。调查期间初始两处插件改动由其他工作提交消失，未对其进行暂存、回退或修改；本次仅提交本目录两份调查/需求文档。

按原实施顺序继续：

| 验收单元 | 原文对应 | 交付边界 |
|---|---|---|
| 调查与首批范围（本轮） | 第 2 节、第 7 节步骤 1 | 本文及固定需求原文；项目身份、实际能力、入口清单与字段映射 |
| 分类上下文与策略 | 第 7 节步骤 2，A01–A09、A16、A18、A19 | 权威策略、权限、原生开关、空值语义与可分页上下文；不宣称创建已防遗漏 |
| 原生创建与核验 | 第 7 节步骤 3，A01–A14、A17、A20–A22、A24–A25 | 写前校验、同事务幂等、兼容响应与核验恢复 |
| 页面、讨论与 WBS 接入 | 第 7 节步骤 4，A15、A23、A26–A27 | 全部范围内入口与受影响共享调用方回归；固定版本批准保留 |
| 插件契约、兼容迁移及实机验收 | 第 7 节步骤 5–6、第 9 节 | 同步 schema/说明；严格模式验证 A17 和正常创建；只对有证据的入口记完成 |

实现完成、自动验证通过、最终验收完成分别记录。当前只完成调查单元，后续新能力及最终业务验收均未完成。
