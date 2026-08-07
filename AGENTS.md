# AGENTS.md — timeline-skill 项目工作准则

## 项目架构

- **`SKILL.md`**：Auto 模式执行手册（**唯一事实源**，所有逻辑规则的单一维护点）
- **`MANUAL-MODE.md`**：Manual 模式差异说明（只写交互差异：3 个暂停点 + 中途切换）
- **`skills-manual/SKILL.md`**：Manual 模式指针入口（引用主手册，禁止改写成完整手册）
- **`scripts/`**：引擎（generate_html.py / verify.py / push_github.py，两模式共用）
- **`templates/`**、**`references/`**、**`examples/`**、**`tests/`**：全局共享
- 安装：`~/.config/opencode/skills/timeline-skill` → 主仓库（Auto）；`timeline-skill-manual` → `skills-manual` 目录（Manual 入口）

## 双模式维护纪律（防止模式漂移）

1. **所有逻辑规则只在 `SKILL.md` 更新**（单一事实源）——改规则时不要动 `MANUAL-MODE.md` 和 `skills-manual/SKILL.md`
2. **`MANUAL-MODE.md` 只允许写交互差异**（暂停点/切换规则/适用场景）——禁止复制或改写任何逻辑规则内容
3. **`skills-manual/SKILL.md` 必须保持指针形式**（含"完整规则 ="引用行）——禁止改写成完整手册
4. 改 `SKILL.md` 后跑 `python3 tests/run_all_tests.py`，`test_manual_mode.py` 会自动检查上述三条纪律是否被违反
5. 新增/修改逻辑规则时，如果 Manual 模式需要配套的交互说明（如新增步骤需要暂停点），才更新 `MANUAL-MODE.md`，且只写"差异"

## 测试

- 全量：`python3 tests/run_all_tests.py`（退出码 0=全过 / 1=有失败）
- 权威说明：`tests/README.md`

## 协作纪律

- 不主动 git commit/推送，用户确认后才提交
- 修改 `templates/index_template.html` 后必须重新生成演示页面并实测
