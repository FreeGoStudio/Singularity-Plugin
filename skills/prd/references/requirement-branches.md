# 按需求隔离分支与审查输入（SING-18）

## 文档草稿与原型依据（当前流程）

主文档入口、范围替换及历史维护遵循 [当前实施 PRD](current-prd.md)。本节 `--document-path` 登记的是文档验收材料，不是 WBS 模型输入清单；WBS 默认以本次交付目录的主 `prd.md` 为依据，必要补充单独明确，不递归投递整个验收目录。修改文件位置时同步真实引用与可用的平台配置，旧运行保留原 SHA。

资料仓库先准备 `<Plane需求编号>` 需求分支，再从该分支创建 `draft/<Plane需求编号>` 编辑分支。首次需求以远端 main 为基准；已有需求以远端需求分支为基准。原型仓库继续使用自己的需求分支。历史分支不改名，先核对平台的草稿/需求映射，保留原起点记录。

文档 `submit` 普通 push 只上传草稿，后台创建或复用 `draft/<编号> → <编号>` 的 GitLab MR，再对固定提交异步验收。`pushed_review_pending` 不是验收通过、合并完成或原型输入就绪；失败不会撤回已上传的草稿。首次提交通过可重复的 `--document-path` 登记完整文档目录；未指定时使用 review-path 的父目录（根文件使用该文件）。范围必须覆盖本需求的 PRD、BDD、原始需求与相关业务说明，新增范围须显式更新平台配置。用 `get_requirement_review` 查询准确提交的 MR、状态、原因、建议和历史；执行异常可用 `retry_requirement_review` 重试。

生成或更新原型前执行 `adopt --role documentation --repo <草稿目录> --item <UUID> --review-path <PRD路径>`。命令名及历史 API 名保留兼容，实际请求后台合并远端 MR，不再直接 push 需求分支。它固定当前 HEAD，只有 AI 通过才申请合并；目标变化、源分支新增提交或合并内容不等于已检查草稿时，先在草稿处理并重新推送验收。只有 `prototype_input_ready` 才能开始基于该版本生成原型；`adoption_pending` 必须继续查询，不能当作成功。引用返回的合并后固定资料 SHA（source_sha）；reviewed_source_sha 是检查过的草稿提交，二者可能不同。不追随之后的草稿变更。

AI 未通过或执行异常时展示原问题；项目开发成员可在本人登录的 Plane 页面填写原因并明确人工豁免。Agent 不得代替用户豁免。已人工采用时按 `get_requirement_review` 中完成的采用记录核对准确提交、仓库和版本，并通过平台按 SHA 读回后才使用；记录 `kind=override`，不宣称 AI 通过。本流程不增加 main 合并授权。

登记 Plane 工作项只登记需求，不创建分支。项目绑定与按实际产物准备仓库沿用 [项目绑定](project-binding.md)，不能把准备仓库当成开始需求。

## 开始与恢复

用户要求开始编写 PRD 或 L2 轻量说明时，准备 documentation；要求开始制作原型时才准备 prototype。纯文档需求不准备原型分支。资料草稿分支例如 `draft/SING-18`，采用分支及原型分支例如 `SING-18`，分别关联不可变工作项 UUID、仓库身份、main 起点和 HEAD。跨仓库分支同名不代表 SHA 相同。内部需求包 ID 继续使用平台实际映射，不能因分支改名就擅自改动包目录协议。

使用当前插件完整安装包中的 `skills/prd/scripts/requirement_workspace.py`。它复用 `.mcp.json` 中的 Acceptance 通道、现有鉴权和项目绑定脚本，真实查询项目、工作项及仓库用途；不会创建或猜测远程仓库。独立技能复制目录不包含 MCP 包装时请使用完整插件入口。

```powershell
uv run --script <插件绝对路径>/skills/prd/scripts/requirement_workspace.py prepare --repo <已核实的基础仓库路径> --item <工作项UUID> --role documentation --destination <独立需求目录>
```

原型开始时将 role 改为 prototype，并传入原型仓库及另一个独立目录。默认目录可用业务根目录下 `worktrees/<需求编号>/requirements` 和 `worktrees/<需求编号>/prototype`；用户已有有效目录优先。不得在同一个有改动的目录里来回切换需求分支。

新文档草稿读取远端需求分支 SHA；首次需求尚无远端分支时，先在本地从远端 main 建立需求分支，再创建草稿 worktree。原型新分支仍从 main 起步。提交 `.singularity/requirement.json` 起点记录；准备阶段不推送。首次草稿推送后，后台核验记录的起点属于 main 与草稿历史，再在远端初始化需求基线并创建 MR。起点文件不含凭据或本机路径。不要删除或人工改写它。执行记录保存在 Git common-dir 下 `singularity-workspaces/`，不混入业务文件；工作树项目绑定复用原脚本。

继续工作时先使用已有记录中的目录；不拉取合并 main、不 reset、不 stash、不覆盖未提交文件。重新检出远端需求分支时读取该分支中的起点记录恢复，不用当前 main 重建起点。历史同名分支没有匹配起点记录、分支在其他目录检出、远端不匹配时保留现场并报告；核对历史映射后才安排显式迁移，不自动改名或接管。跨机器只恢复已推送内容，本机未提交内容仍留在原机器。

## 原型开始前的 PRD 推送

用户要求制作或迭代原型时，先检查本次依据的已确认 PRD/BDD 是否已提交并推送到绑定的资料仓库需求分支。该请求包含本前置流程中的文档提交与普通推送，无需再次等待用户单独要求推送；不包含原型仓库推送、合并 main、发起审核或发布授权。用户明确禁止推送时遵从，并说明原型生成的前置条件尚未满足。

复用下方 `submit --role documentation` 流程，只提交本需求相关文件，推送后通过平台按精确 SHA 读回 PRD，核对内容与本次已确认版本一致；已推送且一致则复用，不创建空提交或重复推送。后续原型 manifest 引用该资料仓库身份、路径和 SHA，不能用仅存在本地的提交代替。PRD 在原型迭代前发生变更时，重新完成此步骤。

推送失败、远端缺少该版本或平台无法读回时，不开始基于该版本的原型生成；保留已完成工作并报告实际阻塞，可继续不依赖该版本的资料核对。用户明确要求不依赖已确认 PRD 的探索草案或离线技术样例时，按明确范围处理，不声称满足正式原型前置条件。

推送和读回成功仅表示平台可以读取固定需求输入。接着查询该 SHA 的 AI 验收并执行上述 `adopt` 流程；完成受控采用及固定版本读回后才开始生成原型。

## 提交审查输入

仅需本地收尾时，按 [本地提交收尾](../../../references/commit-closeout.md) 使用本地 Git 提交并遵守 hooks。下方 `submit` 包含 push，不用于仅获本地提交授权的收尾；原型制作所需的文档前置推送授权仍按上节执行。

用户明确要求提交审查，或制作/迭代原型需要完成上述 PRD 前置推送时，执行本流程；后者仅推送资料仓库的本需求文档。其他普通编辑、保存和本地提交不触发推送。先检查 diff、项目 AGENTS 与适用验证，列出本需求文件，不能无差别 `git add .`。已有暂存改动须先核对，脚本不会将其混入提交或自动撤销。

```powershell
uv run --script <插件绝对路径>/skills/prd/scripts/requirement_workspace.py submit --repo <需求工作目录> --item <工作项UUID> --role documentation --path requirements/req18/prd.md --review-path requirements/req18/prd.md --message "SING-18: update PRD"
```

`--path` 可重复，显式指定要提交的新增、修改、删除文件（含原型二进制资源）。`--review-path` 可重复，指定平台需按固定 SHA 读回的现存 UTF-8 PRD/原型入口或配置文件；不是目录，不提交删除后的文件作为读回目标。平台大文件、二进制或权限限制按原接口处理，不伪造读取成功。提交前需确认所有本次验收所需文件均已包含；其他改动保留，未提交部分不属于审查版本。

脚本遵守 Git hooks，向需求分支做普通 push，随后调用现有 `read_bound_project_repository` 按精确 SHA 读回并核对内容。推送拒绝、权限/连接失败、读回版本错误均非成功；已完成的提交/推送保留，再次执行应复用当前提交而不是创建空提交。不得通过 force push、禁用 hook 或合并 main 让测试通过。

资料提交返回 `pushed_review_pending`，验收状态由平台异步更新；原型仓库的 `review_input_ready` 仅表示固定输入已推送并由平台读取。结果含各仓库身份、分支、起点、SHA、文件路径和摘要。回执保存于 Git common-dir 的 reviews 下；不同版本保留独立回执。`ai_review_started` 依据实际查询记录报告，不能把 push 成功当作验收通过。

分支继续提交不改变已固定 SHA。若分别准备文档和原型输入，分别报告两个回执，不能拿文档 SHA 读取原型仓库。无需先合并 main；正式持续原型交付仍按现有固定候选、人工确认和授权流程执行。
