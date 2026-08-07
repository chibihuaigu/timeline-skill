# -*- coding: utf-8 -*-
"""verify.py — 质量验证：结构/来源/星标/日期/URL/stats/disputed

用法: python3 scripts/verify.py <timeline.json> <config.json>
退出码: 0=全过 / 1=有ERROR / 2=仅WARN
"""
import argparse
import json
import re
import sys
from urllib.parse import urlparse

DATE_RE = re.compile(r'^(\d{3,4})年(\d{1,2})月(\d{1,2})日$')
YEAR_RE = re.compile(r'(\d{3,4})')
VALID_LEVELS = (0, 1, 2)


def _date_key(label):
    m = DATE_RE.match(label)
    return tuple(int(x) for x in m.groups()) if m else None


def _extract_year(label):
    m = YEAR_RE.search(label)
    return int(m.group(1)) if m else None


def verify(timeline, config):
    errors, warnings = [], []
    mode = timeline.get('mode', 'event')
    order = config.get('order') or ('desc' if mode == 'event' else 'asc')
    if order not in ('asc', 'desc'):
        warnings.append(f'config.order 非法值: "{order}"（应为 asc/desc，已按缺省方向处理）')
        order = 'desc' if mode == 'event' else 'asc'
    categories = config.get('categories', {})

    # 1. 必填字段
    for field in ('version', 'mode', 'topic', 'groups'):
        if field not in timeline:
            errors.append(f'timeline.json 缺少 {field}')
    if 'title' not in timeline.get('topic', {}):
        errors.append('topic 缺少 title')
    intro = timeline.get('topic', {}).get('intro')
    if intro is not None and (not isinstance(intro, str) or not intro.strip()):
        errors.append('topic.intro 若存在必须为非空字符串')
    image = timeline.get('topic', {}).get('image')
    if image:
        host = urlparse(image).hostname
        if not str(image).startswith('http') or not host or '.' not in host:
            errors.append(f'topic.image URL 格式非法: {image}')
    overview = timeline.get('topic', {}).get('overview')
    if overview is not None:
        if not isinstance(overview, list) or not overview:
            errors.append('topic.overview 必须是数组且非空')
        else:
            for i, item in enumerate(overview):
                if not isinstance(item, dict) or not isinstance(item.get('label'), str) or not item.get('label').strip() \
                        or not isinstance(item.get('text'), str) or not item.get('text').strip():
                    errors.append(f'topic.overview[{i}] 每项必须含非空 label 与 text 字符串')
            if len(overview) > 8:
                warnings.append(f'topic.overview 条目过多（{len(overview)} 条，建议 3-6 条）')
    rep = timeline.get('topic', {}).get('representative')
    if rep is not None:
        if not isinstance(rep, dict):
            errors.append('topic.representative 必须是对象')
        else:
            if not isinstance(rep.get('label'), str) or not rep.get('label').strip():
                errors.append('topic.representative 缺非空 label')
            url = rep.get('url')
            if not isinstance(url, str) or not url.startswith('http'):
                errors.append(f'topic.representative.url 格式非法: {url}')
            else:
                host = urlparse(url).hostname
                if not host or '.' not in host:
                    errors.append(f'topic.representative.url 格式非法: {url}')
            if rep.get('type') not in ('video', 'music'):
                errors.append(f'topic.representative.type 必须为 video 或 music: {rep.get("type")}')
            if rep.get('login') not in ('free', 'required'):
                errors.append(f'topic.representative.login 必须为 free 或 required: {rep.get("login")}')
            if 'remote' in rep and not isinstance(rep.get('remote'), bool):
                errors.append('topic.representative.remote 必须为布尔值')
    if not timeline.get('groups'):
        errors.append('groups 为空')

    # 2. 分组与事件结构 + 日期 + 星标 + disputed + URL
    parsed_dates = []
    for g in timeline.get('groups', []):
        label = g.get('label', '')
        if mode == 'event':
            key = _date_key(label)
            if not key:
                errors.append(f'事件模式分组 label 格式错误: "{label}"（须为 YYYY年M月D日）')
            else:
                parsed_dates.append(key)
        else:
            y = _extract_year(label)
            if y:
                parsed_dates.append((y,))
        for ev in g.get('events', []):
            for field in ('time', 'category', 'title', 'content'):
                if not ev.get(field):
                    errors.append(f'事件缺少 {field}: {ev.get("title", "?")[:30]}')
            if ev.get('category') not in categories:
                errors.append(f'类别不在 config 中: {ev.get("category")}')
            if not isinstance(ev.get('major'), bool):
                warnings.append(f'major 不是布尔值: {ev.get("title", "?")[:30]}')
            if 'star' in ev and not isinstance(ev['star'], bool):
                warnings.append(f'star 不是布尔值: {ev.get("title", "?")[:30]}')
            sources = ev.get('sources', [])
            if not sources:
                errors.append(f'事件无来源: {ev.get("title", "?")[:30]}')
            for s in sources:
                if s.get('level') not in VALID_LEVELS:
                    errors.append(f'来源等级非法({s.get("level")}): {s.get("name", "?")}')
                if s.get('level', 0) > 0 and not s.get('url'):
                    errors.append(f'非知识来源缺少 URL: {s.get("name", "?")}')
                if s.get('url'):
                    host = urlparse(s['url']).hostname
                    if not s['url'].startswith('http') or not host or '.' not in host:
                        errors.append(f'URL 格式非法: {s["url"]}')

            if ev.get('disputed') and len(sources) < 2:
                errors.append(f'争议事件来源 <2: {ev.get("title", "?")[:30]}')
            if ev.get('disputed'):
                content = ev.get('content', '')
                if not any(w in content for w in ('称', '回应', '否认', '声称', '质疑', '反驳', '双方', '口径', '各执', '未回应', '说法不一')):
                    warnings.append(f'争议事件 content 未呈现双方口径（缺"称/回应/否认/双方"等信号词）: {ev.get("title", "?")[:30]}')
            if mode == 'event' and '[日期核验' not in ev.get('content', ''):
                warnings.append(f'事件模式 content 缺 [日期核验] 标注: {ev.get("title", "?")[:30]}')

            # 人物/概念模式：time 必须带年份（弱校验，WARN 级；年份可为 3-4 位，如公元 701 年）
            if mode != 'event' and ev.get('time') and not re.match(r'^\d{3,4}', str(ev.get('time'))):
                warnings.append(f'人物/概念模式 time 缺年份: "{ev.get("time")}"（{ev.get("title", "?")[:30]}）')

    # 3. 顺序检查（事件模式：按 order；人物/概念：年份弱校验）
    if mode == 'event':
        if len(parsed_dates) > 1:
            sorted_dates = sorted(parsed_dates, reverse=(order == 'desc'))
            if parsed_dates != sorted_dates:
                warnings.append('分组顺序与 config.order 不符（已按缺省/配置方向检查）')
    else:
        if len(parsed_dates) > 1 and all(y is not None for y in parsed_dates):
            years = [y[0] for y in parsed_dates]
            if years != sorted(years):
                warnings.append('人物/概念模式分组年份非升序（弱校验）')

    # 4. stats 出处
    for s in timeline.get('stats', []):
        if not s.get('value'):
            errors.append(f'stats 缺 value: {s.get("key", "?")}')
        if not s.get('sources') and not s.get('note'):
            errors.append(f'stats 缺出处（sources 或 note）: {s.get("key", "?")}')
        # note 伪争议弱校验：正常渲染卡（lastUpdated 是模板保留字不渲染，其 note 仅作出处兜底）
        # 真口径 note 应含分歧信号词（不同来源数字/表述差异）；纯说明性 note 会让页面误标 ⚠️
        note = s.get('note') or ''
        if note and s.get('key') != 'lastUpdated':
            dispute_signals = ['称', '声称', '表示', '官方', '自称', '报道', '口径', '两种', '版本', '主张', '回应', '否认', '另有', '联合国', '卫生部', '政府', 'HRANA', 'IDF']
            if not any(sig in note for sig in dispute_signals):
                warnings.append(f'stats note 疑似普通说明（无口径分歧信号词，页面会误标 ⚠️）: {s.get("label", s.get("key", "?"))[:30]}')

    return {'errors': errors, 'warnings': warnings}


def main():
    parser = argparse.ArgumentParser(description='时间轴数据质量验证')
    parser.add_argument('timeline')
    parser.add_argument('config')
    args = parser.parse_args()
    with open(args.timeline, encoding='utf-8') as f:
        timeline = json.load(f)
    with open(args.config, encoding='utf-8') as f:
        config = json.load(f)
    r = verify(timeline, config)
    for e in r['errors']:
        print(f'  [错误] {e}')
    for w in r['warnings']:
        print(f'  [警告] {w}')
    print('=' * 40)
    if r['errors']:
        print(f'验证失败: {len(r["errors"])} 错误 / {len(r["warnings"])} 警告')
        sys.exit(1)
    if r['warnings']:
        print(f'验证通过（{len(r["warnings"])} 警告）')
        sys.exit(2)
    print('验证通过')


if __name__ == '__main__':
    main()
