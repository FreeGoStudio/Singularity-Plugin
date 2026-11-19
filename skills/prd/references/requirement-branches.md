# 按需求隔离分支与审查输入（SING-18）

登记 Plane 工作项只登记需求，不创建分支。项目绑定与双仓库基础检出沿用 [项目绑定](project-binding.md)，不能把准备仓库当成开始需求。

## 开始与恢复

用户要求开始编写 PRD 时，准备 documentation；要求开始制作原型时才准备 prototype。纯文档需求不准备原型分支。两个仓库的分支名均为 Plane 的可见需求编号，例如 `SING-18`，分别关联不可变工作项 UUID、仓库身份、main 起点和 HEAD。分支同名不代表 SHA 相同。内部需求包 ID 继续使用平台实际映射，不能因分支改名就擅自改动包目录协议。

使用当前插件完整安装包中的 `skills/prd/scripts/requirement_workspace.py`。它复用 `.mcp.json` 中的 Acceptance 通道、现有鉴权和项目绑定脚本，真实查询项目、工作项及仓库用途；不会创建或猜测远程仓库。独立技能复制目录不包含 MCP 包装时请使用完整插件入口。

```powershell
uv run --script <插件绝对路径>/skills/prd/scripts/requirement_workspace.py prepare --repo <已核实的基础仓库路径> --item <工作项UUID> --role documentation --destination <独立需求目录>
```

原型开始时将 role 改为 prototype，并传入原型仓库及另一个独立目录。默认目录可用业务根目录下 `worktrees/<需求编号>/requirements` 和 `worktrees/<需求编号>/prototype`；用户已有有效目录优先。不得在同一个有改动的目录里来回切换需求分支。

新分支读取远端当时的 `main` SHA，创建 Git worktree，提交 `.singularity/requirement.json` 起点记录；这一步只本地提交，不推送。起点文件不含凭据或本机路径。不要删除或人工改写它。执行记录保存在 Git common-dir 下 `singularity-workspaces/`，不混入业务文件；工作树项目绑定复用原脚本。

继续工作时先使用已有记录中的目录；不拉取合并 main、不 reset、不 stash、不覆盖未提交文件。重新检出远端需求分支时读取该分支中的起点记录恢复，不用当前 main 重建起点。历史同名分支没有匹配起点记录、分支在其他目录检出、远端不匹配时保留现场并报告；核对历史映射后才安排显式迁移，不自动改名或接管。跨机器只恢复已推送内容，本机未提交内容仍留在原机器。

## 提交审查输入

只有用户明确要求提交审查时，才授权本流程提交并推送该需求变更；普通编辑、保存和本地提交不触发推送。先检查 diff、项目 AGENTS 与适用验证，列出本需求文件，不能无差别 `git add .`。已有暂存改动须先核对，脚本不会将其混入提交或自动撤销。

```powershell
uv run --script <插件绝对路径>/skills/prd/scripts/requirement_workspace.py submit --repo <需求工作目录> --item <工作项UUID> --role documentation --path requirements/req18/prd.md --review-path requirements/req18/prd.md --message "SING-18: update PRD"
```

`--path` 可重复，显式指定要提交的新增、修改、删除文件（含原型二进制资源）。`--review-path` 可重复，指定平台需按固定 SHA 读回的现存 UTF-8 PRD/原型入口或配置文件；不是目录，不提交删除后的文件作为读回目标。平台大文件、二进制或权限限制按原接口处理，不伪造读取成功。提交前需确认所有本次验收所需文件均已包含；其他改动保留，未提交部分不属于审查版本。

脚本遵守 Git hooks，向需求分支做普通 push，随后调用现有 `read_bound_project_repository` 按精确 SHA 读回并核对内容。推送拒绝、权限/连接失败、读回版本错误均非成功；已完成的提交/推送保留，再次执行应复用当前提交而不是创建空提交。不得通过 force push、禁用 hook 或合并 main 让测试通过。

成功状态 `review_input_ready` 仅表示固定输入已推送并由平台读取，结果含各仓库身份、分支、起点、SHA、文件路径和摘要。回执保存于 Git common-dir 的 reviews 下；不同版本保留独立回执。`ai_review_started=false`：AI 分析、平台审查运行与返回客户端业务结论由 SING-12 负责，不能声称 AI 已审查。将此固定输入交给已存在的审查/评审入口；接口未实现则报告输入就绪、分析未启动。

分支继续提交不改变已固定 SHA。若分别准备文档和原型输入，分别报告两个回执，不能拿文档 SHA 读取原型仓库。无需先合并 main；正式持续原型交付仍按现有固定候选、人工确认和授权流程执行。
