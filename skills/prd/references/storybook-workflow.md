# Storybook 生成、校验与交付

## 生成

1. 核对平台服务目录、目标业务仓库/分支、project/workspace 身份及依赖锁。平台入口以当前 README、IMPORT 和 `docs/design-system-integration.md` 为准；本机源码定位见本插件根目录 AGENTS.md。路径只用于资料定位，不写死进产物。
2. 新项目使用平台 `platform/scripts/init-structured-project.mjs` 或现有初始化业务接口，读取参数定义后在已授权空目录生成。其 `project.config.json` 使用协议 2.0；Token、组件契约、页面、状态/动作、Target 与 Storybook 从项目内 Schema 和生成的 AI 读取说明获取。平台 `platform/templates/prototype` 同时含兼容资源，不能仅复制旧 prototype.yaml 就声称创建了当前协议工程。已有工程只补缺口，不覆盖用户源码、不自动迁移。
3. 对结构化项目，复用 Token、组件契约和场景，按 Target 配置构建业务入口与 Storybook 组件入口；不要将业务入口强制改成单个 Story。对旧 `prototype.yaml` 项目，保留应用壳 Story 的连续流程与稳定 CSF id/导出名，不为每个输入或弹窗拆 Story。页面映射和 story_id 以实际配置 Schema 为准。
4. 需求 YAML 使用平台支持的 Target/App + route + element_id/功能视图引用，所有标注与 walkthrough 指向现存页面、场景和语义目标。业务规则保存在固定版本 PRD，标注不能成为唯一规则来源。
5. 沿用目标工程的根构建命令与 npm 锁文件，构建全部注册 Target/App 和需要的播放器。平台 Runner 若使用预装依赖，先核对锁文件兼容性；不擅自升级共享 Runner，缺项记录为构建条件，不额外引入第二种锁文件。
6. 使用播放器的流程通过现有 SDK 连接并声明有效入口；Manager/直接画布使用独立模拟状态，平台上下文握手失败不能降级放行。跨应用数据通过 SDK patch 与 appStates，由播放器持有；需跨重挂载保留的输入草稿也进入会话状态。结构化独立业务入口按其运行时协议初始化，不直接套用旧 SDK 调用。
7. 播放器首次进入、场景选择、重置、外层刷新初始化；切页、换 Story、内层 iframe 刷新保持会话；新窗口独立。范围提示用于评审聚焦，不禁用未标注控件。独立业务入口另核对其 page/scenario/state/theme 等参数与实际状态行为。

## 验证

读取平台 `platform/server/config.mjs`、`platform/server/artifacts.mjs` 和项目版本化协议工具的校验约定。运行需求包与页面引用检查；全部 Target/App 真实构建后，检查配置的业务入口及 Storybook index.json 中对应 Story 是否存在。用平台现有 Artifacts 收集与校验能力处理完整输出，不自行从单 HTML 扫描依赖。

结构化项目按当前协议工具执行 `node packages/protocol/cli.mjs validate .`，以真实完整提交生成 manifests；默认先读固定版本 `.manifests/` 和相关源码，再用浏览器验证交互与视觉。源码有未提交改动时不能将索引冒充某个已提交版本。旧协议项目不强行运行不存在的协议命令。

按本次改动涉及的实际入口与验收场景进行浏览器检查：业务状态、跨 Target/App/Story、返回、iframe 重载、Manager/直接画布、定位/越界、重置/新窗口、固定子路径与刷新。纯文案修改只验证受影响入口，不将全量回归作为所有变更的固定前置。current 切换后旧会话必须固定资源。历史恢复使用原包，不能重建冒充原批准产物。浏览器或服务不可用时记录待验证，静态通过不等于真实交互或人工业务批准。

## 平台交付

正常接入后由 Plane 工作项映射需求分支，相关源码提交自动生成成功开发预览。明确发起评审才创建冻结集成候选，实际人工在 Plane 按通知逐项通过/驳回；只有明确交付授权后才自动合并并发布同一完整包。技能不代签、不绕过 human 门禁。

平台未配置或自动化尚未启用时，报告具体缺项和实际进度，可继续本地生成/验证；不要宣称自动发布成功。不能使用旧 `prototype-publish -Mode Html/Prd` 的裁剪、链接改写通道交付平台包。

发布完整注册产物：结构化项目包含业务入口、Storybook、平台要求的设计索引和索引允许的源码；旧项目包含完整 storybook-static；同时包含实际需要的播放器/SDK、配置、需求运行资料和模拟数据。以平台归档清单为准，不上传整个源码工作区或凭据。发布阶段不重建、不裁剪、不改写资源；固定 build_id、来源 SHA 与摘要，前后核验一致。通过平台现有预览、归档、权限和恢复能力交付，禁止另建同名部署服务或覆盖其他项目 current。

最终回报资料与原型提交、需求引用、构建 ID、实际预览/固定证据链接及各项验证状态。无连接或权限时明确未回写、未发布，不能用虚构 URL 或模型结论填充成功结果。
