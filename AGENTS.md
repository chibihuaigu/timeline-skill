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
python3 tests/run_all_tests.py                    # 全量测试（65 用例，秒级；0=全过 / 1=有失败）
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

## 协作纪律

- 不主动 git commit/推送，用户确认后才提交；不 amend、不 force-push
- 每次改完自查：无未清理的调试文件/临时产物（演示截图等）
- 数据模型契约（timeline.json 字段、sources level 0/1/2、time 三模式格式）以 `SKILL.md` 与 `examples/` 为准，改动必须同步手册、示例、verify.py 三方一致
