# 当前目录与项目绑定

每次开始需求/原型任务、恢复会话或切换业务目录时，先执行这里的流程。首次运行指首次在业务目录使用插件技能，不是插件安装时；安装器不猜测业务归属。`prd` 与 `prototype-publish` 共用此流程。

## 读取

使用本技能目录下的 `scripts/project_binding.py`，以**当前会话的业务工作目录**为 `--cwd`，不要传插件缓存目录。可用 `python -X utf8 <脚本绝对路径> read --cwd <业务目录>`。

脚本从当前目录向上查找 `.singularity/project.json`，止于当前 Git 仓库/工作树根目录；非 Git 目录只检查自身。最近的绑定优先，新绑定默认保存到仓库根目录，非 Git 项目保存到当前目录。不得根据文件夹名、Git remote 名或聊天标题静默绑定项目。

- `bound`：用绑定的连接、工作空间 slug、项目 UUID 查询项目详情；确认实例和项目身份一致后显示“当前项目：工作空间 / 最新项目名称（简称）”。不重新要求选择。项目改名时可自动保存最新展示名称，保持 UUID。
- `unbound`：提示“当前目录尚未绑定 Singularity 项目，请输入项目名称搜索，或粘贴项目链接。”等待输入；已有明确的名称/链接直接进入查询，不重复索要。
- `error`：配置损坏、无法读取或格式不支持，明确报错并保留文件，不能当作未绑定覆盖。

连接身份包含 `mcp_server`（宿主连接名称）和 `instance_url`（该 MCP 连接已核实的无凭据 HTTP(S) endpoint）。从宿主连接配置获取时只提取这些字段，绝不输出完整配置、header、token。多连接时先选择目标实例；连接别名不等于实例身份。Singularity 0.3.1 插件入口 `singularity_plane`、`singularity_plane_acceptance` 分别复用宿主配置的 `plane`、`plane_acceptance`；旧绑定可在核实相同实例后使用对应插件入口，不因入口改名更换项目 UUID。HTTP endpoint 变更须核实迁移，不能直接拿另一实例查询同一 UUID。stdio 连接须先从该连接已配置的上游实例地址获得无凭据的实例身份，不能编造 URL。

## 搜索或解析链接

先发现当前宿主中对应 Plane 工具并核对参数；下列是已核实的业务方法，命名空间可能变化，不硬编码本机 `plane_acceptance` 前缀。

1. 名称输入：调用 `list_accessible_projects(search=<输入>, workspace=<已知时>, offset=0)`。返回 `results`，每项包含 `id`（项目 UUID）、`name`、`identifier`、`workspace`（slug）；按 `next_offset` 翻页直到用户找到目标或结束。支持名称包含匹配、简称精确匹配和 UUID 搜索。未找到时允许换关键词或粘贴链接，不创建同名项目。
2. 链接输入：运行脚本 `parse-link --url <链接>`。支持 `/{workspace}/projects/{uuid}/...`（含工作项长链接）和 `/{workspace}/browse/{identifier}-{sequence}/`。解析不会发起网络请求或证明权限。后者用 `get_work_item_by_identifier(workspace, project_identifier, sequence_id)` 核实，再取其项目 UUID；不把工作项 UUID 当项目 UUID。
3. 链接的网页域名须与所选连接对应的平台 Web 地址核对（Web 与 MCP 端口可以不同）。无法从受控配置确定对应关系时，让用户选择链接对应的平台连接；不能仅因 UUID 相同就跨实例绑定。不要向粘贴的地址发送现有凭据。
4. 使用 `get_project(workspace=<slug>, project_id=<UUID>)` 核实可访问性和最新名称。注意：这个详情返回的 `workspace` 是工作空间 **UUID**，而搜索结果的 `workspace` 是 **slug**，不可互相覆盖。详情 UUID 可保存为 `workspace_id`。
5. 展示候选“平台连接 / 工作空间 / 项目名称 / 简称”，必要时以 UUID 区分同名项目。用户选择后保存；若用户已明确给出项目链接并要求绑定，则核实后直接保存，无需再次确认。仅有一个搜索结果时仍让用户选择，除非已有明确绑定授权。

## 保存与后续执行

从用户选中的、刚核实的接口结果提取以下白名单字段，写入临时 selection JSON，再运行 `save --cwd <业务目录> --selection <JSON绝对路径>`。命令成功后自动完成绑定，不再要求用户手工填写 UUID 或编辑配置。

```json
{
  "schema_version": 1,
  "mcp_server": "<实际连接名称>",
  "instance_url": "https://<实际实例的MCP地址>/mcp",
  "workspace": "<搜索结果中的slug>",
  "workspace_id": "<详情中的工作空间UUID，可省略>",
  "project_id": "<核实的项目UUID>",
  "project_name": "<最新名称，仅作展示>",
  "project_identifier": "<最新简称，仅作展示>"
}
```

临时文件只含这组身份数据，不复制完整工具结果。配置可随业务仓库版本化，不保存凭据。更新同一身份的展示名称无需重选；更换身份只有在用户明确切换并选择目标后才使用 `--replace`。脚本只负责本地确定性读写，权限核实和选择来自上述 MCP 与对话步骤，不能凭脚本成功宣称远端验证通过。

已绑定但连接超时、未授权、403/404 时，保留绑定并报告“连接/访问待核实”，不能按名称换绑或重建。可继续不依赖远端的需求讨论；项目写入与交付等待恢复验证。脚本依赖 Python 3 和 Git；缺少时报告具体缺项，不假装完成绑定。

绑定成功后显示项目名称、工作空间、UUID 及配置路径。绑定只解决项目身份，不自动创建需求，也不把项目中的任意需求当作当前需求。具体需求标识从用户给出的工作项或后续创建结果获取；使用 `list_project_repositories(project_ref=<UUID>, workspace=<slug>)` 读取已关联仓库，继续原有资料与原型流程。

## 双仓库本地目录约定

新检出默认使用用户指定业务工作目录下的两个同级目录：`requirements/` 保存需求文档仓库（平台用途 `documentation`），`prototype/` 保存原型源码仓库（平台用途 `prototype`）。用户明确指定的路径及已有有效检出优先；不因采用此约定自动迁移或重命名已有目录。插件源码、插件缓存及运维验证目录不作为业务项目默认工作目录。

检出前通过平台项目绑定解析两个仓库，核对已有目录的 Git remote 与绑定身份；目录名仅表示本地用途，不能据此猜测项目或远程仓库。资料与原型各自是独立 Git 仓库，在对应仓库内执行修改、验证与提交。

上述名称是仓库检出目录，不改变仓库内部的路径契约。例如资料仓库内的 `requirements/<requirement_id>/prd.md`，在业务工作目录下的完整相对路径为 `requirements/requirements/<requirement_id>/prd.md`；原型需求包则为 `prototype/requirements/<requirement_id>/`。保留仓库内既有结构，不为消除同名层级而擅自迁移文件。

按前述绑定查找边界，在各 Git 仓库内执行技能时核实该仓库自己的 `.singularity/project.json`；不能假设会读取仓库根目录之外的父目录绑定。两个仓库的项目身份均来自同一已核实的平台项目。
