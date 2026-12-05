# -*- coding: utf-8 -*-
"""build_demos.py — 用示例数据重建 demo/*.html（仓库演示页）

用法: python3 scripts/build_demos.py

约定：demo/sources/<name>.json + <name>-config.json → demo/<name>.html
      demo/index.json（手写文案）+ 各源数据 → demo/index.html（计数/顺序派生）
新增示例只需在 DEMOS 里加一行，并把数据放进 demo/sources/。
"""
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_html import generate_html, resolve_order  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = os.path.join(ROOT, 'demo', 'sources')
TEMPLATE = os.path.join(ROOT, 'templates', 'index_template.html')
INDEX_META = os.path.join(ROOT, 'demo', 'index.json')

# (输出名, 数据文件, 配置文件)
DEMOS = [
    ('spaceflight', 'spaceflight.json', 'spaceflight-config.json'),
    ('person', 'person.json', 'person-config.json'),
    ('relativity', 'relativity.json', 'relativity-config.json'),
    ('meme', 'meme.json', 'meme-config.json'),
]

INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__TITLE__</title>
<link rel="icon" href="data:,">
<style>
  :root {
    --primary: #1e3a5f;
    --primary-light: #2c5282;
    --bg: #f6f7f9;
    --card: #ffffff;
    --text: #2d3748;
    --muted: #718096;
    --border: #e2e8f0;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif;
    background: var(--bg); color: var(--text); line-height: 1.7;
    padding: 32px 16px 64px;
  }
  .wrap { max-width: 780px; margin: 0 auto; }
  header {
    background: linear-gradient(135deg, #16294a 0%, var(--primary) 55%, var(--primary-light) 100%);
    color: #fff; border-radius: 16px; padding: 34px 28px; margin-bottom: 24px;
    box-shadow: 0 8px 30px rgba(30, 58, 95, .28);
  }
  header h1 { font-size: 25px; letter-spacing: .5px; margin-bottom: 8px; }
  header p { font-size: 14px; opacity: .88; }
  .grid { display: flex; flex-direction: column; gap: 14px; }
  a.card {
    display: block; text-decoration: none; color: inherit;
    background: var(--card); border: 1px solid var(--border); border-radius: 14px;
    padding: 18px 20px; transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease;
  }
  a.card:hover { transform: translateY(-2px); box-shadow: 0 8px 24px rgba(30,58,95,.12); border-color: #c9d6e4; }
  .tag {
    display: inline-block; font-size: 11px; font-weight: 700; letter-spacing: .4px;
    color: #fff; background: var(--primary); border-radius: 10px; padding: 2px 9px;
    margin-bottom: 8px;
  }
  .tag-alt { background: #8a6d3b; }
  .card h2 { font-size: 17px; margin-bottom: 6px; }
  .card p { font-size: 13.5px; color: var(--muted); }
  .meta { font-size: 12px; color: #a0aec0; margin-top: 8px; }
  footer { margin-top: 26px; font-size: 12px; color: var(--muted); text-align: center; }
  footer a { color: var(--primary-light); }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>__TITLE__</h1>
    <p>__INTRO__</p>
  </header>

  <div class="grid">
__CARDS__
  </div>

  <footer>
    __FOOTER__
  </footer>
</div>
</body>
</html>
"""


def _load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def build_index(output_dir=os.path.join(ROOT, 'demo')):
    """Build demo/index.html from index.json copy + source-derived counts/order."""
    meta = _load_json(INDEX_META)
    cards = []
    for card in meta.get('cards', []):
        timeline = _load_json(os.path.join(SOURCES, card['data']))
        config = _load_json(os.path.join(SOURCES, card['config']))
        groups = timeline.get('groups', [])
        event_count = sum(len(g.get('events', [])) for g in groups)
        order = resolve_order(config, timeline.get('mode', 'event'))
        direction = '最新在前' if order == 'desc' else '从前往后'
        tag_class = 'tag tag-alt' if card.get('tag_alt') else 'tag'
        cards.append(
            '    <a class="card" href="{file}">\n'
            '      <span class="{tag_class}">{tag}</span>\n'
            '      <h2>{title}</h2>\n'
            '      <p>{description}</p>\n'
            '      <div class="meta">{groups} 组 / {events} 条事件 · {direction}</div>\n'
            '    </a>'.format(
                file=html.escape(card['file'], quote=True),
                tag_class=tag_class,
                tag=html.escape(card['tag']),
                title=html.escape(card['title']),
                description=html.escape(card['description']),
                groups=len(groups),
                events=event_count,
                direction=direction,
            )
        )

    page = (INDEX_TEMPLATE
            .replace('__TITLE__', html.escape(meta['title']))
            .replace('__INTRO__', html.escape(meta['intro']))
            .replace('__CARDS__', '\n'.join(cards))
            .replace('__FOOTER__', meta['footer']))
    out = os.path.join(output_dir, 'index.html')
    os.makedirs(output_dir, exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(page)
    return out


def build_all(output_dir=os.path.join(ROOT, 'demo')):
    results = []
    for name, data_file, config_file in DEMOS:
        out = os.path.join(output_dir, f'{name}.html')
        r = generate_html(
            os.path.join(SOURCES, data_file),
            os.path.join(SOURCES, config_file),
            TEMPLATE,
            out,
        )
        results.append({'name': name, 'output': out, 'groups': r['groups'], 'events': r['events']})
    build_index(output_dir)
    return results


def main():
    for r in build_all():
        print(f"生成完成: demo/{r['name']}.html（{r['groups']} 组 / {r['events']} 条事件）")
    print("生成完成: demo/index.html（计数/顺序由源数据派生）")


if __name__ == '__main__':
    main()
