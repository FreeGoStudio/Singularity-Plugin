# 截图参考与设计复用

用户提供参考或项目已有截图知识库时使用；不作为所有需求的固定前置关卡。现有 Token、组件与已确认规则优先，截图用于补充视觉与布局事实，不替代业务规则。

## 定位与读取

- 使用用户明确提供或目标项目资料中已登记的参考路径，不预设产品名或目录布局。没有参考时沿用已有设计资产与已确认方向；参考缺失只影响依赖该参考的验证，不阻止独立工作。
- 根据 manifest 的业务语义、页面族、状态和基准页关系选择相关截图，检查文件存在，使用图片查看能力实际打开。仅列路径或读取文件名不算读图。
- 在已有 Markdown 设计说明中记录来源、观察、适用区域及缺口，无须新建空清单。保留稳定壳层、区域关系和交互惯例；本次明确要改的内容不因旧截图被锁定。冲突按已确认业务规则处理并记录。

截图提供视觉基准与区域关系，不要求逐节点复制坐标。新增及授权修改区域按 [布局与内容共同设计](storybook-workflow.md#布局与内容共同设计) 实现；历史截图或 Figma 坐标资产可作为忠实视觉基准保留，仅在本次授权范围内调整重复、动态或频繁修改的区域，不自动迁移整页或历史项目。

## 元数据工具

项目已有兼容 manifest 时可使用两个 PowerShell 工具，以 Windows System.Drawing 读取 PNG 元数据，不依赖外部服务：

```powershell
./scripts/Sync-ScreenshotManifest.ps1 -KnowledgeRoot '<参考根目录>' -ManifestPath '<索引路径>'
./scripts/Test-ScreenshotManifest.ps1 -KnowledgeRoot '<参考根目录>' -ManifestPath '<索引路径>'
```

以上脚本路径相对本技能目录。manifest 包含 generatedAtUtc、相对参考根目录的 screenshotDirectory 和 screens；每项包含 file、automatic（width/height/sizeBytes/lastModifiedUtc）、semantic（screenId，以及可选 baseScreenId 和业务描述）。不要求项目为使用技能建立此索引。Sync 会改写所选 manifest 的图片元数据，保留人工 semantic；只在需要更新且已获任务授权时运行。工具不会生成缺失的人工语义；新增截图先补充语义。仅支持其实际 PNG 扫描约定，其他格式按项目工具处理。

## 验证

在与参考匹配的视口和业务状态下检查实际 Storybook/业务入口，核对布局、密度、覆盖层和关键区域。没有读到参考图就标记证据缺失；浏览器不可用就标记渲染待验证，不用推测坐标代替截图。已有结构化设计索引优先用于 AI 读取。
