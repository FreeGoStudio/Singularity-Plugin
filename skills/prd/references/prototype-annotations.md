# 原型标注、文档模式与 AI 索引

需要原型界面说明或系统性阅读视图时使用。按 L1/L2/L3 实际需要生成材料，不要求无原型需求安装 Addon，不批量迁移历史项目。

## 数据来源

继续维护 `requirements/<需求>/{manifest,annotations,scenarios,walkthrough}.yaml`。业务规则留在固定 PRD；界面可表现的行为应实现，标注仅补充语义与规则引用。不要另建按端 JSON 编辑源或手工 Docs 业务正文。

现有 `scope_id`、Target/App、route、element_id 和 state 继续有效。可选扩展：

- `lifetime: requirement` 为默认，仅本需求评审使用；`persistent` 为当前版本持续有效的界面说明。
- `status: retired` 停止当前版本展示，旧 Git/固定包仍可重现；默认 active。
- `related_requirements` 将原有标注关联后续需求。保持原来源需求和 ID，在原记录修订，不复制同义内容。
- `rule_refs` 为来源需求的规则 ID 列表；当前解析器保留 PRD 定位与“未验证”，不据此宣称业务一致性已经检查。跨需求规则仍引用各自明确的需求材料，不挤入不支持的字段。

需求上下文只读取该需求来源或显式关联的标注；没有需求上下文只读取 persistent。当前版本不等于已发布基线；正式基线仍取平台选定的已批准包。

## 安装与接线

先核对项目现有实现、锁文件及协议。随插件提供的 `assets/prototype-annotations` 是原型工作台共享实现的固定分发副本，`source.json` 记录来源提交和摘要，不在插件副本手工维护另一套逻辑。

运行 `python <prd技能目录>/scripts/install_annotations.py <原型项目目录>` 安装缺少的运行模块。不同内容的已有文件会停止并要求先核对，不覆盖用户实现。安装只复制运行模块，不自动升级 Storybook 或重写配置。

已验证 HTML/Vite Storybook 10.6.7。沿用项目兼容的 Docs、React 与 Manager 依赖，其他 renderer 需验证适配。接线顺序：

1. 构建阶段调用 `loadDocumentation(root, {config,model,version})` 或 `exportDocumentation`，保存 `.manifests/prototype-documentation.json`。旧协议 config 为原 prototype.yaml；结构化项目使用当前模型及 Target/pages 映射。version 必须包含 projectId、sourceCommit；本地未提交内容标 dirty，正式证据取平台固定归档。
2. `.storybook/manager.js` 导入项目的 `packages/prototype-annotations/storybook-manager.mjs`。
3. preview 注册 `withAnnotations` decorator，启用 `autodocs` 并设置 `docs.page: PrototypeDocs`。两个导出分别来自 storybook-preview.mjs 与 storybook-docs.mjs；Docs 插件沿用项目已锁配置。
4. 页面 Story 的 `parameters.prototypeDocumentation` 提供 `{index, pageId, target, requirementId}`。所有值来自实际索引和需求；保持原 Story ID。展示状态复用已有 Story/场景，连续流程不拆散。设计参数仅显式 `argTypes.<字段>.designParameter: true` 的字段进入文档。
5. 独立入口复用 `mountReadingModes(root, documentation)`，页面/状态变化调用 update，销毁时 destroy。新版结构化模板已经接好；旧项目按已有运行时接线，不覆盖整套 SDK。

纯原型默认无标注。Canvas 内开关通过 channel，不重置业务状态；Docs 自动聚合源数据，Docs 中的 Story 不挂标注层。无可解析交互声明显示“未声明”，不从截图或文字猜测完整状态机。

## 读取、验证与交付

本地导出命令：`node packages/prototype-annotations/load.mjs <项目目录> <完整源码SHA> [需求ID]`。导出只是读取证据，不是审批。

固定包包含 `prototype-documentation.json`；新版平台只读接口为 `GET /api/builds/:buildId/documentation`，复用权限和归档核验。接口未部署或旧包没有索引时明确不可用，不读取最新源码填补历史证据。正式包沿用固定候选、人工确认、明确交付授权和同包发布，不因标注通过而自动批准。

可将已核实的索引显式登记到共享 MCP：先登记连接项目，再运行 `prototype_mcp.py register-documentation --project <项目键> --index <索引绝对路径>`。`prototype_documentation(project, source_commit, requirement_id?, page_id?)` 要求精确源码版本，检查文件摘要和身份；文件重建后必须明确登记新版本，不能默默跟随最新文件。无需浏览器，也不替代实时交互验证。

验证同一数据在标注、Docs、AI 中一致；切换不丢草稿或流程状态；页面和需求切换不残留；滚动/缩放后正确定位；重复、隐藏、未挂载与无法判断可区分；历史固定包不重建。结构校验与跨记录唯一性由解析器检查，浏览器负责真实定位与交互，业务一致性仍需确认。
