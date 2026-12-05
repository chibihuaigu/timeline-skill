# 多维分类模型（C）设计稿 v0.1

日期：2026-12-04
状态：C0 已确认（2026-12-04）
实施：C1/C2 已提交 `fd00532`；C3 于 2026-12-05 完成，待提交/打 tag
执行入口：后续 C1-C3 以本稿 + `SKILL.md` 为准；本稿只定设计，不含代码。

## 1. 目标

把现在的“单分类 + 硬数量”模型，升级为“主分类 + 多值标签 + facet 分组 + 覆盖/饱和”的模型：

- 一个事件可以有多个属性：**主分类 1 个 + 标签 0-N 个**；
- 标签按 **facet（维度）** 分组，筛选栏不再是一排平铺的分类；
- 数量限制从数据层移到呈现层；内容覆盖用“覆盖声明 + 定义性 + 饱和”判断，不用固定条数。

一句话：**互斥管维度，不管条目；数字管呈现，不管世界。**

## 2. 设计原则

1. **时间仍是主轴**：`groups` 不变（事件=日期，人物=阶段，概念=阶段）。
2. **主分类负责身份/颜色，标签负责交叉检索**：不要求事件只有一个属性。
3. **facet 是维度，标签是取值**：同一 facet 内取值尽量互斥；跨 facet 可组合；一个事件在每个 facet 上可以有 0/1/多值。
4. **`disputed` 是“事实有争议”的唯一事实源**：`争议` 不是主题分类；话题性质另设 facet（如“话题性质: 争议话题”）。
5. **数量是 UI 预算，不是数据法律**：数据层用覆盖/饱和；UI 用 Top N + 更多 + 搜索。
6. **向后兼容**：旧数据只有 `category` 也能正常渲染/验证；新字段全部可选。

## 3. 数据模型

### 3.1 timeline.json（事件字段）

| 字段 | 必填 | 说明 |
|---|---|---|
| `category` | 是 | **主分类**，1 个；必须在 `config.categories` 中；驱动卡片颜色/身份 |
| `tags` | 否 | 0-N 个标签；`config.facets` 为非空数组时，每个标签必须属于**恰好一个** facet；同一事件内不得重复。`facets` 缺失或为空时允许未分组模式（verify 警告，UI 显示为“标签”单组） |
| `disputed` | 否 | 布尔；“事实有争议”的唯一事实源；`true` 时沿用现有规则（sources ≥2 + 双方口径） |
| `star` / `major` | 否 | 语义不变 |
| `time` / `title` / `content` / `sources` | 是 | 不变 |

`tags` 示例：

```json
{
  "time": "2026.7",
  "category": "真人翻跳",
  "tags": ["抖音", "争议话题"],
  "disputed": true,
  "major": true,
  "title": "男团翻拍引爆，5 小时冲上热榜第二",
  "content": "A 方称 X；B 方回应 Y。",
  "sources": [
    { "url": "https://example.com/a", "name": "示例来源 A", "level": 2 },
    { "url": "https://example.com/b", "name": "示例来源 B", "level": 2 }
  ]
}
```

说明：

- `category` 与 `tags` 不重复：同一个值不能既是主分类又是标签。
- `tags` 是扁平数组；facet 归属由 `config.facets` 决定，事件本身不写 facet 名。
- `status` 不落库：`disputed` 就是状态；页面用「争议」快速筛选，不写 `status` 标签。
- 话题性质（可记作 `topic_nature`）不是事件字段：它是 facet 名（如“话题性质”），事件通过 `tags` 取值。

### 3.2 config.json（分类与 facet）

| 字段 | 必填 | 说明 |
|---|---|---|
| `categories` | 是 | 主分类 → 颜色；建议 2-6 个，>6 需 `facet_rationale` |
| `facets` | 否 | 数组：`[{ "name": "平台", "values": ["抖音", "微博"] }]`；建议 2-6 个 facet |
| `facet_rationale` | 否 | 非空字符串；解释分类数量/单条分类等例外，质量报告会展示 |
| `update` / `timezone` / `order` / `source_levels` | 是 | 不变 |

`coverage` 不在 config.json，属于 timeline.json（见 3.3）。

示例（meme 迁移目标）：

```json
{
  "update": { "mode": "manual" },
  "timezone": "UTC+8",
  "order": "asc",
  "categories": {
    "音乐": "#8e44ad",
    "真人翻跳": "#2980b9",
    "剧情脚本": "#e67e22",
    "AI 二创": "#16a085",
    "媒体讨论": "#7f8c8d"
  },
  "facet_rationale": "5 类为内容形态，与时间阶段正交；媒体讨论仅 1 条，但它是定义性的争议节点",
  "facets": [
    { "name": "平台", "values": ["抖音", "微博", "B站", "跨平台"] },
    { "name": "话题性质", "values": ["争议话题", "政策", "技术", "娱乐"] }
  ],
  "source_levels": [
    { "level": 1, "desc": "官方机构/国际通讯社/领域权威", "sites": [] },
    { "level": 2, "desc": "主流媒体/可信参考", "sites": ["tech.china.com", "sina.cn"] }
  ]
}
```

规则：

- 每个 facet 的 `values` 全局唯一：一个标签不能同时属于两个 facet；重复即 error。
- 主分类值不得出现在任何 facet 的 `values` 中（避免一个词两种身份）。
- 每个 facet 至少 2 个值；只有 1 个值 → warning（这个 facet 没有筛选意义）。
- 每个值至少被 1 条事件使用；未使用 → warning（空筛选按钮）。
- 有 `facets` 时，标签只由 `facets` 定义，AI 不得现场发明；新增标签先加进 config。
- 标签不重复时间维度：标签值等于任何 `groups[].label` → warning。

### 3.3 coverage（可选，覆盖/饱和）

```json
"coverage": {
  "branches": [
    { "name": "狭义相对论", "planned": 5, "actual": 5, "note": "" },
    { "name": "广义相对论", "planned": 6, "actual": 6, "note": "" }
  ],
  "saturation": "连续两批来源无新增 major 节点",
  "uncovered": [
    { "branch": "量子引力", "reason": "尚无公认验证节点" }
  ]
}
```

- 可选；旧数据不写也能过。
- 写了就校验结构：`branches` 非空数组，`planned`/`actual` 为非负整数，`saturation` 为非空字符串；`uncovered` 每项含 `branch` + `reason`。
- 不要求 `planned == actual`；差异必须在 `note` 或 `uncovered` 里说明。
- 质量报告引用它，替代“必须 20-50 条”的硬门槛。

## 4. UI

### 4.1 事件卡

- 主分类：现有彩色 `category-tag`，颜色由 `config.categories` 决定。
- 标签：中性色小 chip，最多显示 3 个，超出显示 `+N`；`title` 里放全部标签。
- `disputed` 徽章、星标徽章：不变。
- 标签 chip 默认不抢分类颜色；facet 颜色只在筛选面板里用。

### 4.2 筛选栏

- 第一行保持：`全部 / 星标 / 争议 / 主分类…`；主分类单选。
- 新增「更多筛选」按钮：打开 facet 面板。
  - 桌面：toolbar 下方浮层，按 facet 分组；每组 Top 6 + 「更多」；值旁显示计数。
  - 移动端：底部抽屉；44px 触控目标；「应用」显示结果数；不横向溢出。
- 已选标签在时间轴上方显示为可删除 chip；提供「清除筛选」。
- 逻辑：**同一 facet 内 OR，不同 facet 之间 AND**；主分类/星标/争议与标签之间 AND。
- 搜索与筛选统一到一个 `applyView()`：搜索 + 筛选同时生效，不再用两套 `display`/`hidden` 机制；日期组无可见事件时隐藏，计数同步。
- 泳道/折叠：P1，不阻塞 C2。

## 5. verify 规则

### 5.1 硬错误（必须修）

- `category` 缺失 / 不在 `config.categories`。
- `tags` 不是数组、含空串、同事件重复。
- 标签不在任何 facet 中（`facets` 为非空数组时）；标签同时属于两个 facet。
- 主分类值同时出现在 facet values 中。
- `disputed: true` 但 sources <2（沿用现有）。
- `coverage` 写了但结构非法。
- `facet_rationale` 写了但为空/非字符串。

### 5.2 软警告（要理由，不阻断）

- 主分类 >6，且无 `facet_rationale`。
- 主分类只有 1 条事件，且事件非 `star`/`major`，且无 `facet_rationale`。
- facet 只有 1 个值。
- 标签只被 1 条事件使用（且无 `facet_rationale`）。
- 单事件标签数 >6（卡片会挤；UI 只显示 3 个）。
- 标签值等于某个 `groups[].label`。
- 标签恰好叫 `争议`（应使用 `disputed` 或“话题性质: 争议话题”）。
- `disputed: true` 但 content 无双方口径信号词（沿用现有 warning）。
- `categories` 里有 `争议`（沿用现有 warning；C1 不升级为 error，避免破坏旧数据）。
- `tags` 非空但 `facets` 缺失/为空（允许，UI 显示为“标签”单组；提示补 facets）。

### 5.3 质量报告新增

- facet 分布：每个 facet 的值 / 事件数。
- 分类例外：>6 或单条分类的理由（引用 `facet_rationale`）。
- 覆盖/饱和：引用 `coverage`，或写“未提供”。
- 争议：`disputed` 条数；`tags` 中“话题性质=争议话题”的条数（两者分开报）。

## 6. 迁移与切片

### C1：数据模型 + verify（不改 UI）

> C1 与 C2 同批发版；C1 单独不合入 main（模板还不渲染 tags，会造成“数据写了但看不见”）。

- 加 `tags` / `facets` / `facet_rationale` / `coverage` 的 schema 支持。
- `verify.py` 加 5.1/5.2 检查；旧数据（只有 `category`）0 错误。
- `examples/` 补一个带 tags/facets 的示例；现有示例保持可跑。
- 测试：旧数据通过、非法标签报错、>6 无理由警告、有理由不警告、coverage 结构。

### C2：模板 UI + 浏览器测试

- 事件卡标签 chip；「更多筛选」面板；OR/AND；Top N + 更多；清除筛选。
- `applyView()` 统一搜索 + 筛选；日期组显隐/计数。
- 移动端抽屉；44px；无横向溢出。
- 浏览器测试：标签筛选、跨 facet AND、同 facet OR、搜索+筛选组合、清除恢复、移动端。

### C3：demo / 示例 / SKILL.md / 发版

- **meme**：分类改为内容形态（音乐/真人翻跳/剧情脚本/AI 二创/媒体讨论）；facet = 平台 + 话题性质；`disputed` 保留。
- **spaceflight**：保留 8 类，写 `facet_rationale` 解释 4 个单条开创性分类；不强行合并。
- **person**：补 `facets`（如“角色: 科学家/教育家/社会活动家”）和关键 tags；不改变现有主分类，避免与“学术/教育/社会”等分类重复。
- **relativity**：分类仍为狭义/广义；facet = 研究性质（理论/实验/应用），给节点打 tags。
- **demo/index.html**：`demo/index.json` 存手写文案（标题/描述/标签），组数/条数/顺序从各源 JSON 派生，统一由 `build_demos.py` 生成；不再手写数字。
- **SKILL.md**：
  - 步骤 3 加“facet map + coverage 声明”；
  - 步骤 5 用“主分类 + tags + facets”替换“分类维度选择”的单分类写法；
  - 2-6 改为“主分类 2-6 建议；>6 需理由；facet 值不设硬上限；UI Top N + 更多”；
  - 20-50 改为“规模预估；覆盖/饱和才是门槛”；
  - 质量清单同步。
- 测试与文档计数更新；发版时写 CHANGELOG。

## 7. 验收标准

- `python3 tests/run_all_tests.py` 全过；`.venv` 全量 0 跳过。
- 旧数据（只有 `category`）渲染/验证与现在一致。
- 新数据：标签 chip、facet 面板、OR/AND、Top N、清除、搜索+筛选组合全部可用。
- 四份 demo：0 错误；警告为 0 或有 `facet_rationale` 说明；`demo/index` 数字与数据一致。
- 移动端 390px 无横向溢出；筛选面板可操作；0 console error。
- 无回归：星标筛选、争议筛选、搜索、皮肤、分享、modal。

## 8. 不做（本轮）

- 泳道/折叠时间轴（P1）。
- 层级 facet / 本体 / 自动打标。
- 把 `category` 改名为 `primary_category`（保持兼容）。
- 改 `groups` 的时间模型。
- web P0（等 C 稳定后再做，避免把旧模型固化）。

## 9. 已确认的 5 个决策（2026-12-04）

> 用户确认：5 项全部按推荐方案执行。

1. **扁平 `tags` + config facets**（推荐）还是事件级 `facets` map？扁平更简单、旧数据零迁移。
2. `facet_rationale` 用**一个字符串**（推荐）还是结构化例外表？字符串够用，质量报告展示。
3. `coverage` 写进 **timeline.json 可选字段**（推荐）还是只放质量报告？写进去可审计。
4. 泳道放 **P1**（推荐）还是 C2 必做？P1 不阻塞主链路。
5. 标签 chip 用**中性色**（推荐）还是按 facet 上色？中性色避免卡片变彩虹。

确认这 5 条后，我按 C1 → C2 → C3 写实施计划；C1 先动 schema 和 verify，不动模板。

## 10. 设计依据（上一轮调研）

- 多维分类/facet：[Heather Hedden, "Faceted Classification and Faceted Taxonomies"](https://www.hedden-information.com/faceted-classification-and-faceted-taxonomies)；[Information Architecture Authority, "Faceted Classification Systems in Technology Services"](https://informationarchitectureauthority.com/faceted-classification-technology-services)
- MECE 的边界：[Consultant Skills, "What is MECE?"](https://www.consultantskills.nl/en/methods/mece)
- 渐进披露：[NN/g, "Progressive Disclosure"](https://www.nngroup.com/articles/progressive-disclosure)
- 饱和/信息量：[Malterud et al. 2016](https://pubmed.ncbi.nlm.nih.gov/26613970)；[van Rijnsoever 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5528901)
- 时间轴分组：[vis.js Timeline Groups](https://visjs.github.io/vis-timeline/docs/timeline)
- 总览优先：[Shneiderman 1996, "The Eyes Have It"](https://hci.stanford.edu/courses/cs448b/papers/shneiderman96eyes.pdf)
