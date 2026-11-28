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
5. 独立入口复用 `mountReadingModes(root, documentation, { onOpenScene })`。回调接收 `(scene, doc)`，使用已有运行时加载 `doc.id` 页面及 `scene.id` 场景；成功后自动返回纯原型。页面/状态变化调用 update，销毁时 destroy。新版结构化模板已经接好；旧项目按已有运行时接线，不覆盖整套 SDK。

### 原型场景入口

同一模板的场景共用一个无自动播放的原型 Story。制作或生成文档索引时，每个场景条目填写共用入口的真实 `storyId` 与 `storyArgs: {scenario: 场景ID}`。模板读取 `args.scenario`，使用项目已有场景数据初始化完整交互会话。新增同模板状态只追加数据和文档条目，不逐项导出“场景：XXX”。独立页面与实际不同的业务流程可保留各自的展示 Story。测试专用 Story 的可见性、默认评审入口以及构建后的反向核验遵循[业务导航与测试入口](storybook-workflow.md#业务导航与测试入口)。

Docs 和侧边文档面板均通过带场景参数的链接进入原型。入口 ID 从当前 Target 的实际 Storybook 索引核对；场景参数使用稳定的 Storybook URL args 兼容标识，中文业务名称用于展示。验收时核对同一模板在侧栏只有一个场景预览入口，从两个文档入口点击不同场景并检查初始业务状态、可继续操作、刷新及分享链接。迁移已有原型时为旧的独立场景链接保留到相应参数入口的映射。旧项目原有 `scenarioStories` 和 `scenarioId` 单 Story 映射仍支持。

独立入口必须接入上面的 `onOpenScene`，点击加载完整场景而非只改状态字段；连续流程使用已有可复现场景或流程入口，不为目录拆散流程。生成交付前逐项点击核验页面与状态；缺少入口时显示“尚未配置场景入口”，不得用默认页充当成功跳转。插件重装不自动改写历史项目或已发布固定包，既有原型需核对后更新模块与接线并重新构建。

纯原型默认无标注。Storybook 和独立预览的界面标注列表只显示编号、标题与说明正文。定位状态仅供诊断。Canvas 内开关通过 channel，不重置业务状态；Docs 自动聚合源数据，Docs 中的 Story 不挂标注层。无可解析交互声明显示“未声明”，不从截图或文字猜测完整状态机。

## 读取、验证与交付

本地导出命令：`node packages/prototype-annotations/load.mjs <项目目录> <完整源码SHA> [需求ID]`。导出只是读取证据，不是审批。

固定包包含 `prototype-documentation.json`；新版平台只读接口为 `GET /api/builds/:buildId/documentation`，复用权限和归档核验。接口未部署或旧包没有索引时明确不可用，不读取最新源码填补历史证据。正式包沿用固定候选、人工确认、明确交付授权和同包发布，不因标注通过而自动批准。

可将已核实的索引显式登记到共享 MCP：先登记连接项目，再运行 `prototype_mcp.py register-documentation --project <项目键> --index <索引绝对路径>`。`prototype_documentation(project, source_commit, requirement_id?, page_id?)` 要求精确源码版本，检查文件摘要和身份；文件重建后必须明确登记新版本，不能默默跟随最新文件。无需浏览器，也不替代实时交互验证。

验证同一数据在标注、Docs、AI 中一致；切换不丢草稿或流程状态；页面和需求切换不残留；滚动/缩放后正确定位；重复、隐藏、未挂载与无法判断可区分；历史固定包不重建。结构校验与跨记录唯一性由解析器检查，浏览器负责真实定位与交互，业务一致性仍需确认。

为序号标注填写 description，点击序号即在原型内显示标题和正文。有关联需求的已核实 Plane 地址时，可在标注的 plane_url 字段提供完整链接。

### 既有业务原型更新与逐场景核验

先核对业务工作区、Storybook 入口和未提交改动。在安装命令后追加 `--upgrade`，允许更新与项目原安装回执摘要一致的旧模块。遇到项目定制或换行差异时先比较源码，保留项目接线，只合入已核实的相关变更。使用项目自己的构建命令重新生成文档索引和静态 Storybook。

在原型项目根目录使用项目已安装的 Playwright，对同一需求、Target、页面的 Story 分组运行：

```text
node <prd技能目录>/scripts/verify_annotation_scenes.mjs <静态Storybook根URL> <Story分组ID> <本次构建的文档索引路径> <需求ID> <Target> <页面ID> <输出JSON路径>
```

从实际 index.json 核实分组和 Story，跨页面或多 Target 分别按各自映射核验。输出目录须已存在。默认使用 Playwright Chromium；使用本机 Edge 时将 BROWSER_CHANNEL 设为 msedge。脚本针对已接线的 Storybook 10.6，在每个 Story 的 play 完成后开启标注，以真实点击比对当前页面索引中同序号的标题和完整正文，并验证 Esc 关闭。报告保留逐场景通过项、失败原因和无可见序号的场景。只将实际点击通过的序号计入结果，打开后才出现的其他业务状态按需求另行操作核验。
