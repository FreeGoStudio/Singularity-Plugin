# Storybook 输出与项目契约

Storybook 页面／场景显示名使用中文业务名称，显式配置 `name` 或项目支持的 `storyName`，不让英文导出名成为侧栏名称。生成脚本及已有契约名称映射同步维护；保留 Story ID、导出名和旧引用，按 [生成与验证规则](storybook-workflow.md) 核对重新生成后的索引与实际显示。

先按 [需求分级与按需交付](requirement-levels.md) 确定产物。下述双仓库和需求包契约适用于实际需要的文档与原型，不要求 L1 创建文档或 L2 创建原型。L2 轻量说明复用既有 prd.md 路径；正式原型不因等级免除文档、固定 SHA 或需求包要求。

本地检出目录统一按 [项目绑定中的目录约定](project-binding.md#双仓库本地目录约定) 使用 `requirements/` 与 `prototype/`；下文文件路径均相对于各自仓库根目录。

平台项目采用双仓库：资料仓库中明确交付目录的 `prd.md` 保存当前业务正文及验收条件，普通需求使用 `requirements/<requirement_id>/prd.md`，入口、替换与 Git 历史规则见 [当前实施 PRD](current-prd.md)；原型仓库保存项目配置、锁文件、设计资源、业务页面、Storybook、协议/运行支持和需求包。复用已关联仓库；不要仅因调用技能就创建远程仓库。

- 当前新项目使用 `project.config.json`（协议 2.0），Target、Token、组件契约、页面状态/动作及 Storybook 配置以初始化器和项目内 Schema 为准。动态 Target 不硬编码为 web/kiosk。
- 已有 `prototype.yaml` 项目沿用其应用目录、SDK、播放器与 Stories。两种配置不混用；迁移需另有授权，不把新项目模板覆盖到旧项目。

新建 Storybook 采用[三套导航模板（模块级、产品级、独立组件库）](storybook-navigation-templates.md) 中与交付对象对应的目录，已有项目沿用实际分类。一个需求只对应一个原型分组，名称使用 `{需求ID} {整个需求的简述}`；创建或追加场景前按需求 ID 查找并复用已有分组，新界面先在 Pages（既有项目可称 Views）建立独立页面入口，流程再在 Flows 的需求分组中引用各页面，页面与流程均使用中文业务名称，同一模板的状态通过场景数据打开，不另建需求分组。需求编号用于分支、需求包和追溯，不新增顶层分组。展示标题调整须保留旧 Story ID，并同步 Story、生成脚本和组件契约中的标题或映射，具体规则与验证见 [项目维度分类与稳定引用](storybook-workflow.md#项目维度分类与稳定引用)。

需求包使用 `requirements/<requirement_id>/{manifest,annotations,scenarios,walkthrough}.yaml`，具体字段与 Target/App 映射读取目标平台的实际校验器。不按 App 拆需求目录，不复制 PRD 正文。manifest 引用资料仓库精确 SHA；技术离线样例可明确标记未绑定，但不能进入正式验收。

业务工作目录必须是对应项目的 Git 工作区/需求分支，不使用 outputs 副本。技能维护目录不是业务项目默认目录。技术验收样例仅在用户授权范围内使用 `examples/<name>/requirements`（资料）与 `examples/<name>/prototype`（源码），后续导入平台双仓库时保持身份与来源，不谎称本地样例已正式合并发布。

按需保存 Markdown 原始需求、业务模型、PRD、BDD（Gherkin 围栏）、流程（Mermaid 围栏）和验证记录；主文档遵循上述入口，其他材料沿已有命名，不强制编号或无内容的文档。正文不堆叠变更历史，额外文件不自动成为 WBS 输入。原型按目标协议组织业务页面、组件和 Stories。build 输出的 HTML/CSS/JS 属于完整静态产物，不能作为源码唯一来源。

当前 SDK、播放器、Schema 和项目模板优先从已提供的原型工程、分发资源或平台接口取得；仅在用户提供平台服务路径时按需读取相关协议资源，不将平台服务源码访问作为生成 PRD／原型的前置。不得复制整个平台到技能仓库。模板更新只影响新项目，历史产物不覆盖。密钥、缓存、node_modules、构建输出和浏览器证据按项目规则忽略，验收结论注明实际证据与提交。
