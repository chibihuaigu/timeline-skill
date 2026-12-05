# -*- coding: utf-8 -*-
"""verify.py — 质量验证：结构/来源/星标/日期/URL/stats/disputed

用法: python3 scripts/verify.py <timeline.json> <config.json>
退出码: 0=全过 / 1=有ERROR / 2=仅WARN
"""
import argparse
import json
import re
import sys
from collections import Counter
from urllib.parse import urlparse

DATE_RE = re.compile(r'^(\d{3,4})年(\d{1,2})月(\d{1,2})日$')
YEAR_RE = re.compile(r'(\d{3,4})')
VALID_LEVELS = (0, 1, 2)
VALID_VIEWPOINTS = ('official', 'independent', 'international', 'party_a', 'party_b', 'neutral')
VIEWPOINT_LABELS = {
    'official': '官方',
    'independent': '独立',
    'international': '国际',
    'party_a': '甲方',
    'party_b': '乙方',
    'neutral': '中立',
}


def _date_key(label):
    m = DATE_RE.match(label)
    return tuple(int(x) for x in m.groups()) if m else None


def _extract_year(label):
    m = YEAR_RE.search(label)
    return int(m.group(1)) if m else None


def _facet_index(config):
    """Return (value_to_facet, valid_facets, errors). Missing/empty facets -> empty."""
    facets = config.get('facets')
    if facets is None:
        return {}, [], []
    if not isinstance(facets, list):
        return {}, [], ['config.facets 必须是数组']
    if not facets:
        return {}, [], []
    value_to_facet = {}
    valid_facets = []
    errors = []
    for i, facet in enumerate(facets):
        if not isinstance(facet, dict):
            errors.append(f'config.facets[{i}] 必须是对象')
            continue
        name = facet.get('name')
        values = facet.get('values')
        if not isinstance(name, str) or not name.strip():
            errors.append(f'config.facets[{i}] 缺非空 name')
            continue
        if not isinstance(values, list) or not values:
            errors.append(f'config.facets[{i}] 缺非空 values 数组')
            continue
        valid_values = []
        facet_ok = True
        for value in values:
            if not isinstance(value, str) or not value.strip():
                errors.append(f'config.facets[{i}].values 含空值/非字符串')
                facet_ok = False
                continue
            if value in value_to_facet:
                errors.append(f'facet 值重复（必须全局唯一）: {value}')
            value_to_facet[value] = name
            valid_values.append(value)
        if facet_ok:
            valid_facets.append({**facet, 'values': valid_values})
    for value in value_to_facet:
        if value in config.get('categories', {}):
            errors.append(f'主分类值不能同时作为 facet 值: {value}')
    return value_to_facet, valid_facets, errors


def _validate_coverage(coverage):
    if coverage is None:
        return []
    if not isinstance(coverage, dict):
        return ['coverage 必须是对象']
    errors = []
    branches = coverage.get('branches')
    if not isinstance(branches, list) or not branches:
        errors.append('coverage.branches 必须是非空数组')
    else:
        for i, branch in enumerate(branches):
            if not isinstance(branch, dict):
                errors.append(f'coverage.branches[{i}] 必须是对象')
                continue
            if not isinstance(branch.get('name'), str) or not branch.get('name', '').strip():
                errors.append(f'coverage.branches[{i}] 缺非空 name')
            for field in ('planned', 'actual'):
                value = branch.get(field)
                if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                    errors.append(f'coverage.branches[{i}].{field} 必须是非负整数')
            if 'note' in branch and not isinstance(branch.get('note'), str):
                errors.append(f'coverage.branches[{i}].note 必须是字符串')
    if not isinstance(coverage.get('saturation'), str) or not coverage.get('saturation', '').strip():
        errors.append('coverage.saturation 必须是非空字符串')
    uncovered = coverage.get('uncovered')
    if uncovered is not None:
        if not isinstance(uncovered, list):
            errors.append('coverage.uncovered 必须是数组')
        else:
            for i, item in enumerate(uncovered):
                if not isinstance(item, dict):
                    errors.append(f'coverage.uncovered[{i}] 必须是对象')
                    continue
                branch = item.get('branch')
                reason = item.get('reason')
                if not isinstance(branch, str) or not branch.strip() or not isinstance(reason, str) or not reason.strip():
                    errors.append(f'coverage.uncovered[{i}] 必须含非空 branch 与 reason')
    return errors


def verify(timeline, config):
    errors, warnings = [], []
    mode = timeline.get('mode', 'event')
    order = config.get('order') or ('desc' if mode == 'event' else 'asc')
    if order not in ('asc', 'desc'):
        warnings.append(f'config.order 非法值: "{order}"（应为 asc/desc，已按缺省方向处理）')
        order = 'desc' if mode == 'event' else 'asc'
    categories = config.get('categories', {})
    if '争议' in categories:
        warnings.append('"争议" 不作为主题分类：请用 disputed 字段表达争议；筛选由页面「争议」按钮完成')
    facet_values, facets, facet_errors = _facet_index(config)
    errors.extend(facet_errors)
    rationale = config.get('facet_rationale')
    if rationale is not None and (not isinstance(rationale, str) or not rationale.strip()):
        errors.append('config.facet_rationale 必须是非空字符串')
    tag_counts = Counter()
    facet_value_counts = Counter({v: 0 for f in facets for v in f.get('values', [])})

    # 1. 必填字段
    errors.extend(_validate_coverage(timeline.get('coverage')))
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
    warned_tags_without_facets = False
    warned_tag_issues = set()
    group_labels = {g.get('label') for g in timeline.get('groups', [])}
    category_counts = Counter()
    category_with_major_or_star = set()
    parsed_dates = []
    viewpoint_counts = Counter()
    source_total = 0
    source_with_viewpoint = 0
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
            tags = ev.get('tags')
            if tags is not None:
                if not isinstance(tags, list):
                    errors.append(f'tags 必须是数组: {ev.get("title", "?")[:30]}')
                else:
                    for tag in tags:
                        if not isinstance(tag, str) or not tag.strip():
                            errors.append(f'tags 含空值/非字符串: {ev.get("title", "?")[:30]}')
                    string_tags = [t for t in tags if isinstance(t, str)]
                    if len(string_tags) != len(set(string_tags)):
                        errors.append(f'tags 有重复: {ev.get("title", "?")[:30]}')
                    if tags and not facets and (config.get('facets') is None or config.get('facets') == []):
                        if not warned_tags_without_facets:
                            warnings.append('tags 未分组：建议在 config.facets 中定义 facet；当前按“标签”单组显示')
                            warned_tags_without_facets = True
                    elif tags:
                        for tag in tags:
                            if isinstance(tag, str) and tag and tag not in facet_values:
                                errors.append(f'标签不在任何 facet 中: {tag}')
                    if tags:
                        for tag in tags:
                            if isinstance(tag, str) and tag in categories and tag not in facet_values:
                                errors.append(f'标签与主分类重复: {tag}')
                            if isinstance(tag, str) and tag in group_labels and ('group', tag) not in warned_tag_issues:
                                warnings.append(f'标签与分组 label 重复（时间维度不应做标签）: {tag}')
                                warned_tag_issues.add(('group', tag))
                            if tag == '争议' and ('disputed', tag) not in warned_tag_issues:
                                warnings.append('标签“争议”含义不清：事实争议用 disputed，话题性质用“争议话题”')
                                warned_tag_issues.add(('disputed', tag))
                            if isinstance(tag, str):
                                tag_counts[tag] += 1
                                if tag in facet_value_counts:
                                    facet_value_counts[tag] += 1
                        if len(tags) > 6:
                            warnings.append(f'单事件标签数 >6: {ev.get("title", "?")[:30]}')
            if not isinstance(ev.get('major'), bool):
                warnings.append(f'major 不是布尔值: {ev.get("title", "?")[:30]}')
            if 'star' in ev and not isinstance(ev['star'], bool):
                warnings.append(f'star 不是布尔值: {ev.get("title", "?")[:30]}')
            category_counts[ev.get('category')] += 1
            if ev.get('major') or ev.get('star'):
                category_with_major_or_star.add(ev.get('category'))
            sources = ev.get('sources', [])
            if not sources:
                errors.append(f'事件无来源: {ev.get("title", "?")[:30]}')
            for s in sources:
                source_total += 1
                if s.get('level') not in VALID_LEVELS:
                    errors.append(f'来源等级非法({s.get("level")}): {s.get("name", "?")}')
                if s.get('level', 0) > 0 and not s.get('url'):
                    errors.append(f'非知识来源缺少 URL: {s.get("name", "?")}')
                if s.get('url'):
                    host = urlparse(s['url']).hostname
                    if not s['url'].startswith('http') or not host or '.' not in host:
                        errors.append(f'URL 格式非法: {s["url"]}')
                if 'viewpoint' in s:
                    viewpoint = s.get('viewpoint')
                    if not isinstance(viewpoint, str) or viewpoint not in VALID_VIEWPOINTS:
                        errors.append(f'来源 viewpoint 非法({viewpoint}): {s.get("name", "?")}（可选值: {"/".join(VALID_VIEWPOINTS)}）')
                    else:
                        source_with_viewpoint += 1
                        viewpoint_counts[viewpoint] += 1
                if 'upstream' in s:
                    upstream = s.get('upstream')
                    if not isinstance(upstream, str) or not upstream.strip():
                        errors.append(f'来源 upstream 必须是非空字符串: {s.get("name", "?")}')

            if ev.get('disputed') and len(sources) < 2:
                errors.append(f'争议事件来源 <2: {ev.get("title", "?")[:30]}')
            if ev.get('disputed'):
                content = ev.get('content', '')
                if not any(w in content for w in ('称', '回应', '否认', '声称', '质疑', '反驳', '双方', '口径', '各执', '未回应', '说法不一')):
                    warnings.append(f'争议事件 content 未呈现双方口径（缺"称/回应/否认/双方"等信号词）: {ev.get("title", "?")[:30]}')
                viewpoints = [s.get('viewpoint') for s in sources
                              if s.get('viewpoint') in VALID_VIEWPOINTS]
                if not viewpoints:
                    warnings.append(f'争议事件未标注 viewpoint，视角校验跳过: {ev.get("title", "?")[:30]}')
                else:
                    distinct = set(viewpoints)
                    labels = '/'.join(VIEWPOINT_LABELS.get(v, v) for v in sorted(distinct))
                    if len(distinct) < 2:
                        warnings.append(f'争议事件只有单一视角（{labels}），无法体现双方: {ev.get("title", "?")[:30]}')
                    if 'party_a' in distinct and 'party_b' not in distinct:
                        warnings.append(f'争议事件缺 party_b 视角: {ev.get("title", "?")[:30]}')
                    if 'party_b' in distinct and 'party_a' not in distinct:
                        warnings.append(f'争议事件缺 party_a 视角: {ev.get("title", "?")[:30]}')

            upstream_keys = []
            for s in sources:
                upstream = s.get('upstream')
                if isinstance(upstream, str) and upstream.strip():
                    upstream_keys.append(upstream.strip())
                else:
                    host = urlparse(s.get('url') or '').hostname
                    upstream_keys.append(f'domain:{host or s.get("name", "?")}')
            if len(sources) >= 2 and len(set(upstream_keys)) < 2:
                warnings.append(f'来源独立上游不足（{upstream_keys[0]}），不是独立双源: {ev.get("title", "?")[:30]}')
            if mode == 'event' and '[日期核验' not in ev.get('content', ''):
                warnings.append(f'事件模式 content 缺 [日期核验] 标注: {ev.get("title", "?")[:30]}')

            # 人物/概念模式：time 必须带年份（弱校验，WARN 级；年份可为 3-4 位，如公元 701 年）
            if mode != 'event' and ev.get('time') and not re.match(r'^\d{3,4}', str(ev.get('time'))):
                warnings.append(f'人物/概念模式 time 缺年份: "{ev.get("time")}"（{ev.get("title", "?")[:30]}）')

    if source_total and source_with_viewpoint / source_total >= 0.8 and source_with_viewpoint >= 4:
        top_viewpoint, top_count = viewpoint_counts.most_common(1)[0]
        share = top_count / source_with_viewpoint
        if share > 0.6:
            label = VIEWPOINT_LABELS.get(top_viewpoint, top_viewpoint)
            warnings.append(
                f'视角集中（视角偏移风险）：{label} {share * 100:.1f}%（{top_count}/{source_with_viewpoint}）；'
                f'某一视角标签 >60%，考虑补充独立/国际来源'
            )

    if len(categories) > 6 and not rationale:
        warnings.append(f'主分类超过 6 个（{len(categories)} 个）：考虑合并，或提供 facet_rationale 说明')
    if not rationale:
        for category, count in category_counts.items():
            if count == 1 and category not in category_with_major_or_star:
                warnings.append(f'主分类只有 1 条事件且非星标/重大: {category}')
    if not facet_errors:
        for facet in facets:
            values = facet.get('values', [])
            if len(values) == 1:
                warnings.append(f'facet「{facet.get("name")}」只有 1 个值，筛选意义有限')
            for value in values:
                if facet_value_counts[value] == 0:
                    warnings.append(f'facet 值未使用: {value}')
        for tag, count in tag_counts.items():
            if count == 1 and not rationale:
                warnings.append(f'标签只被 1 条事件使用: {tag}')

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
