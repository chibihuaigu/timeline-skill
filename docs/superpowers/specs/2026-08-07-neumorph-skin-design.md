# 新拟态皮肤（neumorph）设计文档

日期：2026-08-07
状态：待用户审阅

## 1. 目标

为时间轴模板新增第 5 个皮肤：**新拟态**（neumorphism，软 UI / soft UI 风格）——同色系底色上以"凸起/凹陷"双阴影表达层级，弱化边框与强对比色彩。

- 中文名：**新拟态**
- 英文标识：`neumorph`
- body class：`body.skin-neumorph`

## 2. 背景与约束

- 皮肤系统目前位于调试模板 `/tmp/dual-template.html`（4493 行，4 皮肤：classic 默认 + glacier/kraft/newsprint），**尚未合入正式模板** `templates/index_template.html`；本次只在调试模板上开发，不涉及正式模板。
- kraft / newsprint 开发已收尾，`scripts/check_skin.py`（皮肤布局越界自动检查）已建立——本任务**必跑**（见 §9 步骤 5）。开工前仍建议备份 `/tmp/dual-template.html`（副本存 /tmp，勿入库）。
- 皮肤切换 UI 为左上角下拉 `.skin-select`，JS `setSkin(name)` 切换 body class；本皮肤在下拉与 `setSkin()` 处**追加**（`<option value="neumorph">◐ 新拟态</option>` + remove 列表追加 `skin-neumorph`），不重写。
- 深浅双主题均需适配（选择器：`body.skin-neumorph` 与 `html[data-theme="dark"] body.skin-neumorph`）。

## 3. 设计方向（已与用户确认）

- **方案 B：软胶质感（soft-silicone）**——凸凹语言克制使用：
  - 凸起只给卡片级元素（事件卡/bio 卡/统计卡/浮层）
  - 凹陷只给交互与标签类元素（搜索框/筛选 active/时间标签/类别标签/来源链接/按钮按下态）
  - 时间轴竖线做"弱凹槽"细线，节点圆点凸起
  - 信息层级靠"凸-平-凹"三级，而非色彩对比
- **主色调：暖灰米白**（与现有冰蓝的冷调拉开距离）
- **类别色与来源语义色保留但降饱和**（事件卡左边框类别色降饱和 ~35%、来源红/蓝/灰降饱和）
- 交互反馈：凸 → hover 增强 → 按下内陷；凹 → focus 内影加深；尊重 `prefers-reduced-motion`

### 3.1 设计自省（frontend-design 视角）

`#E9E6DF` + 陶土橙恰好撞上"warm cream + terracotta"的 AI 默认模板 look——**本皮肤的立身之本是凸凹双影语言本身**，不是配色。因此：

- 阴影质感要做足：双影模糊柔和、层次清晰（卡片 14px / 浮层 24px / 小元素 5-7px 三级），宁可"软"不可"平"
- 凸起只给卡片、凹陷只给交互与标签（方案 B 已确认）——**层级靠"凸-平-凹"而非色彩对比**，这就是签名
- 若阴影质感不足，会滑向"米色扁平卡片"模板感——验收时以"关掉阴影后是否还像新拟态"自测

## 4. Token 体系

### 4.1 浅色（`body.skin-neumorph`）

> 对比度已实测（底 `#E9E6DF`，小字 ≥4.5:1 标准）：正文 9.10 / 次级 5.43 / 三级 4.52 / 弱化 4.73 / 主色 4.69 / 来源红 4.76 / 来源蓝 4.67 / 来源灰 5.04。**原方案 `#C08552`（2.51）、`#8F8B80`（2.73）、`#A5A196`（2.07）、来源色（2.8-3.2）均不达标，已整体加深一档。**

| token | 值 | 用途 |
|---|---|---|
| `--bg` / `--card-bg` | `#E9E6DF` | 底色 = 卡色（同底同卡，凸起靠阴影） |
| `--shadow-light` | `#FBF8F2` | 凸起高光（左上） |
| `--shadow-dark` | `#C7C3B8` | 凸起暗影（右下） |
| `--shadow-raised` | `6px 6px 14px var(--shadow-dark), -6px -6px 14px var(--shadow-light)` | 卡片凸起（统一变量，防性能/不一致） |
| `--shadow-raised-lg` | `10px 10px 24px var(--shadow-dark), -10px -10px 24px var(--shadow-light)` | 浮层/悬浮感（hover、popover、modal） |
| `--shadow-raised-sm` | `3px 3px 7px var(--shadow-dark), -3px -3px 7px var(--shadow-light)` | **小元素凸起**（节点圆点/圆钮/toc-link hover）——统一 14px 模糊在小元素上会糊，必须分档 |
| `--shadow-inset` | `inset 4px 4px 10px var(--shadow-dark), inset -4px -4px 10px var(--shadow-light)` | 凹槽元素（搜索框/日期胶囊/来源条） |
| `--shadow-inset-sm` | `inset 2px 2px 5px var(--shadow-dark), inset -2px -2px 5px var(--shadow-light)` | **小元素凹槽**（event-time/category-tag/source-link/filter-btn.active） |
| `--shadow` | `0 2px 8px rgba(31, 29, 24, 0.15)` | **兜底阴影 token**（SKIN-GUIDE §2.1 必列）：未显式覆盖元素的通用阴影，防 classic 深蓝残留 |
| `--text` | `#3D3A33` | 正文（暖深灰，不用纯黑） |
| `--text-secondary` | `#5F5B52` | 次级文字 |
| `--text-tertiary` | `#6B675E` | 三级文字 |
| `--text-muted` | `#68645B` | 弱化文字（footer 等 12px 小字，4.73 ✓） |
| `--primary` | `#8A5A33` | 暖陶土橙（加深版）：日期锚点/阅读进度条/链接/active 筛选文字（4.69 ✓） |
| `--primary-light` | `#A56F44` | 主色亮阶（**仅 hover/高亮装饰，不作小字文字色**，3.40） |
| `--primary-dark` | `#7D502D` | 主色暗阶（5.51，链接 hover 加深用） |
| `--secondary` | `#C9A227` | 星标金（全局统一保留） |
| `--border` | `#D8D4CA` | 极浅边界（以阴影代边框为主） |
| `--glass-bg` | `rgba(233, 230, 223, 0.9)` | **兜底毛玻璃 token**：新拟态不用玻璃，设同底色防残留 blur 违和 |
| `--glass-border` | `rgba(61, 58, 51, 0.12)` | 同上边框兜底 |

### 4.2 深色（`html[data-theme="dark"] body.skin-neumorph`）

深色本质：底暗、影更暗、高光**仅比底略亮**（禁用纯白高光，防深底过曝成亮边）。

| token | 值 | 说明 |
|---|---|---|
| `--bg` / `--card-bg` | `#2B2824` | |
| `--shadow-light` | `#37332D` | 比底略亮，勿再提亮 |
| `--shadow-dark` | `#1E1B18` | |
| `--shadow-raised` / `-lg` / `-sm` | 同浅色结构，深浅值独立 | 深色阴影偏移量可略减（暗底上感知强） |
| `--shadow-inset` / `-sm` | 同结构 | |
| `--shadow` | `0 2px 8px rgba(0, 0, 0, 0.4)` | 兜底 |
| `--text` 四级 | `#E8E4DC` / `#B8B3A8` / `#96917F` / `#948F83` | 弱化 4.55 ✓（原 `#7E7A6F`=3.42 不足，已提亮） |
| `--primary` | `#D9A57C`（深色独立亮阶） | 6.72 ✓ |
| `--primary-dark` | `#B98A62` | 4.80 ✓ |
| `--border` | `#3A362F` | |
| `--glass-bg` | `rgba(43, 40, 36, 0.9)` | 兜底 |
| `--glass-border` | `rgba(232, 228, 220, 0.1)` | 兜底 |

## 5. 凸凹映射表

> **阴影分档铁则**：大卡用 `--shadow-raised` / 浮层用 `-lg` / **小元素（圆点、圆钮、小标签）必须用 `-sm` 档**——14px 模糊在 10-40px 元素上会糊成一团。凹槽同理（`--shadow-inset` 大、`--shadow-inset-sm` 小）。

### 5.1 凸起（外双影，卡片圆角 16px）

| 元素 | 说明 |
|---|---|
| `.event-card`（含 `.major`） | `--shadow-raised`；hover → `--shadow-raised-lg` |
| `.bio-card` | `--shadow-raised` |
| `.stat-item` | `--shadow-raised` |
| `.toc` | 平底，hover 凸起（面板 hover → `--shadow-raised`） |
| `.dispute-popover` / `.modal-content` | 浮层高一级：`--shadow-raised-lg` |
| `.ctrl-btn` / `.scroll-top` 圆钮 | `--shadow-raised-sm`；hover 增强、**按下凹陷**（`--shadow-inset-sm`） |
| `.event-card::before` 节点圆点 | `--shadow-raised-sm`（12px 双影，勿用整卡 14px 档） |
| `.toc-link` | 普通平；hover 微凸（`--shadow-raised-sm`）；active 凹入（`--shadow-inset-sm`）+ 主色文字 |

### 5.2 凹陷（inset 双影，小元素圆角 10px）

| 元素 | 说明 |
|---|---|
| `.search-input` | `--shadow-inset`；focus 内影加深 |
| `.filter-btn.active` | `--shadow-inset-sm`（普通态平/浅凸） |
| `.date-label` 日期胶囊 | `--shadow-inset`（**布局锚点不动**：margin-left -85px / padding 9px 20px，铁律 §0） |
| `.event-time` | `--shadow-inset-sm` |
| `.category-tag` | `--shadow-inset-sm` + 文字用 **`--text`（8.06 ✓）**——降饱和类别色只作边框/点缀，不作文字 |
| `.source-link` | `--shadow-inset-sm` + 降饱和语义色左边框，文字用深色变体（见 §7） |
| `.skin-select` / `.stats-expand-toggle` | `--shadow-inset-sm` |

### 5.3 平（中性，纯色 + 极淡噪点）

body 背景、`.filter-bar`（**保持透明容器，铁律 §0**）、`.footer`、`.header` 面板。

**凹槽边文字**（阴影局部压暗）：小标签内一律用 `--text` / `--text-secondary`（凹槽边上实测 8.06 / 4.81 ✓），禁用 tertiary/muted 作标签文字。

## 6. 时间轴专属元素

| 元素 | 处理 |
|---|---|
| `.timeline::before` 竖线 | 1px 弱凹槽细线（inset），不抢戏（线宽属 INFO 级，kraft/glacier 先例） |
| `.reading-progress` | 陶土橙 `--primary`（默认绿须适配） |
| `.update-badge::before` / `.update-time::before` 脉冲点 | 适配陶土色 |
| `.date-group:first-child` 锚点胶囊 | 陶土橙文字/边框（**文字用 `--primary-dark` 5.51 ✓**），凹槽底 |
| **`.header` 内部** | 原版 h1/subtitle 是**写死的白色**——必须显式覆盖：h1 用 `--text`、subtitle 去胶囊底（透明 + `--text-secondary`）、update-info/update-time/update-stats 用 `--text`/`--text-secondary`；header 面板平底同色 |
| **`.update-badge` 胶囊** | 平底 + `--text`（原版半透明白底） |
| **`.bio-avatar` / `.bio-figure`** | 边框用 `--border`（原版色须覆盖） |
| **`.new-badge`** | 平底 + `--primary-dark` 文字 或 主色底米字（二选一，小字须 ≥4.5） |

## 7. 类别色与来源色降饱和

- 事件卡左边框：类别色饱和度降 ~35%、明度提亮，保持识别性但融入暖底；`.filter-dot` 同理
- **来源语义保留**：红=权威 / 蓝=二级 / 灰=内置，**明度同步加深保证小字对比**（实测值）：
  - 浅色：砖红 `#9A4E40`（4.76 ✓）、雾蓝 `#4A6884`（4.67 ✓）、灰 `#636057`（5.04 ✓）
  - 深色：分别提亮一档（如 `#E08A78` / `#7BA3C4` / `#9C978C` 级，实施时实测 ≥4.5）
- `.star-badge` / 星标金色全局统一，不降饱和
- 类别标签文字一律 `--text`（凹槽边上降饱和色不可读，实测 2.2-2.4 ✗）

## 8. 风险清单与对策（对照 SKIN-GUIDE §4 踩坑记录）

| 风险 | 对策 |
|---|---|
| 对比度不足（**本轮实测揪出：浅色原方案 7 处不达标**）| token 已按实测加深一档（§4.1 附对比度数值）；验证时逐元素像素测，小字 ≥4.5:1、凹槽边文字用 `--text`/`--text-secondary` |
| 深色下阴影过曝 | 高光用"比底略亮"灰（`#37332D`）而非纯白；深浅阴影参数独立设计不套用 |
| 深色光照层变亮斑 | 新拟态不用光照纹理，纯色 + 极淡噪点，天然规避 |
| category-tag JS 内联色 | `!important` 覆盖背景为透明/凹槽底，类别色只作边框/圆点 |
| 大阴影性能（509 事件） | 阴影统一变量分档（raised/raised-lg/raised-sm + inset 两档），所有卡片同值 |
| **小元素阴影糊成一团** | 10-40px 元素禁用整卡 14px 档——用 `-sm` 档（§5 铁则） |
| **布局越界（铁律 §0）** | `check_skin.py` 自检 0 WARNING（date-label margin/padding、toolbar 透明、category-tag padding、header 写死白色等锚点） |
| 漏元素 | 按 SKIN-GUIDE §2 清单逐项过（sticky 圆钮/scroll-top/reading-progress/skin-select/modal/popover 子元素/empty 态/**header 内部写死白字**/bio 边框等），不靠记忆 |
| `html` 读不到 body 变量 | 不给 `html` 加背景，靠 body 背景蔓延 |
| 计算样式 ≠ 渲染 | 截图像素验证，深浅各一遍 |
| 文件安全 | 开工前备份 `/tmp/dual-template.html`；select/setSkin 追加不重写 |

## 9. 实施步骤

1. 备份 `/tmp/dual-template.html`（副本存 /tmp，勿入库）
2. 在现有皮肤块之后追加 `/* ===== SKIN: neumorph（新拟态）——body.skin-neumorph 时启用 ===== */` 覆盖块，不碰其他块
3. 定义浅色 token（§4.1）→ 深色 token（§4.2）→ 按 SKIN-GUIDE §2 清单逐项覆盖（每项勾选；阴影按 §5 分档铁则）
4. 下拉追加 `<option value="neumorph">◐ 新拟态</option>`；`setSkin()` remove 列表追加 `skin-neumorph`
5. **越界自检**：`python3 scripts/check_skin.py /tmp/dual-template.html` → **0 WARNING** 才算过
6. 深浅双测：截图 + 像素分析，对比度数值验证（小字 ≥4.5:1，凹槽边文字专项采样）
7. 交互验证：hover 增强 / 按下内陷 / focus 加深 / 浮层悬浮感 / `prefers-reduced-motion` 下过渡禁用
8. 大数据验证：509 事件大主题页面跑一遍（渲染/滚动/无横向溢出、阴影无糊块）
9. `python3 tests/run_all_tests.py` 全量测试通过
10. 更新 `SKIN-GUIDE.md`：皮肤表加一行 + 新拟态踩坑记录（若有）+ 切换 UI 说明

## 10. 验收标准

- [ ] `check_skin.py` 越界自检 **0 WARNING**
- [ ] 浅色、深色各截图像素验证，对比度小字 ≥4.5:1（正文/次级/三级/弱化/主色/来源色**逐色数值确认**）、凹槽边标签文字 ≥4.5、无异常色块/纹理透出
- [ ] 凸凹层级正确：卡片凸（大档）、小元素凸/凹（sm 档无糊影）、工具栏平且透明
- [ ] 交互反馈生效且尊重 `prefers-reduced-motion`
- [ ] 类别色/来源色降饱和但语义可辨（文字对比 ≥4.5）
- [ ] 509 事件大数据页无异常、无横向溢出、阴影渲染正常
- [ ] 全量测试通过
- [ ] 不破坏 kraft 及其他皮肤（kraft 改动保留）
