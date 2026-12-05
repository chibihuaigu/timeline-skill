# tests/ — 测试说明（唯一权威）

## 命令

在 skill 根目录执行：

```bash
python3 tests/run_all_tests.py                    # 数据层测试（无需任何第三方库）
.venv/bin/python tests/run_all_tests.py          # 全部测试（含浏览器冒烟，需 venv）
```

**浏览器冒烟测试**（`test_browser_smoke.py`）依赖 playwright 库——**缺失时自动跳过**（不报错、不影响其他测试）。全局 python3 跑会显示"跳过 30"属正常。

## 退出码

| 退出码 | 含义 |
|---|---|
| 0 | 全部通过 |
| 1 | 存在失败/错误，**必须修复后重跑** |

## 覆盖范围（当前 136 个用例）

| 文件 | 覆盖 | 用例数 |
|---|---|---|
| `test_helpers.py` | 夹具加载帮助函数 | 1 |
| `test_generate_html.py` | 数据注入、`</script>` 转义、排序方向、order 缺省 | 4 |
| `test_verify.py` | 结构/来源等级/日期格式/类别/stats 出处/disputed 来源数/顺序检查/知识来源/3 位年份/争议分类警告/tags·facets·coverage/viewpoint·upstream/视角集中 | 66 |
| `test_push_github.py` | GitHub API 推送（mock，不真连网）：URL 构造、成功、重试、带 sha、token 缺失 | 6 |
| `test_preview_upload.py` | 临时预览上传（mock）：请求构造、重试、verify_link 特征标记、到期时间回退 | 4 |
| `test_manual_mode.py` | 双模式防漂移：Manual 入口指针形式、差异文件含 3 暂停点、差异文件不含逻辑规则、版本号一致 | 4 |
| `test_browser_smoke.py` | **浏览器冒烟（Playwright）**：页面渲染、XSS 转义、modal 可见性、筛选栏吸顶时机、吸底 TOC 透明、皮肤切换、分享图标、footer 按钮不被遮挡、争议筛选、标签 chip、facet 面板、OR/AND、搜索组合、移动端、搜索高亮安全、面板遮挡/短视口 | 30 |
| `test_demos.py` | demo 防馊：文件存在、与当前模板逐字一致、demo/index 与源数据一致、示例数据过 verify（0 错误 0 警告） | 4 |
| `test_check_links.py` | 链接体检分类（2xx/403/404/超时）、URL 提取与去重计数、疑似失效换 UA 复核、中文 URL 编码 | 11 |
| `test_demo_index.py` | demo 导航页离线检查：本地链接存在、每份 demo 都有入口 | 2 |
| `test_release_consistency.py` | 发布一致性：版本号、测试数、CI 标签、发布清单 | 4 |

## 浏览器冒烟测试（test_browser_smoke.py）

覆盖模板 JS 行为——历史教训的回归防线（XSS 注入、弹窗透明 bug、吸顶提前、吸底 TOC 不透明、footer 被遮挡都是它该拦截的）。

```bash
# 一次性准备（项目虚拟环境，勿装全局）
python3 -m venv .venv
.venv/bin/pip install playwright           # 网络慢可加 -i https://mirrors.aliyun.com/pypi/simple/
.venv/bin/playwright install chromium      # 下载浏览器（约 180MB，可后台跑）
```

- 浏览器版本未下载完成时，测试自动 fallback 到本机已有的任意 chromium（跨版本可用）
- 最终使用者**不需要**安装任何东西（Skill 的 AI 内置浏览器能力；本测试只服务于仓库开发）

## 何时跑

| 场景 | 动作 |
|---|---|
| 修改 scripts/ 或 templates/ 之后 | 必跑，exit=1 必须修复 |
| 每次端到端生成后 | 顺手跑一遍（秒级） |
| 发布（上传 GitHub）前 | 必跑（venv 全量） |
| 怀疑测试本身失效 | 用 `python3 -m unittest tests.test_verify -v` 等逐个核对 |

## 常用单文件跑法

```bash
python3 -m unittest tests.test_verify -v          # 只看验证器测试
python3 -m unittest tests.test_generate_html -v
python3 -m unittest tests.test_push_github -v
.venv/bin/python -m unittest tests.test_browser_smoke -v   # 只看浏览器冒烟
```
