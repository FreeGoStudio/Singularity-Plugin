# 截图参考与设计复用

用户提供参考或项目已有截图知识库时使用；不作为所有需求的固定前置关卡。不要求低模、InterfaceBaseline 或 HTML 治理清单。现有 Token、组件与已确认规则优先，截图用于补充视觉与布局事实，不替代业务规则。

## 定位与读取

- 用户指定的参考优先。项目采用本工具的 Knowledge 约定时，读取 [knowledge-bases.json](knowledge-bases.json)，执行 `scripts/Resolve-KnowledgeBase.ps1 -ProductId <id> -WorkspaceRoot <项目根目录>`。默认 POS 是继承的示例映射，不代表本插件只支持 POS；其他产品提供项目配置并用 `-ConfigPath` 指定。
- 解析器只检查工作区 `Knowledge` 下的 manifest 与截图目录；返回 blocked 仅说明该知识库不可用，不代表全部设计工作阻塞。用户指定其他目录时按其明确路径读取，不假装解析器支持该参数，不静默换用无关知识库。
- 根据 manifest 的业务语义、页面族、状态和基准页关系选择相关截图，检查文件存在，使用图片查看能力实际打开。仅列路径或读取文件名不算读图。
- 在已有 Markdown 设计说明中记录来源、观察、适用区域及缺口，无须新建空清单。保留稳定壳层、区域关系和交互惯例；本次明确要改的内容不因旧截图被锁定。冲突按已确认业务规则处理并记录。

## 元数据工具

三个 PowerShell 工具来自源分支，使用 Windows System.Drawing 读取 PNG 元数据，不依赖外部服务：

```powershell
./scripts/Resolve-KnowledgeBase.ps1 -ProductId POS -WorkspaceRoot '<项目根目录>'
./scripts/Sync-ScreenshotManifest.ps1 -KnowledgeRoot '<项目根目录>/Knowledge' -ManifestPath 'manifests/POS/screens.json'
./scripts/Test-ScreenshotManifest.ps1 -KnowledgeRoot '<项目根目录>/Knowledge' -ManifestPath 'manifests/POS/screens.json'
```

以上路径相对本技能目录。Sync 会改写所选 manifest 的图片元数据，保留人工 semantic；只在需要更新且已获任务授权时运行。工具不会生成缺失的人工语义；新增截图先补充语义。仅支持其实际 PNG 扫描约定，其他格式按项目工具处理。

## 验证

在与参考匹配的视口和业务状态下检查实际 Storybook/业务入口，核对布局、密度、覆盖层和关键区域。没有读到参考图就标记证据缺失；浏览器不可用就标记渲染待验证，不用推测坐标代替截图。已有结构化设计索引优先用于 AI 读取，不为新项目恢复旧 structure.json/布局快照产线。
