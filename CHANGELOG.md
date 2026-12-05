# 更新日志

记录用户可感知的变化与规则改动。执行细则以 `SKILL.md` 为准。

## v1.2 — 2026-12-05

### 新增

- **多标签 / facet 模型**：事件 = 1 个主分类 + 0-N 个标签；`config.facets` 按维度分组；同 facet OR、跨 facet AND；旧数据自动兼容
- **模板 facet UI**：标签 chip（前 3 + 更多）、facet 面板、Top 6 + 更多、已选标签栏、清除筛选、移动端底部抽屉
- **verify 支持**：`tags` / `facets` / `facet_rationale` / `coverage`；硬错误/软警告分开；单条分类/标签、>6 分类用 rationale 说明
- **coverage（可选）**：`branches` / `saturation` / `uncovered`，替代“必须 20-50 条”的硬门槛
- **demo 迁移**：meme 改为内容形态分类；person 加角色 facet；relativity 加研究性质 facet；spaceflight 保留 8 类 + rationale
- **demo/index 生成**：文案在 `demo/index.json`，组数/条数/顺序从源数据派生，修掉导航页过期数字

### 变更

- `SKILL.md` 分类规则改为 facet 模型：主分类 2-6 建议，>6 需 `facet_rationale`；facet 值不设硬上限；节点数量改为“规模预估 + 覆盖/饱和”
- 质量报告新增 facet 分布、分类例外、覆盖/饱和、争议计数
- 质量清单第 7/14 条同步到 tags/facets

### 工程

- 测试 65 → 115（新增 verify tags/facets/coverage、浏览器标签/facet/OR/AND/移动端、demo/index 防馊）

## v1.1 — 2026-12-04（tag: `v1.1.0`）

### 新增

- **覆盖声明**（步骤 3）：列节点前先声明分支与计划条数，解决"沿既有骨架补点导致偏科"
  - 分支不设上限，每个分支须写计划数 + 依据
  - 分支 >5 时分层而非砍掉
  - 理论类分支必须有验证节点，无验证须标注"尚无公认验证"
- **分类维度正交**（步骤 5）：`categories` 必须与 `groups` 承担不同维度
  - event = 领域 / person = 领域或角色 / concept = 分支（多线主题筛选栏即分支导航）
  - `争议` 不再作为分类（由 `disputed` 字段与徽章表达）
- **链接实测纪律（分层）**：引用类 / 渲染类 / 虚构类三套标准
  - 未实测 ≠ 已失效：受限网络不得因此删除权威来源或改用弱来源
  - 判死三步法：换 UA 复核 → 域名根路径对照 → 交叉确认
  - 判死后须连带复核依赖它的统计卡与结论
  - 质量报告新增「未实测链接」一栏
- **质量清单第 14 条·分支覆盖对账**：实际分配与覆盖声明一致，差异须写明原因
- **链接体检工具** `scripts/check_links.py`：可达 / 反爬限流 / 连接失败 / 疑似失效 + 来源集中度
- **质量报告新增「来源集中度」**：不同 URL 数 vs 引用总数
- **示例页（demo/）**：事件、人物、概念、热点四份示例 + 导航页，GitHub Pages 在线预览
- **CI**：push / PR 自动跑全量测试（.github/workflows/test.yml）

### 变更

- **排序判据由"模式"改为"用途"**：`update.mode = daily`（追踪型）→ 最新在前；`= manual`（回顾型）→ 从前往后；显式 `config.order` 优先
- 事件模式示例主题由战争类改为「中国航天大事记」；人物/概念示例同步去占位文案
- 配置范本按模式拆分：`example-config.json`（event）/ `person-config.json` / `concept-config.json`
- 模板：窄屏皮肤下拉随页面滚动（避让吸顶工具栏）；`update-time` 空胶囊隐藏
- 模板：删除从未生效的 `.event-card.disputed` 死 CSS（边框归分类、争议归徽章）

### 修复

- 示例与离线来源中的失效链接（cas.cn 404、sina 404）与中文未编码 URL
- 相对论示例补狭义线（1887 迈克尔逊-莫雷、1908 闵可夫斯基、1971 原子钟），狭义 5 / 广义 6
- 航天示例为重大节点补独立来源，不同 URL 数 3 → 8
- 文档中过期的测试用例数与模块说明

### 工程

- 测试 26 → 65 例（新增链接分类、demo 防馊、导航页链接、预览上传等）
- `scripts/build_demos.py`：一条命令重建示例页

## v1.0 — 2026-08-06（tag: `v1.0.0`）

首个公开版本：三模式（事件/人物/概念）、双模式交互（Auto/Manual）、单文件 HTML 产出、5 套皮肤、信源分级与质量报告。
