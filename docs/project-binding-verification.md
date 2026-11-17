# 目录项目绑定：实现与验收

需求依据：2026-11-17 用户确认“首次运行从当前目录读取绑定，没有就提示按项目名称搜索或粘贴链接，选择后自动保存 UUID，更新并重新安装插件”。本次只修改插件，不改平台、不创建业务项目/需求、不替用户选择本仓库的业务归属。

## 现有接口核验

本次通过已连接的 Plane MCP 实际执行了：

- `list_accessible_projects({})`：返回当前用户可见项目，包含 `id`、`name`、`identifier`、`workspace` 与 `next_offset`。
- `list_accessible_projects({search: "Singularity"})`：实际返回匹配项目，证实名称搜索可用。
- `get_project({workspace: <搜索结果slug>, project_id: <搜索结果UUID>})`：成功返回对应项目与最新名称。详情的 `workspace` 是 UUID，不能覆盖搜索结果的 slug。

只读核对现有 Plane 源码 `apps/api/plane/singularity/api.py` 的 `Projects`：仅查询当前用户可见项目，支持名称包含匹配、简称精确匹配和 UUID；以 `next_offset` 分页。`apps/api/plane/singularity/urls.py` 注册 `projects/`，现有原生项目路由提供详情。插件通过 MCP 复用认证和权限，不新增 HTTP 客户端、令牌存储或 Gateway。

工作项短链接所需的 `get_work_item_by_identifier` 已在本次宿主工具定义中核实；本次未对真实工作项执行该查询，也未修改真实项目名称或访问权限。链接解析及改名行为在隔离样例中验证，不冒充真实项目变更验收。

## 实现与自动验证

- 两个技能入口均先执行共享项目绑定流程；本地脚本只负责目录查找、链接解析和原子保存，远端核实与用户选择由技能调用已有 MCP 完成。
- 配置为 `.singularity/project.json`，保存连接实例、工作空间 slug/可选 UUID、项目 UUID 和展示名称/简称；不保存凭据。
- 隔离测试覆盖首次提示、选择后保存、子目录复用、最近绑定优先、仓库边界、独立 Git 工作树、非 Git 目录、项目改名、同名项目与不同实例不能隐式换绑、损坏配置不覆盖、链接解析、禁止保存凭据及 Windows 中文 CLI 输出。
- 执行 `python -X utf8 -m unittest discover -s scripts/tests -p test_project_binding.py -v`；另验证技能结构、迁移摘要/引用及已安装插件文件一致性。

## 验收边界

实现和确定性脚本验证不等于实际用户完成选项目。真实接口的名称搜索和 UUID 详情查询已验证；首次对话提示、用户选择到真实业务目录绑定的最终体验，留待用户在业务目录首次使用时确认。本插件仓库不生成业务绑定文件。没有平台连接时明确缺项，保留既有绑定并可继续独立需求讨论，不宣称远端核实成功。
