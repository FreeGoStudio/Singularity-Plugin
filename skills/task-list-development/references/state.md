# 用户目录状态与恢复协议

## 存储和入口

工具：`scripts/state.py`，Python 标准库，无第三方依赖。执行 `python -X utf8 <技能目录>/scripts/state.py --help` 查看接口。`--store` 可指定用户管理的外部记录根目录；测试使用临时目录。默认 `$CODEX_HOME/task-list-development` 或 `~/.codex/task-list-development`。不要把覆盖目录设为业务仓库。

项目 ID 为规范化绝对项目根路径的 SHA-256 前 24 位；Windows 路径忽略大小写。项目索引保存完整路径以检查身份。同名不同路径隔离；新 worktree 默认独立。移动项目时使用 `rebind` 显式绑定已知项目 ID 与新路径，保留 ID，不自动合并历史。

```
<store>/projects/<project-id>/
  project.json
  runs/<授权范围ID>/run.json
  runs/<授权范围ID>/tasks/<任务ID>.json
  runs/<授权范围ID>/sources/<来源ID>.json
```

执行范围、任务、来源 ID 限 ASCII 字母数字及连字符、下划线，最长 80 字符。实际业务编号不符合时使用稳定存储 ID，原编号存 `task_id`，不要修改业务编号。

工具用临时文件加原子替换写入单份记录，以独占锁和 `expected_revision` 防止并发覆盖。锁冲突立即报错；残留锁须确认无写入进程后人工移除，不按时间自动抢锁。多个记录不是原子事务：先来源、再任务、最后执行索引。恢复时索引只是指针，以任务原文和真实工作区核对；不得假设多次写入全部成功。

## 命令

所有 JSON 输入均使用 UTF-8 文件，通过 `--input` 传入，不在 shell 拼接原话。输出为可分页文本，默认每页 10,000 字符，输出总长不超过 12,000；页头标明当前页及总页数，相关原文必须读取完全部页。只读命令不创建目录、快照或改写状态。

- `init --project-root PATH --source-root PATH --code-root PATH`：建立或读取项目索引，`--code-root` 可重复。重复初始化不会覆盖既有映射。
- `list --project-root PATH`：按完整路径列出绑定项目 ID；不按名称模糊匹配。
- `rebind --project ID --project-root PATH --expected-revision N`：移动后的显式重新绑定。来源仓库和代码仓库映射如有变化，再用 `put --kind project` 更新并复核来源路径。
- `put --project ID --run ID --kind run|task|source --id ID --input FILE --expected-revision N`：完整替换指定记录的 `data`，创建时 N=0，更新时使用读到的修订号。run 不需要 `--id`。项目映射更新用 `--kind project`，无须 run。
- `get --project ID --run ID --kind run|task|source --id ID [--page N]`：按需读取一份记录；项目记录用 `--kind project`。禁止为恢复便利批量 cat 全部状态文件。
- `resume --project ID --run ID [--page N]`：仅返回项目映射、当前执行索引和 `current_task` 指向的任务记录，不自动读取来源正文、其他任务或 Git；输出不构成已完成恢复检查。
- `fingerprint --path PATH [--start N --end N]`：读取文件并输出定位、UTF-8 文本指纹；行号为一基、两端包含。不带行号则计算整个文件的文本指纹。按标题先定位当前片段再指纹，避免整份清单作为恢复输入。
- `check --project ID --run ID [--page N]`：检查当前任务和授权范围的来源入口，检测来源文件缺失或指纹变化、确认引用缺失、状态记录损坏；不检查依赖产出的业务正确性、不遍历其他任务。发现问题非零退出。

## 记录结构

工具管理外层 `schema_version: 1, revision, updated_at, data`。以下字段是工作流契约；工具检查基础类型和必要字段，业务状态及原话真实性仍须代理核实。

项目 data：`project_root`、`source_root`、`code_roots`（绝对路径数组）。工具 init 生成；更新不可改变 project_root，移动需 rebind。

执行 data：`scope`（用户授权范围简述，区分仅推荐、单项实施与范围内连续开发）、`authorization_sources`（来源 ID 数组）、`current_task`（存储任务 ID 或 null）。可加字符串 `selection_note` 保存推荐编号、详情入口、就绪依据和实际阻塞；它不产生执行授权。不复制全部候选视图、依赖图、任务内容或逐步历史。

任务 data 必备：`task_id`、`source_ids`、`acceptance`、`implementation`、`verification`、`final_acceptance`。后三项各为含 `status` 和 `evidence` 的对象，状态值由项目语义决定，需清楚区分未做、完成、失败、待外部验收。另按需保存：

- `dependencies`：任务编号、依赖类别、所需产出及证据；不是自动执行列表。
- `gaps`、`blockers`、`out_of_scope_findings`：仅当前有效结论。
- `repositories`：根路径、分支、HEAD、工作区基线和待提交差异说明。
- `checks`：验收点、命令、结果、适用代码状态、证据入口。
- `commits`：仓库路径、哈希、关联验收点。
- `next_candidate`：候选下一步，必须经恢复检查重新授权匹配。
- `architecture_review`：可选对象，含 `source_ids`（相关架构或依据来源 ID 数组）和 `conclusion`（非空字符串，说明约束、拟修改或实际差异及具体符合性结论）。这里的来源必须同时列入任务 `source_ids`，使 `check` 能检查它们的指纹；不得因为标记为架构用途而跳过原文读取。文档缺失或不适用时数组可以为空，但结论必须说明已核查的结构证据、缺失影响或不适用理由。可以另加 `code_state` 保存核查对应的 HEAD／差异说明；提交前更新结论。
- `material_gaps`：可选的非空描述字符串数组，每项写具体缺失资料及其影响；无缺口用空数组，不写泛化环境清单。是否阻止当前修改由真实影响判断，不由字段存在与否决定。

文件来源 data：`type: file`、`path`、`locator`（标题或任务编号）、`sha256`；可带 `start_line/end_line`。文件内容不复制到台账。范围变化导致行号失效时，按 locator 回原文件重定位，不把旧行号的新文本当原要求。指纹只提示变化，不裁定新旧要求优先级。

所有来源可带非空字符串 `purpose` 表示用途，建议采用 `task_detail`、`parent`、`architecture`、`contract` 或 `confirmation`。标识仅用于定位，不授予权威性或表示已读取；未确认架构提案仍须按候选处理。完整任务、必要父包、架构和契约的来源均通过当前任务 `source_ids` 关联。其他用途可用具体名称，不把推荐值作为通用业务枚举。

对话来源 data：`type: user_message`、`text`（逐字原文）、`origin`（已知聊天/消息定位；无 ID 时诚实说明来自当前用户消息）、`scope`、`supersedes`（被明确替代的来源 ID 数组）、`status`（active 或 superseded）。原文记录不可覆写，只能更新其状态；修正来源通过新增记录表达，不造消息 ID。标记替代必须有用户依据，不能仅因时间较新就宣布全文失效。长原话独立保存并分页，任务状态不复制正文。

兼容性：新增字段均可选，继续使用 schema_version 1，不批量迁移或改写旧记录。旧来源无需补 purpose，尤其不要为了补标识改写不可变的用户原话来源。旧任务缺少 architecture_review 时正常读取，但执行者必须补做当前架构检查后再实施；工具不会把字段缺失自动判定为通过。用途、核查结论和缺口字段只做结构校验，不能证明语义一致、架构符合或依赖满足。

## 恢复顺序

1. 读技能入口和适用 AGENTS.md；`list` 定位项目，存在多执行范围时从已知 run ID 或目录名定位，无法确认授权范围再询问。中断可能发生在保存来源后、更新索引前：核对当前执行范围 sources 目录的文件名及修改时间，按需检查晚于任务检查点的来源，找回尚未关联的用户确认；不要直接把它当成无效历史，也不要向上下文载入全部来源。
2. `resume` 读取完必要页面；`check` 检查来源入口，失败需核查，不能继续依赖失效记录。
3. 分别 `get` 当前任务 `source_ids` 和执行 `authorization_sources` 指向的来源。对话读取原文；文件按 locator 读取当前原文。沿编号和链接追溯完整任务卡、必要父包、契约及最新有效确认；失效链接先查迁移索引与搜索结果，显式替代链也须核对。只有简版或摘要时不能视为详情已齐。
4. 重读当前任务适用架构章节并核对有效性；旧记录无架构来源或结论时从项目导航、任务引用和代码仓库定位补查。文档变化不得仅刷新指纹消除报错，必须先判断对实现的影响。缺失或冲突按 workflow.md 的影响规则处理。
5. 读取当前 Git 状态、HEAD、分支和相关提交，核查真实前置产出。工具不会代替执行者判定 Git、依赖或验收状态。对照 workflow.md 处理中断、提交滞后和变化。
6. 将验收点、架构约束、代码缺口与当前动作重新对应，确认仍在授权范围内，才开始业务修改；仅推荐时不进入实施。旧推荐不绕过当前依赖核查。

损坏记录不自动重建或清空，先保留文件并报告；用原始需求、代码与 Git 证据恢复，不能把损坏台账推断成未实施。避免长期膨胀：完成任务留在各自文件中不默认加载，当前索引和任务只维护现状，原始用户来源不裁剪或用摘要替换。不对原始要求设置丢弃式长度限制。
