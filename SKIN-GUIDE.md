# 皮肤系统开发规范（SKIN-GUIDE）

> 时间轴模板的多皮肤体系。本文档规定：皮肤是什么、加一个皮肤要覆盖哪些元素、开发流程与踩坑记录。**新增皮肤/修改主题风格前必读，按清单逐项覆盖，防遗漏。**

## 0. 铁律：皮肤只许改"皮"，不许改"骨"（newsprint 教训，2026-08-07）

皮肤 = 颜色 / 材质 / 字体 / 边框 / 圆角。**禁止**：

1. **改布局几何**：margin / padding / position / top / left / 宽高等定位与尺寸（kraft 先例：`date-label` 的 `margin-left: -85px` 与 `padding: 9px 20px` 从未被改动；newsprint 曾改成 -30px / 6px 4px → 胶囊右移 55px、圆点离开时间线，被用户当场发现）
2. **改容器存在性**：透明→实色（原版 `.toolbar` 是 `background: transparent`，newsprint 曾染成墨黑，被用户发现）
3. **加/删结构性元素与状态**：如给 `.toc-link.active` 加左边框（active 态布局变化）、给 modal-title 加 padding
4. **改文字尺寸**：字号是排版（原版 15px 等），皮肤只换字体族与字重/字距

"觉得这样改更符合风格" ≠ 可以改。风格只通过颜色/材质/字体/边框/圆角表达；做不到就先问用户。

**自动校验**：`python3 scripts/check_skin.py <模板html>` 把本铁律变成可执行检查——WARNING（margin/padding/position/尺寸/字号被改、**原版 `!important` 属性被皮肤覆盖但未带 `!important`**）= 必须修复；INFO（伪元素装饰定位/线宽/display/**原版 `!important` 但皮肤未覆盖**）= 人工确认。新增/修改皮肤后必跑，0 WARNING 才算过。

### 0.1 原版 `!important` / 高特异性规则覆盖纪律（2026-08-07 教训）

原版模板存在带 `!important` 或高特异性（`:first-child` 组合等）的规则，**皮肤覆盖若无同等级武器会被静默压住**，渲染出经典蓝/其他皮肤的残留色（date-label 锚点胶囊橙底、toc-link.active 经典蓝底白字均为实发案例）。

| 原版规则 | 携带武器 | 皮肤应对 |
|---|---|---|
| `.toc-link.active` | `background/border-color/color` 全部 `!important` | 覆盖**必须同带 `!important`** |
| `.disputed-tag` / `.disputed-badge` | `background/color` `!important` | 覆盖必须同带 `!important` |
| `.source-link.*`（各档 + 深色档）| `background/color` `!important` | 覆盖必须同带 `!important` |
| `.date-group:first-child .date-label` | 特异性 (0,3,0)（无 !important）| 覆盖用 `body.skin-x .date-group:first-child .date-label` (0,3,1)，**须写全 background**（曾漏写 background 导致锚点胶囊变主色实底）|
| `.search-match` | `border-left: var(--primary) !important` | 自适应 token，**无需覆盖**（改 box-shadow 即可）|
| `.event-card.disputed` | `border-left-color: var(--text-tertiary) !important` | 自适应 token，无需覆盖 |
| `.date-label` | `position/top/z-index/margin-left` `!important` | **布局锚点，禁止覆盖**（铁律 §0）|

**check_skin.py 自动检测**：原版 `!important` 的样式属性，皮肤覆盖未带 `!important` → WARNING；皮肤未覆盖 → INFO 提示人工确认（自适应 token 可忽略）。新增皮肤后跑一遍即可全查。

## 1. 皮肤体系

| 皮肤 | 英文标识 | body class | 意象 |
|---|---|---|---|
| 经典蓝（默认） | classic | 无（默认） | 深蓝渐变 + 玻璃卡片（原版） |
| 冰蓝 | glacier | `skin-glacier` | 苹果淡蓝液态玻璃 |
| 牛皮纸 | kraft | `skin-kraft` | 旧档案羊皮纸：纸色 + 墨字 + 朱砂印章 + 打字机日期 |
| 旧报纸 | newsprint | `skin-newsprint` | 报纸合订本：泛黄新闻纸 + 油墨黑字 + 褪色报头红 + 直角细墨线 + 中央折痕 |
| 新拟态 | neumorph | `skin-neumorph` | 软胶质感：同色系底 + 凸/平/凹三级双影（凸起=卡片，凹陷=交互与标签）|

**命名规则**（后续新增皮肤沿用）："颜色/材质意象"命名法——中文展示名 + 英文标识（如 羊皮纸 parchment / 石墨 graphite / 琥珀 amber / 青黛 moss）。中文面向用户，英文用于代码（`body.skin-<name>`）。

**代码形态**：每个皮肤是一个独立 CSS 覆盖块，注释 `/* ===== SKIN: <name>（<中文名>）——body.skin-<name> 时启用 ===== */`，以 `body.skin-<name>` 前缀选择器覆盖。切换 UI 为左上角下拉 `.skin-select`，JS `setSkin(name)` 切换 body class。

## 2. 皮肤适配清单（新增皮肤逐项覆盖，禁止遗漏）

> 每项都要写**浅色 + 深色**两套（深色选择器：`html[data-theme="dark"] body.skin-<name> ...`）。

### 2.0 新增皮肤标准骨架模板（直接复制此结构）

```css
/* ===== SKIN: <name>（<中文名>）——body.skin-<name> 时启用 =====
   意象：<一句说明，如"旧档案羊皮纸" />
   【铁律 §0】只许改：颜色/材质/字体/边框/圆角；禁止：margin/padding/position/尺寸/字号/透明→实色 */
body.skin-<name> {
    /* ① token（浅色）——所有颜色在此定义，后续规则引用 var() */
    --primary: ...; --primary-light: ...; --primary-dark: ...; --secondary: ...;
    --bg: ...; --card-bg: ...;
    --text: ...; --text-secondary: ...; --text-tertiary: ...; --text-muted: ...;
    --border: ...; --shadow: ...; --glass-bg: ...; --glass-border: ...;
    /* ② 材质纹理变量（如需；浅/深各一套，如 --<name>-grain/fiber/fold）*/
    --<name>-grain: url("data:image/svg+xml,...");
    /* ③ body 背景：颜色 + 渐变/纹理（浅色大背景禁用低频层，见 §4）*/
    background-color: ...;
    background-image: ...;        /* 签名层放第 1 层（最上），见 §4 层序坑 */
    background-attachment: ...;
    background-size: ...;         /* 值与层数一一对应 */
    /* ④ 全局字体：只换字体族/字重/字距，不动字号 */
    font-family: ...;
}
html[data-theme="dark"] body.skin-<name> { /* ①-③ 深色版，token 独立亮阶 */ }

/* ⑤ 按 §2.1-2.7 清单逐项覆盖：只写 背景/颜色/边框/圆角/字体/阴影/材质 */
body.skin-<name> .header { ... }
/* ...逐元素... */

/* ⑥ 完成自检：python3 scripts/check_skin.py <模板路径> → 0 WARNING */
```

**原版布局锚点参考（严禁改动，脚本会核对）**：

| 元素 | 原版值（改了 = 越界） |
|---|---|
| `.date-label` | `margin-left: -85px; padding: 9px 20px`（胶囊位置/尺寸）|
| `.toolbar` | `background: transparent`（容器透明，禁改实色）|
| `.category-tag` | `padding: 3px 10px` |
| `.subtitle` | `padding: 4px 14px` |
| `.update-time` | `padding: 6px 14px`（**无 font-size**，继承 13px）|
| `.update-stats` | 无 font-size（继承 13px）|
| `.modal-title` | 无 padding、无 border |
| `.toc-link.active` | 无 border-left |
| `.event-card` | `border-left-width: 4px`（原版为 `border-left` 简写）|


### 2.1 全局 token（body.skin-<name> 块内定义）

| token | 用途 |
|---|---|
| --primary / --primary-light / --primary-dark | 强调元素主色（浅/深两套，深色需独立亮阶） |
| --secondary | 次强调（星标/锚点色） |
| --bg / --card-bg | 页面底 / 卡片底色 |
| --text / --text-secondary / --text-tertiary / --text-muted | 四级文字灰阶 |
| --border / --shadow / --glass-bg / --glass-border | 边框/阴影/毛玻璃 |
| 皮肤自用纹理变量（如 --kraft-card-grain/fiber/fold）| 材质纹理（浅/深各一套） |

### 2.2 页面底

- `body` 背景色 + 背景纹理（渐变/噪点/光照层；**浅深纹理策略不同，深色慎用光照层**，见 §4 踩坑）
- `background-attachment`（注意 fixed 与背景蔓延的配合）

### 2.3 Dashboard（header 区）

| 元素 | 覆盖属性 |
|---|---|
| `.header` | 背景（渐变/纯色/纹理）、边框、文字色、圆角、阴影（含 inset 高光）|
| `.header::after` | 底部刻度线颜色 |
| `.header h1` / `.subtitle` | 字体族（可选）、**文字色（浅/深两套）** |
| `.header-controls .control-btn` | 背景（纸色+纹理）、边框、文字色、inset 阴影 |
| `.update-info` / `.update-time` / `.update-stats` | 背景、边框、文字色（防 body 纹理透出）|

### 2.4 Dashboard 内卡片

| 元素 | 覆盖属性 |
|---|---|
| `.bio-card` | 背景（**用 var(--card-bg)，勿写死浅色**）、边框、圆角、纹理 |
| `.bio-text` | 文字色（浅/深）|
| `.bio-badge` / `.bio-badge b` | 背景、边框、文字色（浅/深）|
| `.bio-avatar` / `.bio-figure` / `.bio-fallback` | 边框色（浅/深）|
| `.stat-item` / `.stat-label` / `.stat-value` | 背景（var(--card-bg)）、文字色、等宽字体（可选）|
| `.stats-expand-toggle` | 背景、边框、文字色 |

### 2.5 时间轴主体

| 元素 | 覆盖属性 |
|---|---|
| `.timeline::before` | 竖线颜色/宽度 |
| `.date-label`（含 `.date-group:first-child` 锚点胶囊）| 背景（var(--card-bg)）、文字、边框、圆角、等宽字体；**锚点胶囊独立配色**（浅/深）|
| **`.date-label::before` / `.date-group:first-child .date-label::before`** | 胶囊左侧连线圆点：描边色/背景色（浅/深）|
| `.event-time` | 背景、文字、边框（对比度 ≥4.5:1）|
| **`.event-time::before` / `.event-time::after`** | 时间标签的箭头/连线装饰色 |
| `.event-card` / `.event-card.major` | 背景（var(--card-bg) + 纹理）、圆角；major 的渐变覆盖 |
| **`.event-card::before` / `.event-card:hover::before`** | 左侧节点圆点描边色（浅/深）|
| **`.event-card.disputed` / `.event-card.no-sources`** | 争议/无来源状态：边框、透明度 |
| **`.event-title` / `.event-detail`** | 文字色（确认继承正确，必要时显式覆盖）|
| `.category-tag` | 背景（去大色块：纸底深字，!important 覆盖内联色）、边框 |
| `.star-badge` / `.event-card.star-event` / `.filter-btn .star-text` | 星标金色（全局统一，用户指定保留）|
| `.source-link`（high-quality / standard-quality / video / **knowledge-sourced / official / source-extra**）| 各自背景、文字、左边框色（保留"红=权威/蓝=二级/灰=内置"语义）；hover 态 |

### 2.6 工具栏与悬浮

| 元素 | 覆盖属性 |
|---|---|
| `.search-input` / focus 状态 | 背景、边框、focus 阴影色（防残留经典蓝）；**`::placeholder` 颜色**（原版无规则，皮肤可覆盖，勿留默认浅灰看不清）|
| `.filter-bar` / `.filter-label` / `.filter-divider` | 背景、文字、分隔线色 |
| `.filter-btn`（**普通态 + active 态 + hover**）| 背景、边框、文字色（**普通态最易漏，勿留白底**；原版普通态带 `backdrop-filter` 玻璃——**背景必须写不透明色**，透明底会残留 blur）|
| `.filter-dot` | 类别色点（保留类别色，适配边框/背景）|
| `.search-result-count`（含 .empty / .success 态）| 背景、文字 |
| `.toc` / `.toc-link` / **`.toc-link.active` / `.toc-link:hover`** | 圆角、背景、激活/悬停态（原版 `.toc-link` 带 `backdrop-filter` 玻璃——**背景写不透明色**；`.toc-link.active` 原版带 `!important` 见 §0.1）|
| `.sticky-btns .ctrl-btn`（右上角三个圆钮）| 背景、边框、文字色、阴影（**最易遗漏**）|
| **`.scroll-top`（回顶按钮）/ `.scroll-top:hover`** | 背景、边框、文字色（悬浮控件易漏）|
| **`.reading-progress`（阅读进度条）** | 进度条颜色（默认绿，须适配皮肤色）|
| `.skin-select` | 背景（皮肤色，勿留白底）、边框、文字色 |

### 2.7 弹层与细节

| 元素 | 覆盖属性 |
|---|---|
| `.dispute-popover` 及子元素 **body / note / title / src a** | 背景、文字、链接色（弹层子元素易漏）|
| `.disputed-badge` / `.disputed-tag` / `.dispute-note` | 争议标识背景、文字 |
| `.modal-overlay` / `.modal-content` / **`.modal-title` / `.modal-close`** | 遮罩、面板、标题、关闭钮 |
| `.keyboard-hint` / `kbd` | 提示条背景、文字 |
| `.stat-info-icon` / `.stat-src` / **`.data-stat-item/label/value`** | 统计卡图标与来源细节 |
| `.new-badge`（最新事件标识）| 背景、文字 |
| `.day-bar` / `.day-label` / `.day-count` | 日期条组件（若启用）|
| `.archive-hint a` / `.footer a` | 链接色 |
| `.footer` / `.footer-divider` / `.footer-update` | 页脚背景、分隔线、文字 |
| `.no-results` / `.empty` | 空状态提示 |
| `.update-badge::before` / `.update-time::before` | 更新状态圆点（默认绿色脉冲，适配皮肤色）|
| `.keyboard-hint` | — |

## 3. 开发流程

1. **命名**：按"颜色/材质意象"定中文名 + 英文标识
2. **token 先行**：在 `body.skin-<name>`（浅）与 `html[data-theme="dark"] body.skin-<name>`（深）定义全部 token（照 §2.0 骨架）
3. **按 §2 清单逐项覆盖**：每覆盖一项打勾，**禁止凭感觉跳过**
4. **越界自检**：`python3 scripts/check_skin.py <模板html>` —— **0 WARNING 才算过**（WARNING=布局越界、原版 `!important` 覆盖漏带、**深色块缺失**；INFO=伪元素装饰/线宽/原版 `!important` 未覆盖/玻璃元素未覆盖背景，人工确认）
5. **深浅双测**：每个元素浅色 + 深色各验证一次（切换 data-theme）
6. **像素验证**（见全局 AGENTS.md"拒绝盲猜"）：截图 + 像素分析确认无异常色块/纹理透出/对比度不足，用前后数值对比确认
7. **大数据验证**：用大主题（如 509 事件）页面跑一遍，确认渲染/滚动无异常、无横向溢出；**移动端宽度（375/768px）各跑一遍**——移动端布局由原版 @media 接管，皮肤样式（颜色/材质/阴影）应仍生效
8. 皮肤块注释规范 + 切换下拉加选项 + `setSkin` 已支持多皮肤
9. 全量测试 `python3 tests/run_all_tests.py` 通过

## 4. 踩坑记录（kraft 开发沉淀，新皮肤必读）

| 坑 | 教训 |
|---|---|
| **漏元素** | sticky-btns 圆按钮、filter-btn.active、深色下各元素多次遗漏——按 §2 清单逐项过，不靠记忆 |
| **深色未适配** | 浅色写死 `#C3A078` 等值在深色下变"亮色块"——**写 `var(--card-bg)` 而非写死色**，深色选择器单独覆盖 |
| **光照层在深色下变亮斑** | `feDiffuseLighting` 纹理浅色下效果好，深色下低频明暗斑在深底上成大块亮斑——**深色纹理单独设计，慎用/弱化光照层**（深色只保留颗粒/纤维或纯色+vignette）|
| **html 读不到 body 变量** | `html { background-color: var(--bg) }` 拿不到 body 上定义的 --bg（作用域不同），反而阻止 body 背景蔓延——**别给 html 加背景，靠 body 背景蔓延** |
| **计算样式 ≠ 渲染** | getComputedStyle 显示深色但渲染是亮的（多层叠加）——用截图像素验证（详见全局 AGENTS.md"拒绝盲猜"）|
| **对比度不足** | 深棕字在深棕底上 <2:1（event-time 曾 1.6:1）——小字号文字对比度 ≥4.5:1 |
| **类别标签内联色** | category-tag 背景是 JS 内联注入的类别色，皮肤覆盖需 `!important`，类别识别改由事件卡左边框承担 |
| **多层背景的层序** | body 多层背景**第 1 层在最上**：把签名层（如折痕渐变）放第 1 层，否则会被后置的半透明光晕层压淡到不可见（newsprint 折痕曾 0.30 alpha 仍不可见）|
| **fold/double 边框像素验证** | `border: 3px double` 渲染为"线+缝+线"：逐行采样应看到两条 1px 线夹 1px 缝（newsprint 日期双线 y608/610 纯色、缝 609 纸色）；顶部/底部边框渲染位置可能偏移 1-2px，勿以单点采样断言"缺失" |
| **深色 --secondary 对比度** | 深色强调色用于粗体大字（如日期锚点 700 粗）时 3.0:1 即可（AA large），小字需 4.5:1 |
| **浅色大背景禁用低频纹理层** | fold(0.035)/fiber(0.02)/grain(numOctaves≥3) 的低频分量在**浅色大面积背景**上产生 40-90px 尺度暗块（kraft 深棕底免疫、浅色底敏感）——浅色 body 背景只留高频层（grain octaves 2 + fine），低频层仅限卡片/header 等小面积 |
| **调试时先排除固定控件** | 左上角 `.skin-select`（fixed x12-105）会挡页面顶部左缘——像素分析看到"固定暗块"先 elementFromPoint 确认是否控件本体，勿误判为背景缺陷 |
| **category-tag 曾越界** | kraft/newsprint 曾把 `padding: 3px 10px` 改成 `2px 9px`（1px 级微调）——也是越界，已被 check_skin.py 揪出并恢复；**1px 也是骨** |
| **update-time/stats 字号越界** | newsprint 曾给 update-time/stats 写 `font-size: 12px`（原版继承 13px）——铁律 #4，已被脚本揪出并移除 |
| **阴影分档** | 新拟态 6px/14px 双影只适合大卡；10-40px 元素（节点圆点/圆钮/小标签）必须用 sm 档（3-7px 模糊）否则糊成一团——凸凹变量按 `-lg`/默认/`-sm` 三档定义，inset 同理两档 |
| **对比度先算后写** | 新拟态同色系天然低对比：初稿 7 处不达标（主色 2.51/弱化 2.07/来源 2.8-3.2），全部按实测加深一档后才过 4.5——**同色系皮肤 token 必须先用对比度公式验证再写进模板** |
| **`:active` 瞬态 transform 豁免** | `scale(0.97)` 按压反馈是瞬态物理反馈（松手复原），非布局改动——check_skin.py 对 `:active` 态 transform 归 INFO（物理反馈豁免，SKIN-GUIDE §5 允许）|
| **原版 `!important` 覆盖漏带** | `.toc-link.active` / `.disputed-tag` / `.source-link.*` 原版带 `!important`，皮肤覆盖没带 = 被静默压住（neumorph 曾橙底白字、kraft 曾经典蓝底白字、newsprint 同）——**覆盖必须同带 `!important`**，check_skin.py 已自动检测 |
| **高特异性规则漏写属性** | `.date-group:first-child .date-label` 特异性 (0,3,0) 压过 (0,2,1)——覆盖必须用同级特异性并**写全 background/color/border**（曾只写 color/border 漏 background → 锚点胶囊主色实底 + 深字对比不足）|
| **玻璃残留（backdrop-filter）** | 原版 `.toc-link` / `.filter-btn` / `.control-btn` / `.toc.toc-stuck` 带 `backdrop-filter` blur——皮肤背景写**不透明色**后 blur 自然失效；写 `transparent` 会残留玻璃（kraft/newsprint/neumorph 曾中招；glacier 是玻璃本体语言可保留）——check_skin.py 已 INFO 提示 |
| **深色块缺失** | 皮肤只写浅色、深色下皮肤浅色值（高特异性）会压掉原版深色 → 深色下亮屏——check_skin.py 已 WARNING 检测（深色块缺失）|
| **移动端布局接管** | 原版 `@media (max-width: 768px)` 等块带 `!important` 的布局规则（date-label 位置、event-card padding 等）——**移动端布局由原版接管，皮肤无需处理也不应处理**；皮肤的颜色/材质/阴影在移动端仍生效 |
| **`.toc-stuck` 透明被皮肤压掉** | 原版 `.toc.toc-stuck`（吸底 TOC）要求 `background: transparent`（容器透明），但皮肤覆盖 `.toc` 背景后特异性（0,3,1 > 0,2,0）会让**吸底 TOC 变成实色条**（newsprint/neumorph 曾中招，kraft/glacier 因未覆盖背景而幸免）——皮肤覆盖了 `.toc` 背景的，**必须同时显式还原 `.toc.toc-stuck`**（background: transparent + background-image: none + border: none），吸底内链接胶囊仍保持皮肤样式 |

## 5. 现状

- **皮肤系统已合入正式模板** `templates/index_template.html`（5 皮肤：classic 默认 + glacier/kraft/newsprint/neumorph，含皮肤区注释、`.skin-select` 下拉、`setSkin()` JS）
- 调试模板 `/tmp/dual-template.html` 保留作开发环境（与正式模板同步演进）
- 切换 UI：左上角 `.skin-select` 下拉（◆ 经典蓝 / ❄ 冰蓝 / 📜 牛皮纸 / 📰 旧报纸 / ◐ 新拟态）
- **开发流程**：改皮肤 → 在调试模板验证 → **同步迁移回正式模板**（皮肤块 + select option + setSkin remove 列表三处同步）→ `check_skin.py` 0 WARNING → 全量测试
- neumorph（新拟态）开发记录：**同色系底 + 凸/平/凹三级双影**——凸起（raised 三档：卡片 14px / 浮层 24px / 小元素 5-7px）只给卡片级，凹陷（inset 两档）只给交互与标签，header/toolbar/footer 平；浅色暖灰米白 `#E9E6DF` + 陶土橙 `#8A5A33`（对比度实测后加深），深色 `#2B2824`；类别/来源色降饱和但明度加深保 4.5；尊重 `prefers-reduced-motion`（无动画时皮肤过渡关闭）；布局锚点零改动（date-label -85px / toolbar 透明），check_skin 0 WARNING
- newsprint（旧报纸）开发记录：**拟物纸材质**（fold 褶皱光照/fiber 纤维/grain 颗粒/fine 细噪，kraft 同源技术）+ 直角细墨线世界 + 报头 `border: 3px double` 双线 + 通栏日期行 + **三折折痕**（body 第 1 层渐变：33.33/50/66.66% 竖直 + 50% 水平，**亮脊线 + 两侧暗晕**；浅色高光 0.55 明显、深色 0.12 微妙）；浅色 body 背景**无 fold/fiber**（低频暗块坑，见 §4）；深浅双变体已像素验证（对比度全 ≥5:1，卡片材质各向同性比值 ~0.9）
