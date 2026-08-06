# -*- coding: utf-8 -*-
"""generate_html.py — timeline.json + config.json → 单文件 index.html

用法: python3 scripts/generate_html.py <timeline.json> <config.json> [-o index.html] [--template 模板路径]
"""
import argparse
import json
import re
import sys

PLACEHOLDER_DATA = '/*__TIMELINE_JSON__*/'
PLACEHOLDER_CONFIG = '/*__CONFIG_JSON__*/'


def resolve_order(config, mode):
    """缺省排序：event=desc（最新在前）；person/concept=asc（从前往后）。"""
    if config.get('order'):
        return config['order']
    return 'desc' if mode == 'event' else 'asc'


def _date_key(label):
    """把 'YYYY年M月D日' 转成可排序元组；解析失败返回 None。"""
    m = re.match(r'^(\d{4})年(\d{1,2})月(\d{1,2})日$', label)
    if not m:
        return None
    return tuple(int(x) for x in m.groups())


def _sort_groups(groups, order, mode):
    if mode != 'event':
        # 人物/概念模式：保持 AI 书写的顺序（弱校验，不做重排）
        return groups
    keyed = [g for g in groups if _date_key(g.get('label', ''))]
    keyless = [g for g in groups if not _date_key(g.get('label', ''))]
    keyed.sort(key=lambda g: _date_key(g['label']), reverse=(order == 'desc'))
    return keyed + keyless


def generate_html(timeline_path, config_path, template_path, output_path):
    with open(timeline_path, encoding='utf-8') as f:
        timeline = json.load(f)
    with open(config_path, encoding='utf-8') as f:
        config = json.load(f)
    with open(template_path, encoding='utf-8') as f:
        template = f.read()

    mode = timeline.get('mode', 'event')
    order = resolve_order(config, mode)
    groups = _sort_groups(timeline.get('groups', []), order, mode)
    timeline['groups'] = groups

    data_json = json.dumps(timeline, ensure_ascii=False)
    config_json = json.dumps(config, ensure_ascii=False)
    # 防 </script> 破坏页面（HTML 转义）
    data_json = data_json.replace('</', '<\\/')
    config_json = config_json.replace('</', '<\\/')

    if PLACEHOLDER_DATA not in template or PLACEHOLDER_CONFIG not in template:
        sys.stderr.write('错误: 模板缺少数据占位符\n')
        sys.exit(1)

    html = template.replace(PLACEHOLDER_DATA, data_json).replace(PLACEHOLDER_CONFIG, config_json)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)

    total_events = sum(len(g.get('events', [])) for g in groups)
    return {'output': output_path, 'events': total_events, 'groups': len(groups)}


def main():
    parser = argparse.ArgumentParser(description='生成单文件时间轴 HTML')
    parser.add_argument('timeline')
    parser.add_argument('config')
    parser.add_argument('-o', '--output', default='index.html')
    parser.add_argument('--template', default='templates/index_template.html')
    args = parser.parse_args()
    result = generate_html(args.timeline, args.config, args.template, args.output)
    print(f"生成完成: {result['output']}（{result['groups']} 组 / {result['events']} 条事件）")


if __name__ == '__main__':
    main()
