# -*- coding: utf-8 -*-
"""build_demos.py — 用示例数据重建 demo/*.html（仓库演示页）

用法: python3 scripts/build_demos.py

约定：demo/sources/<name>.json + <name>-config.json → demo/<name>.html
新增示例只需在 DEMOS 里加一行，并把数据放进 demo/sources/。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_html import generate_html  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = os.path.join(ROOT, 'demo', 'sources')
TEMPLATE = os.path.join(ROOT, 'templates', 'index_template.html')

# (输出名, 数据文件, 配置文件)
DEMOS = [
    ('spaceflight', 'spaceflight.json', 'spaceflight-config.json'),
    ('person', 'person.json', 'person-config.json'),
    ('relativity', 'relativity.json', 'relativity-config.json'),
    ('meme', 'meme.json', 'meme-config.json'),
]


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
    return results


def main():
    for r in build_all():
        print(f"生成完成: demo/{r['name']}.html（{r['groups']} 组 / {r['events']} 条事件）")


if __name__ == '__main__':
    main()
