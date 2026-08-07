# tests/ — 测试说明（唯一权威）

## 命令

在 skill 根目录执行：

```bash
python3 tests/run_all_tests.py
```

## 退出码

| 退出码 | 含义 |
|---|---|
| 0 | 全部通过 |
| 1 | 存在失败/错误，**必须修复后重跑** |

## 覆盖范围（当前 26 个用例）

| 文件 | 覆盖 | 用例数 |
|---|---|---|
| `test_helpers.py` | 夹具加载帮助函数 | 1 |
| `test_generate_html.py` | 数据注入、`</script>` 转义、排序方向、order 缺省 | 4 |
| `test_verify.py` | 结构/来源等级/日期格式/类别/stats 出处/disputed 来源数/顺序检查/知识来源/3 位年份 | 13 |
| `test_push_github.py` | GitHub API 推送（mock，不真连网）：URL 构造、成功、重试、带 sha | 5 |
| `test_manual_mode.py` | 双模式防漂移：Manual 入口指针形式、差异文件含 3 暂停点、差异文件不含逻辑规则 | 3 |

## 何时跑

| 场景 | 动作 |
|---|---|
| 修改 scripts/ 或 templates/ 之后 | 必跑，exit=1 必须修复 |
| 每次端到端生成后 | 顺手跑一遍（秒级） |
| 发布（上传 GitHub）前 | 必跑 |
| 怀疑测试本身失效 | 用 `python3 -m unittest tests.test_verify -v` 等逐个核对 |

## 常用单文件跑法

```bash
python3 -m unittest tests.test_verify -v      # 只看验证器测试
python3 -m unittest tests.test_generate_html -v
python3 -m unittest tests.test_push_github -v
```
