# Singularity Plugin

Singularity AI 原生开发平台的 Agent 插件仓库。当前已迁入需求原型工具链，采用 **Markdown 需求文档 + Storybook 交互原型 + 平台完整包交付**。

| 入口 | 职责 |
|---|---|
| [prd](skills/prd/SKILL.md) | 澄清需求、业务模型、PRD/BDD、Storybook 原型与需求包 |
| [prd-setup](skills/prd-setup/SKILL.md) | 检查/配置技能、本地构建与浏览器环境，定位平台接入条件 |
| [prototype-publish](skills/prototype-publish/SKILL.md) | 经既有平台核验预览或固定候选的完整包交付 |

Plane 负责需求、任务和人工业务决定；GitLab 保存版本化资料、源码与技术证据；独立原型服务负责构建、预览、归档、发布和恢复。当前仓库没有实现 Singularity MCP Gateway 或 ChatGPT 插件宿主包装，迁入技能不等于这些能力已经上线。

## 本地技能安装

在本仓库运行 PowerShell 安装器，可用 `-CodexHome` 指定目标目录：

```powershell
./scripts/install-skill.ps1
./scripts/install-skill.ps1 -CodexHome 'D:/my-codex'
```

默认选择 CODEX_HOME，未设置时使用用户目录下 `.codex`。三个技能相互引用，因此指定任意 `-SkillName` 仍会补齐整个工具组；已有同名技能保留备份，无关技能不变。不自动修改用户当前安装，不自动配置 MCP、账号或平台。远程安装器要求显式 `-RepoUrl` 与 `-Branch`，仅在目标版本已推送后使用；每次使用独立检出目录，不重置已有仓库。

## 工作约定

- 业务文档与原型源码写入目标项目已有资料仓库和原型仓库，不写入插件技能目录。
- 新项目遵循原型平台当前 `project.config.json` 协议与初始化器；旧 `prototype.yaml` 项目保留兼容，不自动迁移。
- 开发预览与正式交付分开；正式交付绑定固定资料/源码版本、候选、真实人工确认与明确授权，发布已确认的同一完整包。
- 缺少工具或服务时继续可独立完成的本地工作，明确未验证、未回写或未发布。

## 样例、验证与来源

- [TodoList Storybook 样例](examples/storybook-todolist/README.md)：保留旧协议的双 App 兼容样例及 Markdown PRD，不是已批准的业务交付。
- `pwsh -File scripts/tests/Test-Migration.ps1`：隔离安装、备份及截图工具验证，不覆盖用户实际技能。
- `python -X utf8 scripts/verify-migration.py`：逐项核对来源迁移清单、文件摘要及技能引用。
- [适配评估](docs/prototype-skill-assessment.md)、[迁移完成记录](docs/migration-completion.md)与[逐文件清单](docs/migration-manifest.json)：记录来源、保留/适配/排除原因及实际验证边界。

旧独立 HTML 产线、平台部署副本和本地运行数据未复制；来源工作目录保持原状。项目上下文和协作要求见 [AGENTS.md](AGENTS.md)。
