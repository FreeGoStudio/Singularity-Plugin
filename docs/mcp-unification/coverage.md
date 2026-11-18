# 原 Plane 操作覆盖表

依据同目录 `tool-contracts.json` 的实连工具契约。候选映射不代表参数、权限或结果等价；本阶段所有原操作继续保留。原生 API 家族存在也不代表该 action 已实现。

| 原工具 | 声明操作数 | Gateway 候选（须对等验证） | 其余操作 |
|---|---:|---|---|
| `collection` | 13 | 无 | list, retrieve, create, update, delete, list_pages, search_pages, add_pages, remove_page, list_members, add_member, update_member, remove_member |
| `customer` | 7 | 无 | list, retrieve, create, update, delete, list_workitems, manage_workitems |
| `customer_property` | 7 | 无 | list, retrieve, create, update, delete, get_values, set_values |
| `customer_request` | 5 | 无 | list, retrieve, create, update, delete |
| `cycle` | 11 | 无 | list, retrieve, create, update, delete, list_workitems, manage_workitems, transfer_workitems, complete, archive, unarchive |
| `get_pql_reference` | 1 | 无 | __single__ |
| `initiative` | 10 | 无 | list, retrieve, create, update, delete, list_projects, add_projects, remove_projects, list_workitems, manage_workitems |
| `intake` | 5 | 无 | list, retrieve, create, update, delete |
| `label` | 5 | list → get_project_metadata | retrieve, create, update, delete |
| `member` | 5 | me → get_current_user<br>list_project → get_project_metadata | list_workspace, list_roles, retrieve_role |
| `milestone` | 7 | 无 | list, retrieve, create, update, delete, list_workitems, manage_workitems |
| `module` | 9 | create → create_module；update → update_module；delete → delete_module；list → list_project_modules；list_workitems → list_module_work_items；manage_workitems → assign_module_work_items / remove_module_work_item | retrieve, archive, unarchive |
| `page` | 10 | 无 | list, retrieve, create, update, archive, delete, set_collection, list_workitem_pages, attach_to_workitem, detach_from_workitem |
| `project` | 10 | list → list_accessible_projects<br>retrieve → get_project | create, update, delete, archive, unarchive, worklog_summary, get_features, update_features |
| `project_estimate` | 9 | 无 | retrieve, create, update, delete, link, list_points, create_points, update_point, delete_point |
| `release` | 9 | 无 | list, retrieve, create, update, delete, get_changelog, update_changelog, list_workitems, manage_workitems |
| `release_label` | 6 | 无 | list, create, update, delete, attach, detach |
| `release_tag` | 5 | 无 | list, retrieve, create, update, delete |
| `state` | 5 | list → get_project_metadata | retrieve, create, update, delete |
| `template` | 4 | 无 | list, create, update, delete |
| `work_log` | 4 | 无 | list, create, update, delete |
| `workitem` | 12 | list → list_work_items<br>retrieve → get_work_item<br>retrieve_by_identifier → get_work_item_by_identifier<br>search → find_work_items, search_work_items<br>create → create_work_item<br>update → update_work_item<br>delete → delete_work_item | list_archived, count, archive, manage_assignee, manage_label |
| `workitem_activity` | 2 | 无 | list, retrieve |
| `workitem_attachment` | 5 | 无 | list, read, download_url, upload_from_url, delete |
| `workitem_comment` | 5 | 无 | list, retrieve, create, update, delete |
| `workitem_link` | 5 | 无 | list, retrieve, create, update, delete |
| `workitem_property` | 14 | 无 | list, retrieve, create, update, delete, manage_type_properties, list_options, retrieve_option, create_option, update_option, delete_option, get_value, set_value, delete_value |
| `workitem_relation` | 7 | 无 | list, create, delete, list_definitions, create_definition, update_definition, delete_definition |
| `workitem_type` | 7 | 无 | list, retrieve, resolve, create, update, delete, import_to_project |
| `workspace` | 3 | 无 | retrieve, get_features, update_features |

逐 action 状态见 `coverage.json`；完整输入/输出 Schema 见 `tool-contracts.json`。
