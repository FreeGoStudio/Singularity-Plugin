# 安装与环境检查

1. 核对本插件源码来源及目标工作目录。优先读取随技能提供的 `SKILL.md` 和 references，不能因当前会话未加载就认定未安装。Codex 本地安装目录使用用户指定的 `CodexHome/skills`，否则为 `CODEX_HOME/skills` 或用户目录 `.codex/skills`。
2. 本插件源码仓库提供 `scripts/install-skill.ps1`，默认一起安装 prd、prd-setup、prototype-publish，保留跨技能引用；已有版本默认备份。单独指定技能时安装器补齐其本地依赖。命令示例：`./scripts/install-skill.ps1 -SkillName prd -CodexHome <目标目录>`。该脚本属于源码仓库，不假定安装后的 skill 目录内有副本；若只有已安装技能则先定位源码仓库。远程安装必须明确 RepoUrl/Branch，避免取得来源仓库的旧 HTML 分支。
3. 核对目标项目是 `project.config.json` 还是 `prototype.yaml`，沿用其依赖与锁文件。新项目按当前原型平台初始化器生成；不为环境检查迁移旧项目，也不修改原型服务部署副本。
4. 检查 Git、PowerShell、Node/npm、目标目录写入权限以及浏览器自动化能力。Node 的实际最低版本以工程依赖 engines 与平台要求为准；本技能不硬编码未来版本。执行用户授权的依赖安装和项目构建，保存退出码与错误，不忽略原生命令失败。
5. 本仓库 `examples/storybook-todolist/prototype` 是旧协议兼容技术样例，仍属于 Storybook 模式；其锁文件支持本地 `npm ci`、`npm run build`。不把样例当成新结构化项目模板。平台完整包采集、播放器与固定入口验证使用平台现有工具，确认其副作用和证据目录，不覆盖既有验收记录。
6. 本地预览绑定回环地址；检验 Storybook Manager、实际画布和至少一个新增/修改/删除或表单反馈流程。跨应用播放器能力应在完整包入口验证，独立 iframe 不证明跨应用通过。缺少浏览器时明确待验证，不能编造截图或交互结果。
7. 平台接入另检查实际可用的 MCP/API、项目与仓库关联、权限及依赖。凭据仅留在受控配置；不输出密码或凭据内容。安装、构建、浏览器、平台预览和正式交付分别报告。
