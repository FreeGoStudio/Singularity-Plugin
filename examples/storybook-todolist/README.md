# Storybook TodoList 技术验收样例

来源：Requirement-AI-Toolkit 的 prototype-design-deepening 工作目录，提交 `9fb8929b89eeae470793029c48dd9e2f1237d58b`。requirements 保存样例 Markdown PRD，prototype 保存应用、Stories 与包内运行代码；不是平台服务副本。后续平台构建、评审和发布从 AI 原生平台进入，按当前确认方案核对实际接入，不依赖旧独立服务。

本样例保留 `prototype.yaml` 协议，用于迁移后的兼容验证；不是新 `project.config.json` 工程的初始化模板。需求包的资料提交仍为 `UNBOUND_LOCAL_EXAMPLE`，不作为正式候选交付。

在 `prototype` 目录运行 `npm ci`、`npm run build`，构建两个 App 的 Storybook 和播放器静态资源。本地构建不自动生成平台固定包入口；跨 App 播放器、归档、评审和发布仍由平台完成。单 App 可通过回环 HTTP 静态服务打开 `apps/todo/storybook-static/index.html`。

构建后可运行 `node verify-smoke.mjs <已有 playwright/index.mjs 的路径> msedge`（从本样例目录运行）。它启动临时回环服务并自动关闭，验证真实画布、Manager、待办操作、状态与移动视口；证据写入根目录忽略的 `.local/storybook-smoke/`。它不安装浏览器，也不连接真实业务服务。

本地使用根 npm 锁文件和受控 Runner 构建。正式资料仓库、Plane 工作项与原型源码分支的精确关联以平台记录为准；此样例不是人工批准或生产交付证明。

## 2026-11-12 技术验证

以下为来源仓库历史记录，不是本次迁移重新执行的结果。本次验证见仓库 `docs/migration-completion.md`。

平台 `platform/scripts/verify-todolist.mjs <本目录/prototype>` 使用真实受控 Docker Storybook 构建及 Chrome。新增、完成、删除和筛选、空白输入、跨应用设置、跨 Story 重挂载、草稿、内外层刷新、标注与越界、新窗口、场景重置、Manager/直接画布及桌面/390px 检查通过。固定指针测试使用同源码的两个不同 build_id，不宣称模拟了不同业务版本。

本地证据在平台忽略目录 `platform/.local/todolist-validation/verification.json`，完整静态包在该目录 artifacts。样例 manifest 的 UNBOUND_LOCAL_EXAMPLE 明确表示本地样例不绑定正式验收；导入隔离 GitLab 项目时已替换为资料仓库的真实 PRD 提交。真实 Plane 人工评审与授权交付仍须本人完成。

## 原型标注验证补充（0.4.14）

`prototype` 中执行 `npm run build` 会先从插件固定分发包校验并安装共享标注模块，再生成需求索引和两个 Target 的 Storybook。复制的运行模块与 `.manifests` 均为忽略的生成内容，不手工维护。使用 `npm run storybook` 浏览待办端；设置端沿用自己的 `.storybook` 配置。

三种阅读模式由原型、工具栏标注和自动 Docs 提供。技术样例保留 `UNBOUND_LOCAL_EXAMPLE` 的 PRD 标识及 dirty 标记，不是正式业务交付。浏览器验证：`node verify-annotations.mjs <playwright/index.mjs绝对路径>`；既有交互继续使用 verify-smoke.mjs。
