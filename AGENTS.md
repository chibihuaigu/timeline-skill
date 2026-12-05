# AGENTS.md — timeline-skill 项目工作准则

## 项目是什么

通用时间轴生成器 AI Skill（Auto 全自动 + Manual 逐步确认双模式）。AI 写 `timeline.json` + `config.json` → `scripts/generate_html.py` 产出单文件 `index.html`。`SKILL.md` 是执行 AI 的唯一手册；本文件是**开发本仓库**的准则。

## 架构与"别乱动"清单

- **`SKILL.md`**：Auto 模式执行手册，**唯一事实源**（所有逻辑规则的单一维护点）
- **`MANUAL-MODE.md`**：只写交互差异（3 个暂停点 + 中途切换）——**禁止复制任何逻辑规则进来**
- **`skills-manual/SKILL.md`**：Manual 指针入口——**必须保持指针形式（含"完整规则"引用行），禁止改写成完整手册**
- **`templates/index_template.html`**：前端模板，执行 AI 不修改；**改它必须重新生成演示页面并 Playwright 实测**（数据占位符契约：`/*__TIMELINE_JSON__*/`、`/*__CONFIG_JSON__*/`，字符串替换注入）
- **`demo/`**：仓库门面（示例页），由 `scripts/build_demos.py` 从 `demo/sources/*.json` 生成；**手改生成的 html 会被 `test_demos.py` 判为过期**，改数据或模板后必须重建。`demo/index.html` 是手写导航页，不受生成器覆盖
- **`references/`、`examples/`、`scripts/`、`tests/`**：全局共享；示例数据里出现的每个 `category` 必须在其对应 config 的 `categories` 中（event → `examples/example-config.json`；person → `examples/person-config.json`；concept → `examples/concept-config.json`，按分支分类）。`demo/sources/` 同理（各 demo 自带 config）

## 关键命令（全部从仓库根目录运行）

```bash
python3 tests/run_all_tests.py                    # 全量测试（秒级；0=全过 / 1=有失败）
python3 -m unittest tests.test_verify -v          # 单文件跑法（test_generate_html / test_push_github / test_manual_mode 同理）
python3 scripts/verify.py <timeline.json> <config.json>   # 数据校验；退出码 0=全过 / 1=错误 / 2=仅警告
python3 scripts/check_links.py <timeline.json>            # 链接体检（可达/反爬/连接失败/疑似失效 + 来源集中度）；1=有疑似失效需人工复核
python3 scripts/generate_html.py <timeline.json> <config.json> -o <index.html>
python3 scripts/build_demos.py                            # 重建 demo/*.html（改模板或 demo 数据后必跑）
```

- 数据校验命令中数据文件参数用**主题文件夹完整路径**（绝对路径最稳妥），不是相对仓库根的裸文件名
- 修改 `scripts/` 或 `templates/` 后必跑全量测试；只改数据/文档时 verify.py 即可
- **链接体检按需手动跑，不进测试套件**（2026-12 决定）：`check_links.py` 依赖外网，受限网络下会常年误报（维基/BBC/Britannica 不可达 ≠ 链接失效），把测试变成"狼来了"。需要时手动执行，或另做定期任务，不阻塞 `run_all_tests.py`

## 双模式维护纪律（防漂移，test_manual_mode.py 自动检查）

1. 所有逻辑规则只在 `SKILL.md` 更新——改规则不动 `MANUAL-MODE.md` 和 `skills-manual/SKILL.md`
2. `MANUAL-MODE.md` 只写交互差异（暂停点/切换规则）——禁止复制逻辑规则
3. `skills-manual/SKILL.md` 必须保持指针形式
4. 新增逻辑规则需要 Manual 配套交互时，才更新 `MANUAL-MODE.md`，且只写"差异"

## 环境事实

- 全局安装（符号链接，改代码立即生效）：`~/.config/opencode/skills/timeline-skill` → 本仓库；`~/.config/opencode/skills/timeline-skill-manual` → 本仓库 `skills-manual/`
- `.gitignore` 已忽略：`.playwright-mcp/`、`.superpowers/`（SDD 工作区）、`docs/superpowers/plans/`（**计划文档不提交**，用户明确要求）；不要 `git add -A` 把这三类带进提交
- 测试权威说明：`tests/README.md`

## 交接（2026-12-05，v1.3.1）

**当前状态**：v1.3.1 补丁已发布（annotated tag）；v1.3.0 在 `f2e3d70`；本地 136 例通过；示例页已部署：
`https://chibihuaigu.github.io/timeline-skill/demo/`（Pages 源 = main 根目录，legacy 构建，README 自动渲染为首页）。

**v1.3.1 内容**：发布流程补丁——`test_release_consistency.py`（版本号 / 测试数 / CI 标签 / 发布清单四项一致性）、CI 步骤名去掉写死测试数、`AGENTS.md` 发布检查清单。无用户可见行为变化。

**v1.3.0 内容**：`sources.viewpoint` / `sources.upstream` 可选字段；质量报告拆成“来源类型 / 视角多样性 / 来源独立性”；verify 增加视角/上游警告；搜索深度改为“质量门槛 + 风险分层 + 搜索账本”。

**第二次 dogfood（2026-12-05）**：中国新能源汽车大事记（14 节点，0 错误 / 0 警告，搜索账本 14/14，10 个 major 均 2 中文 + 1 英文）；产物在 `~/Documents/中国新能源汽车大事记/`，未 commit / 未 push。

**v1.2.0 历史（已完成）**
- C0 设计稿：`docs/superpowers/specs/2026-12-04-faceted-model-design.md`（5 项决策全按推荐）
- C1（verify）+ C2（模板 UI）：`fd00532`
- C3（demo/文档/版本）：`251f313`；tag `v1.2.0`
- 本地 115/115；线上 5 页 200、0 console error；C2 审查的 deferred minors 留在本地 SDD ledger（不入库）
- 后续没有排期中的功能

**暂不排期：网页版 P0（2026-12-05 决定）**

结论：**不做完整 P0**。不是永远没价值，而是当前不是最优投入。

原因：
- 当前用户是已经在电脑上用 AI 工具的人；P0 解决的是“非技术/只有手机”的人群，需求未被验证
- 成本不低：BYOK 两把 Key、引擎 TS 双实现、Key/XSS 安全、Vercel 维护，且都不提升时间线质量
- 手机“看”已由 GitHub Pages 解决；缺的是“手机生成”，没有证据
- C1/C2/C3 刚把手册/verify/模板/demo 对齐，没必要马上复制出第二套引擎

触发条件（任一出现再启动）：
- 5-10 个真实用户明确说“只有手机，想生成”
- 有合作方/付费托管/API 嵌入需求
- 手机端 demo 流量高，但几乎没人安装 Skill

先做更便宜的替代：
- 静态落地页：介绍 + 在线 demo + 一键复制安装命令/提示词，零后端
- 安装说明再傻瓜化
- demo 页加“复制这句话给你的 AI 就能生成”的 CTA

原方案（仅备查，不启动）：`web/` + Vercel；OpenAI 兼容 BYOK；Tavily/Exa/Serper/Brave REST；`generate_html.py`/`verify.py` 移植 TS；Edge Route 代理 CORS/Key；不引 4 家 SDK。

**环境坑（会重复遇到）**
- 推 GitHub 偶发 `Error in the HTTP2 framing layer` 或 75s 超时 → 用 `git -c http.version=HTTP/1.1 push origin main`；不要永久改 `http.version`
- 若 `github.com` 解析到不可达 IP（本次为 `20.247.166.64`）而 `api.github.com` 正常：用 `git -c http.curloptResolve=github.com:443:<可用IP> push`；本次可用 `140.82.114.3` / `140.82.116.3` / `140.82.113.4`，`140.82.112.3` 的 receive-pack 会卡
- README 里指向 demo 的链接**必须写 Pages 绝对地址**：相对路径在 github.com 上打开的是源码视图，用户会以为"没部署"
- 改 `templates/` 或 `demo/sources/` 后必须 `python3 scripts/build_demos.py`，否则 `test_demos.py` 判过期
- `check_links.py` 按需手动跑，不进测试（受限网络会常年误报，决策见上）

**验收口径**：`.venv/bin/python tests/run_all_tests.py` 136 例全过；四份 demo 线上 200 且首屏无控制台错误；`verify.py` 对改动数据 0 错误。

## 发布检查（v1.3.0 起）

1. `.venv/bin/python tests/run_all_tests.py` 全绿（含 `test_release_consistency`）
2. 改模板/demo 数据后跑 `python3 scripts/build_demos.py`
3. `git diff --check` 干净
4. 版本三处一致（`SKILL.md` / `skills-manual/SKILL.md` / `CHANGELOG.md`）——`test_release_consistency` 自动查
5. 测试数三处一致（`tests/README.md` / `INSTALL.md` / `AGENTS.md`）——同上
6. CI 步骤名不带写死测试数——同上
7. 所有 chore 提交完再打 tag；tag 后不再补代码，除非另发补丁

## 协作纪律

- 不主动 git commit/推送，用户确认后才提交；不 amend、不 force-push
- 每次改完自查：无未清理的调试文件/临时产物（演示截图等）
- 数据模型契约（timeline.json 字段、sources level 0/1/2 + viewpoint/upstream、time 三模式格式）以 `SKILL.md` 与 `examples/` 为准，改动必须同步手册、示例、verify.py 三方一致
