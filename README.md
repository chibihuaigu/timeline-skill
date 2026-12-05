# timeline-skill

[![tests](https://github.com/chibihuaigu/timeline-skill/actions/workflows/test.yml/badge.svg)](https://github.com/chibihuaigu/timeline-skill/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![version](https://img.shields.io/github/v/tag/chibihuaigu/timeline-skill?label=version)](https://github.com/chibihuaigu/timeline-skill/tags)

通用时间轴生成器 AI Skill：任何主题（事件/人物/概念）一键生成里程碑时间轴，本地单文件 HTML，可分享可更新。

## 30 秒安装（把这句话发给你的 AI）

复制下面这段（点代码块右上角的复制图标），直接发给你的 AI：

```text
请把 https://github.com/chibihuaigu/timeline-skill 安装到你的 skills 目录
（方法见仓库里的 INSTALL.md），文件夹名保持 timeline-skill，装好后告诉我怎么用。
```

适用于能读写本地文件、能联网的 AI 助手（Claude Code、OpenCode 等）；网页版对话没有文件权限，请按 [INSTALL.md](INSTALL.md) 手动安装。

## 在线示例

不想装也能先看效果：[**在线示例**](https://chibihuaigu.github.io/timeline-skill/demo/)（GitHub Pages 托管，手机也能看；本地则双击 `demo/index.html`）。

| 模式 | 示例 | 看点 |
|---|---|---|
| 事件 | [中国航天大事记](https://chibihuaigu.github.io/timeline-skill/demo/spaceflight.html) | 14 个节点，来源以新华社/国家航天局/人民日报为主 |
| 人物 | [钱学森](https://chibihuaigu.github.io/timeline-skill/demo/person.html) | 按人生阶段分组，含一条「有争议」节点的双方口径 |
| 概念 | [相对论](https://chibihuaigu.github.io/timeline-skill/demo/relativity.html) | 1887-2019，狭义与广义两条线各含验证节点 |
| 热点 | [正太扭腰](https://chibihuaigu.github.io/timeline-skill/demo/meme.html) | 彩蛋：一个网络梗从起源到沉淀的完整生命周期 |

> 注：以上是 **GitHub Pages 的线上预览地址**。仓库里的 `demo/*.html` 点开只能看到源码 —— 这是 GitHub 对 `.html` 文件的默认行为，不是文件坏了。

示例页由引擎直接生成，改模板或示例数据后运行 `python3 scripts/build_demos.py` 重建；
`tests/test_demos.py` 会检查 demo 是否过期（防馊）。

## 功能特性

- **三模式**：事件（新闻/冲突/大事记）、人物（生平）、概念（技术/学科发展史）
- **深度搜索**：全景预研 + 按风险分层的节点核验（质量门槛优先）+ 完整性自检，宁可多列后筛
- **双模式交互**：Auto 全自动（默认）/ Manual 逐步确认（3 个暂停点）
- **信源纪律**：来源分级（一级权威/二级参考）、来源视角/上游独立性、官方一手优先、敏感数字多口径标注、争议事件双方口径
- **防编造**：无来源不写、URL 必须真实搜索所得、判死需多证据
- **链接体检**：`scripts/check_links.py` 把链接分成「可达 / 反爬限流 / 连接失败 / 疑似失效」并自动跑对照组；**未实测不等于失效**，不会被误删，同时输出来源集中度（同一 URL 被多少条事件复用）
- **单文件成品**：`index.html` 数据全内嵌，双击即看、单文件可分享、可持续更新
- **多标签/facet 筛选**：主分类 1 个 + 标签 0-N 个；按 facet 分组筛选，同 facet OR、跨 facet AND；旧数据自动兼容
- **主题概览**：时间轴顶部"先见森林"——AI 生成 3-6 条阶段/主线条目（label + 一句话），陌生人扫一眼即知主题全貌；简介卡支持分段
- **5 套皮肤**：经典蓝 / 冰蓝 / 牛皮纸 / 旧报纸 / 新拟态，一键切换，深浅双主题
- **安全与质量**：全量 HTML 转义（防注入）、质量报告（信源分级/覆盖率/分支覆盖/facet 分布/视角多样性/来源独立性/未实测链接）、自动化测试（含浏览器冒烟回归）
- **临时预览**：生成后一键上传免登录平台，拿到"点击即看"的 24 小时分享链接（含国内/国际双平台与到期时间标注）

## 快速开始

1. 安装：用上面的「30 秒安装」让 AI 自己装，或按 [INSTALL.md](INSTALL.md) 手动放置文件夹
2. 对 AI 说"**建一个XX时间线**"（Auto）或"**带确认的XX时间线**"（Manual）
3. 在聊天工作目录拿到主题文件夹，双击 `index.html` 查看

## 双模式

| 模式 | 触发词 | 行为 |
|---|---|---|
| Auto（默认） | "建XX时间线" / "生成XX年表" / "做XX大事记" / "人物生平时间轴" / "概念发展史" / "更新XX时间线" / "续更XX" | 全自动执行，最终交付质量报告供审阅，不满意可随时要求调整 |
| Manual（逐步确认） | "带确认的XX时间线" / "XX（每步确认）" / "谨慎模式建XX" | 规则与 Auto 完全一致，但在制作单/节点清单/最终交付 3 个节点停下等确认 |

## 文档地图

| 文档 | 用途 |
|---|---|
| `SKILL.md` | 执行 AI 的唯一手册（所有逻辑规则的单一事实源） |
| `MANUAL-MODE.md` | Manual 模式的交互差异说明 |
| `INSTALL.md` | 安装、使用、常见问题 |
| `CHANGELOG.md` | 版本更新日志（v1.1 起） |
| `tests/README.md` | 测试运行与用例说明 |
| `SKIN-GUIDE.md` | 皮肤系统开发规范（开发者向） |
| `docs/superpowers/specs/` | 设计文档（历史快照，执行以 SKILL.md 为准） |
