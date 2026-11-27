# 原型 MCP 接入与读取

两个插件的安装器共用宿主级 `singularity_prototype` 注册，使用本机注册的项目连接访问官方 Storybook MCP 和独立预览检查 MCP。它不替代 Plane，不托管业务服务，不自动启动项目，也不把本机实时快照作为固定候选证据。

## 接入项目

先按项目绑定与独立需求工作目录确认目标，然后检查原型已有服务与依赖；不要根据当前端口猜测项目身份。

1. Storybook 需要运行带官方 `@storybook/addon-mcp` 的开发服务，地址通常为 `/mcp`。静态 `storybook-static` 没有这个服务。使用项目兼容版本和锁文件，不强制 React。启动命令复用项目 scripts，后台启动在 Windows 使用隐藏窗口，并记录实际工作目录、端口和日志；端口被占用不终止未知进程、不静默换端口。
2. 独立预览服务提供 `prototype-list-pages`、`prototype-list-sessions`、`prototype-inspect`。有此能力直接复用。没有时按下方模板接入；工具代理本身不会让任意网页自动产生结构化状态。
3. 用插件脚本登记两个实际 MCP 地址（不要把示例端口原样套给其他项目）：

   ```text
   uv run --script <插件目录>/scripts/prototype_mcp.py register --project <稳定项目键> --storybook-url <Storybook MCP URL> --inspection-url <预览检查 MCP URL>
   ```

注册只更新该项目，保留其他项目。默认保存到 `CODEX_HOME/singularity-prototypes.json`（未设置 CODEX_HOME 时使用 `~/.codex`）；可通过 `SINGULARITY_PROTOTYPE_CONFIG` 指定文件。项目键用于连接路由，不代替 Plane 项目 UUID 绑定。地址不写入插件包，不接受 URL 内凭据。本版本面向无需鉴权的本地预览；远程受保护服务需另行提供合适的鉴权接入，不能降低 TLS 或平台权限。

注册修改每次调用重新读取，无需重启 MCP。首次安装新插件版本则需刷新宿主 MCP 或重启应用；配置存在不等于当前对话已加载工具。注册不自动安装第三方 Storybook Codex 插件，官方 addon 即可提供上游服务。

## AI 使用顺序

固定版本标注与文档索引可通过 `prototype_documentation` 离线读取，需先显式登记索引并传入精确 source_commit；文件摘要变化会拒绝读取，不自动跟随最新版本。操作与三种模式接线见 [原型标注](prototype-annotations.md)。实时会话检查仍按下列顺序。

- `prototype_list_projects`：确认本轮项目键；不要跨项目自动选择。
- `storybook_list_tools(project)`：获取真实可调用工具的参数 Schema。再用 `storybook_call(project, tool, arguments)` 调用 `get-storybook-story-instructions`，查询已知组件文件关联的 Story，并获得预览链接。组件路径和 Story ID 取实际项目证据。
- `prototype_list_pages(project)`：发现页面 ID。`prototype_inspect(project, page_id)` 返回结构、组件契约、场景/交互声明及初始状态。
- 要读用户当前画面，先 `prototype_list_sessions(project, page_id)`，根据用户提供的会话链接或已知目标窗口选择 `session_id`，再调用 `prototype_inspect`。多窗口不自动选最新一个。不存在或过期会话应报错，不能回退到初始状态。
- 保留上游 `isError` 和结构化结果；检查 `current.source`、`capturedAt`、`ageMs`、`revision`、`buildMatchesSource`。快照不是持续连接，关闭窗口后可能暂存，浏览器未同步的修改无法读取。

官方 docs 工具与框架有关；HTML 项目可能没有组件 manifest，不能宣称 `docs-show` 可用。插件只转发已列出的查询、预览与文档工具，不转发测试执行或变更工具；`otherTools` 仅列出未转发名称。官方 MCP 的资源型交互面板未通过本入口代理，返回预览链接可在浏览器打开。实际交互验证仍使用浏览器，不用结构快照代替 UI 操作或人工验收。

## 评审面板与业务画面

模拟时间、网络、设备选择、场景切换和调试日志放入 Storybook Manager 的独立评审面板。面板通过当前 Story 的消息通道驱动原有模拟行为，切换 Story 或窗口时绑定正确实例。Canvas iframe 与独立业务预览直接渲染业务页面，禁止在它们的 DOM 中挂载评审控件，即使默认折叠或 CSS 隐藏。产品自身的提示、弹窗及正常操作仍随状态变化显示。

默认 AI 读取入口指向业务预览。插件的 stories-preview 默认返回业务 iframe；显式查看评审面板时为 storybook_call 传 review_panel=true。给采集器传入业务根节点；对初始结构、当前会话 snapshot、组件、动作、状态和文档索引按业务契约选取字段，避免序列化整个模拟器状态。DOM 读取及截图定位业务根节点或纯业务 iframe，排除 Manager、评审面板及标注工具。评审操作只有明确要求时才通过单独入口访问。

验收时在面板执行一个可观察的模拟操作（如断网），核对当前业务画面出现预期反馈。在面板打开时分别检查初始与当前会话 MCP、直接读取的 DOM 及实际截图，确认其中只呈现业务内容。再单独打开业务预览，核对初始画面与正常业务交互。模拟操作仍可用、业务反馈可读、评审控件及测试参数均未进入默认采集，三项分别取证。

## 项目侧模板

随插件分发的 [MCP 适配器](../assets/prototype-inspection/scripts/preview-mcp.mjs)、[JSON 与会话存储](../assets/prototype-inspection/scripts/preview-json.mjs)、[浏览器采集器](../assets/prototype-inspection/packages/protocol/inspection.mjs) 来自已验证的结构化协议原型。它们依赖项目现有 `packages/protocol/model.mjs` 的 `loadModel`、`schema.mjs` 的 `validateValue`、页面 stateSchema/defaultState/nodes、组件契约，以及运行时 `snapshot()`。先核对接口，不覆盖已有文件；旧 prototype.yaml 或其他运行时不能直接套用。

兼容项目的最小接线：

1. 将缺少的模块放入对应的项目目录，项目侧按已锁版本添加 `@modelcontextprotocol/sdk` 与 `zod` 依赖。
2. 预览启动时调用 `createPreviewJson(projectRoot)` 与 `createPreviewMcp(projectRoot, port)`；HTTP 路由先分别委派给它们，返回 true 就停止，不进入静态文件逻辑。监听本机回环地址。
3. 业务入口 HTML 注入 `link[data-prototype-json]`、`#prototype-ai-json` 和 `#prototype-ai-status`，链接为该页面 `/api/prototype.json?page=...`，页 ID 应正确 URL/HTML 转义。默认仅注入不可见的 link 元数据；显式阅读模式再呈现可见链接和状态。适配模板采集器，使其能通过 link 启动并在没有可见状态元素时同步。
4. 初始页面、各场景和会话写入/读取均按项目业务契约投影，模板中的原始 page 和 snapshot 须按实际模型适配。浏览器 runtime 建立后调用 `createInspection(businessRoot, () => businessSnapshot())`；首屏、每次 render/state 更新及场景切换后调用 `publish()`，不只依赖点击事件。保持每窗口独立会话，密码等敏感数据不得进入状态快照；模板只自动遮蔽密码控件值，项目状态中的敏感字段需在快照源剔除。
5. 构建并验证：MCP 初始化与工具发现、结构/组件/动作、两个窗口的独立状态、场景切换与弹窗、密码遮蔽、无效/过期会话，以及服务不可达时的明确错误。只记录实际执行结果。

默认会话 30 分钟未同步过期、最多 100 个，重启服务清空；快照来自本地原型，不调用真实激活或支付。模板不是平台部署服务，静态包发布不会自动获得 MCP 后端。
