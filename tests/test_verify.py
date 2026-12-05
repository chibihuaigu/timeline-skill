# -*- coding: utf-8 -*-
import json
import os
import unittest
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
from verify import verify

def _tl(**over):
    base = {
        'version': '1.0', 'mode': 'event',
        'topic': {'title': 'T', 'subtitle': 'S'},
        'groups': [{'label': '2022年2月24日', 'events': [{
            'time': '凌晨', 'category': '军事', 'major': True,
            'title': '事件A', 'content': '内容[日期核验: 多源一致]',
            'sources': [{'url': 'https://e.com', 'name': '源', 'level': 1}]}]}],
        'stats': [{'key': 'k', 'label': 'L', 'value': 'v', 'sources': [{'url': 'https://e.com', 'name': '源'}]}],
    }
    base.update(over)
    return base

CFG = {'update': {'mode': 'manual'}, 'categories': {'军事': '#c0392b', '外交': '#2980b9'}}


def _cfg(**over):
    base = json.loads(json.dumps(CFG))
    base.update(over)
    return base


class TestVerify(unittest.TestCase):
    def test_valid_passes(self):
        r = verify(_tl(), CFG)
        self.assertEqual(r['errors'], [])
        self.assertEqual(r['warnings'], [])

    def test_missing_source_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['sources'] = []
        self.assertTrue(verify(tl, CFG)['errors'])

    def test_bad_level_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['sources'][0]['level'] = 5
        self.assertTrue(verify(tl, CFG)['errors'])

    def test_wrong_date_format_error(self):
        tl = _tl()
        tl['groups'][0]['label'] = '2月24日'
        self.assertTrue(verify(tl, CFG)['errors'])

    def test_category_not_in_config_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['category'] = '核'
        self.assertTrue(verify(tl, CFG)['errors'])

    def test_disputed_category_warning(self):
        cfg = dict(CFG)
        cfg['categories'] = dict(CFG['categories'], 争议='#7f8c8d')
        tl = _tl()
        tl['groups'][0]['events'][0]['category'] = '争议'
        r = verify(tl, cfg)
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('争议' in w and '分类' in w for w in r['warnings']))

    def test_tags_must_be_array_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = '抖音'
        self.assertTrue(any('tags' in e for e in verify(tl, CFG)['errors']))

    def test_tags_empty_string_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = ['']
        self.assertTrue(any('tags' in e for e in verify(tl, CFG)['errors']))

    def test_duplicate_tags_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = ['抖音', '抖音']
        self.assertTrue(any('重复' in e for e in verify(tl, CFG)['errors']))

    def test_tags_non_string_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = [{'x': 1}]
        self.assertTrue(any('tags' in e for e in verify(tl, CFG)['errors']))

    def test_facets_must_be_array_error(self):
        cfg = _cfg(facets={'平台': ['抖音']})
        self.assertTrue(any('facets' in e for e in verify(_tl(), cfg)['errors']))

    def test_facet_requires_name_and_values_error(self):
        cfg = _cfg(facets=[{'name': '平台'}])
        self.assertTrue(any('values' in e for e in verify(_tl(), cfg)['errors']))

    def test_duplicate_facet_values_error(self):
        cfg = _cfg(facets=[{'name': 'A', 'values': ['x']}, {'name': 'B', 'values': ['x']}])
        self.assertTrue(any('重复' in e or '唯一' in e for e in verify(_tl(), cfg)['errors']))

    def test_category_value_cannot_be_facet_value_error(self):
        cfg = _cfg(facets=[{'name': '领域', 'values': ['军事', '外交']}])
        self.assertTrue(any('分类' in e and 'facet' in e for e in verify(_tl(), cfg)['errors']))

    def test_facet_values_unhashable_error_not_crash(self):
        for bad in ({'x': 1}, ['抖音']):
            with self.subTest(bad=bad):
                cfg = _cfg(facets=[{'name': '平台', 'values': [bad, '抖音']}])
                r = verify(_tl(), cfg)
                self.assertTrue(any('非字符串' in e or 'facets' in e for e in r['errors']))

    def test_tag_not_in_any_facet_error(self):
        cfg = _cfg(facets=[{'name': '平台', 'values': ['抖音', '微博']}])
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = ['快手']
        self.assertTrue(any('快手' in e for e in verify(tl, cfg)['errors']))

    def test_tag_equals_category_without_facets_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = ['军事']
        r = verify(tl, CFG)
        self.assertTrue(any('主分类' in e and '标签' in e for e in r['errors']))

    def test_tags_without_facets_warning(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = ['抖音']
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('facets' in w for w in r['warnings']))

    def test_empty_facets_with_tags_warning(self):
        cfg = _cfg(facets=[])
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = ['抖音']
        r = verify(tl, cfg)
        self.assertTrue(any('facets' in w for w in r['warnings']))

    def test_facet_with_single_value_warning(self):
        cfg = _cfg(facets=[{'name': '研究性质', 'values': ['理论']}])
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = ['理论']
        r = verify(tl, cfg)
        self.assertTrue(any('只有一个值' in w or '1 个值' in w for w in r['warnings']))

    def test_unused_facet_value_warning(self):
        cfg = _cfg(facets=[{'name': '研究性质', 'values': ['理论', '实验']}])
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = ['理论']
        r = verify(tl, cfg)
        self.assertTrue(any('实验' in w and '未使用' in w for w in r['warnings']))

    def test_single_use_tag_warning_and_rationale_suppresses(self):
        cfg = _cfg(facets=[{'name': '研究性质', 'values': ['理论', '实验']}])
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = ['理论']
        tl['groups'][0]['events'].append({
            'time': '上午', 'category': '军事', 'major': True,
            'title': '事件B', 'content': '内容[日期核验: 多源一致]',
            'tags': ['实验'],
            'sources': [{'url': 'https://e.com/b', 'name': '源B', 'level': 1}],
        })
        r = verify(tl, cfg)
        self.assertTrue(any('只被 1 条' in w for w in r['warnings']))
        cfg['facet_rationale'] = '示例：两个标签都是唯一定义性节点'
        r2 = verify(tl, cfg)
        self.assertFalse(any('只被 1 条' in w for w in r2['warnings']))

    def test_event_tags_over_six_warning(self):
        cfg = _cfg(facets=[{'name': '标签', 'values': [f't{i}' for i in range(7)]}],
                   facet_rationale='示例：展示多标签上限')
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = [f't{i}' for i in range(7)]
        r = verify(tl, cfg)
        self.assertTrue(any('标签' in w and '6' in w for w in r['warnings']))

    def test_more_than_six_categories_warning(self):
        cfg = _cfg(categories={f'类{i}': '#000' for i in range(7)})
        tl = _tl()
        tl['groups'][0]['events'][0]['category'] = '类0'
        r = verify(tl, cfg)
        self.assertTrue(any('6' in w and '分类' in w for w in r['warnings']))

    def test_more_than_six_categories_with_rationale_clean(self):
        cfg = _cfg(categories={f'类{i}': '#000' for i in range(7)},
                   facet_rationale='示例：7 类均为独立分支')
        tl = _tl()
        tl['groups'][0]['events'][0]['category'] = '类0'
        self.assertEqual(verify(tl, cfg)['warnings'], [])

    def test_one_event_category_warning(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['major'] = False
        r = verify(tl, CFG)
        self.assertTrue(any('只有 1 条' in w or '1 条事件' in w for w in r['warnings']))

    def test_one_event_category_with_star_clean(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['major'] = False
        tl['groups'][0]['events'][0]['star'] = True
        r = verify(tl, CFG)
        self.assertFalse(any('只有 1 条' in w or '1 条事件' in w for w in r['warnings']))

    def test_tag_equals_group_label_warning(self):
        cfg = _cfg(facets=[{'name': '时间', 'values': ['2022年2月24日', '其他']}])
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = ['2022年2月24日']
        r = verify(tl, cfg)
        self.assertTrue(any('分组' in w or '时间' in w for w in r['warnings']))

    def test_tag_disputed_warning(self):
        cfg = _cfg(facets=[{'name': '话题性质', 'values': ['争议', '争议话题']}])
        tl = _tl()
        tl['groups'][0]['events'][0]['tags'] = ['争议']
        r = verify(tl, cfg)
        self.assertTrue(any('disputed' in w for w in r['warnings']))

    def test_coverage_valid_passes(self):
        tl = _tl(coverage={
            'branches': [{'name': '分支A', 'planned': 1, 'actual': 1, 'note': ''}],
            'saturation': '两批来源无新增 major 节点',
            'uncovered': [],
        })
        self.assertEqual(verify(tl, CFG)['errors'], [])

    def test_coverage_not_object_error(self):
        tl = _tl(coverage='bad')
        self.assertTrue(verify(tl, CFG)['errors'])

    def test_coverage_missing_branches_error(self):
        tl = _tl(coverage={'saturation': 'x'})
        self.assertTrue(verify(tl, CFG)['errors'])

    def test_coverage_branch_or_uncovered_invalid_error(self):
        tl = _tl(coverage={
            'branches': [{'name': 'x', 'planned': -1, 'actual': '2'}],
            'saturation': 'x',
            'uncovered': [{'branch': 'x'}],
        })
        self.assertGreaterEqual(len(verify(tl, CFG)['errors']), 2)

    def test_facet_rationale_must_be_nonempty_string_error(self):
        self.assertTrue(verify(_tl(), _cfg(facet_rationale=123))['errors'])
        self.assertTrue(verify(_tl(), _cfg(facet_rationale=''))['errors'])

    def test_all_examples_verify_clean(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        pairs = [
            ('event-example.json', 'example-config.json'),
            ('person-example.json', 'person-config.json'),
            ('concept-example.json', 'concept-config.json'),
        ]
        for data_file, config_file in pairs:
            with self.subTest(example=data_file):
                with open(os.path.join(root, 'examples', data_file), encoding='utf-8') as f:
                    timeline = json.load(f)
                with open(os.path.join(root, 'examples', config_file), encoding='utf-8') as f:
                    config = json.load(f)
                r = verify(timeline, config)
                self.assertEqual(r['errors'], [])
                self.assertEqual(r['warnings'], [])

    def test_stats_without_source_or_note_error(self):
        tl = _tl()
        tl['stats'][0] = {'key': 'k', 'label': 'L', 'value': 'v'}
        self.assertTrue(verify(tl, CFG)['errors'])

    def test_disputed_needs_two_sources_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['disputed'] = True
        self.assertTrue(verify(tl, CFG)['errors'])

    def test_event_mode_asc_order_warning(self):
        tl = _tl()
        tl['groups'] = [
            {'label': '2022年2月24日', 'events': []},
            {'label': '2022年2月25日', 'events': []},
        ]
        tl['stats'] = []
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertTrue(r['warnings'])  # event 模式缺省 desc，数据却是升序 → WARN

    def test_person_mode_year_weak_check(self):
        tl = _tl(mode='person')
        tl['groups'] = [
            {'label': '1971-1999 早年', 'events': []},
            {'label': '1950-1970 少年', 'events': []},
        ]
        tl['stats'] = []
        r = verify(tl, CFG)
        self.assertTrue(r['warnings'])  # 年份非升序 → WARN

    def test_knowledge_source_allowed_without_url(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['sources'] = [{'url': '', 'name': '内置知识', 'level': 0}]
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])

    def test_person_time_without_year_warning(self):
        tl = _tl(mode='person')
        tl['groups'][0]['events'][0]['time'] = '12月11日'
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('缺年份' in w for w in r['warnings']))

    def test_person_time_with_year_ok(self):
        tl = _tl(mode='person')
        tl['groups'][0]['events'][0]['time'] = '1929.9'
        r = verify(tl, CFG)
        self.assertFalse(any('缺年份' in w for w in r['warnings']))

    def test_three_digit_year_ok(self):
        # 公元 3 位年份（如李白 701 年）不应被判"缺年份"（验证1 发现的硬冲突）
        tl = _tl(mode='person')
        tl['groups'][0]['events'][0]['time'] = '701'
        r = verify(tl, CFG)
        self.assertFalse(any('缺年份' in w for w in r['warnings']))
        # 事件模式 3 位年份 label 也应合法
        tl2 = _tl()
        tl2['groups'][0]['label'] = '701年12月11日'
        r2 = verify(tl2, CFG)
        self.assertFalse(any('格式错误' in e for e in r2['errors']))

    def test_disputed_without_both_sides_signal_warning(self):
        # 标了 disputed 但 content 只有单方叙述 → 警告（验证2 发现：演示数据 3 条单方叙述 disputed）
        tl = _tl()
        ev = tl['groups'][0]['events'][0]
        ev['disputed'] = True
        ev['content'] = '某方发动打击，造成伤亡。'
        ev['sources'] = [{'url': 'https://e.com', 'name': '甲', 'level': 1},
                         {'url': 'https://e2.com', 'name': '乙', 'level': 1}]
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('双方口径' in w for w in r['warnings']))

    def test_disputed_with_both_sides_signal_ok(self):
        # content 呈现双方口径（A 方称 X，B 方回应/否认）→ 无警告
        tl = _tl()
        ev = tl['groups'][0]['events'][0]
        ev['disputed'] = True
        ev['content'] = '甲称命中目标，乙方否认，双方口径不一。'
        ev['sources'] = [{'url': 'https://e.com', 'name': '甲', 'level': 1},
                         {'url': 'https://e2.com', 'name': '乙', 'level': 1}]
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertFalse(any('双方口径' in w for w in r['warnings']))

    def test_event_missing_date_verify_marker_warning(self):
        # 事件模式 content 缺 [日期核验] 标注 → 警告（审查 P1-5 新增）
        tl = _tl()
        tl['groups'][0]['events'][0]['content'] = '没有核验标注的内容'
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('日期核验' in w for w in r['warnings']))

    def test_topic_image_bad_url_error(self):
        # topic.image 非 http 或无 host → 错误（审查 P1-6 新增）
        tl = _tl()
        tl['topic']['image'] = 'not-a-url'
        r = verify(tl, CFG)
        self.assertTrue(any('image' in e and 'URL' in e for e in r['errors']))

    def test_config_order_invalid_warning(self):
        # config.order 非法值 → 警告并按缺省方向处理（审查 P2-12 新增）
        tl = _tl()
        bad_cfg = dict(CFG)
        bad_cfg['order'] = 'foo'
        r = verify(tl, bad_cfg)
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('order' in w and '非法' in w for w in r['warnings']))

    # --- viewpoint / upstream（v1.3.0） ---

    def test_viewpoint_valid_ok(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['sources'] = [
            {'url': 'https://e.com', 'name': '甲', 'level': 1,
             'viewpoint': 'official', 'upstream': '新华社'},
            {'url': 'https://e2.com', 'name': '乙', 'level': 1,
             'viewpoint': 'independent', 'upstream': '财新'},
        ]
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertEqual(r['warnings'], [])

    def test_viewpoint_invalid_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['sources'][0]['viewpoint'] = 'gov'
        r = verify(tl, CFG)
        self.assertTrue(any('viewpoint' in e for e in r['errors']))

    def test_upstream_empty_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['sources'][0]['upstream'] = '  '
        r = verify(tl, CFG)
        self.assertTrue(any('upstream' in e for e in r['errors']))

    def test_disputed_missing_viewpoint_warning(self):
        tl = _tl()
        ev = tl['groups'][0]['events'][0]
        ev['disputed'] = True
        ev['content'] = '甲称命中目标，乙方否认，双方口径不一。[日期核验: 多源一致]'
        ev['sources'] = [
            {'url': 'https://e.com', 'name': '甲', 'level': 1},
            {'url': 'https://e2.com', 'name': '乙', 'level': 1},
        ]
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('viewpoint' in w for w in r['warnings']))

    def test_disputed_single_viewpoint_warning(self):
        tl = _tl()
        ev = tl['groups'][0]['events'][0]
        ev['disputed'] = True
        ev['content'] = '甲称命中目标，乙方否认，双方口径不一。[日期核验: 多源一致]'
        ev['sources'] = [
            {'url': 'https://e.com', 'name': '甲', 'level': 1,
             'viewpoint': 'official', 'upstream': '机构甲'},
            {'url': 'https://e2.com', 'name': '乙', 'level': 1,
             'viewpoint': 'official', 'upstream': '机构乙'},
        ]
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('单一视角' in w for w in r['warnings']))

    def test_disputed_one_side_warning(self):
        tl = _tl()
        ev = tl['groups'][0]['events'][0]
        ev['disputed'] = True
        ev['content'] = '甲称命中目标，乙方否认，双方口径不一。[日期核验: 多源一致]'
        ev['sources'] = [
            {'url': 'https://e.com', 'name': '甲', 'level': 1,
             'viewpoint': 'party_a', 'upstream': '甲方'},
            {'url': 'https://e2.com', 'name': '中立', 'level': 1,
             'viewpoint': 'neutral', 'upstream': '中立机构'},
        ]
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('party_b' in w for w in r['warnings']))

    def test_disputed_both_sides_ok(self):
        tl = _tl()
        ev = tl['groups'][0]['events'][0]
        ev['disputed'] = True
        ev['content'] = '甲称命中目标，乙方否认，双方口径不一。[日期核验: 多源一致]'
        ev['sources'] = [
            {'url': 'https://e.com', 'name': '甲', 'level': 1,
             'viewpoint': 'party_a', 'upstream': '甲方'},
            {'url': 'https://e2.com', 'name': '乙', 'level': 1,
             'viewpoint': 'party_b', 'upstream': '乙方'},
        ]
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertFalse(any('party_' in w or '单一视角' in w for w in r['warnings']))

    def test_same_upstream_warning(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['sources'] = [
            {'url': 'https://e.com', 'name': '甲', 'level': 1,
             'viewpoint': 'official', 'upstream': '新华社'},
            {'url': 'https://e2.com', 'name': '乙', 'level': 1,
             'viewpoint': 'independent', 'upstream': '新华社'},
        ]
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('同一上游' in w or '独立上游不足' in w for w in r['warnings']))

    def test_viewpoint_null_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['sources'][0]['viewpoint'] = None
        r = verify(tl, CFG)
        self.assertTrue(any('viewpoint' in e for e in r['errors']))

    def test_upstream_null_error(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['sources'][0]['upstream'] = None
        r = verify(tl, CFG)
        self.assertTrue(any('upstream' in e for e in r['errors']))

    def test_same_upstream_padded_warning(self):
        tl = _tl()
        tl['groups'][0]['events'][0]['sources'] = [
            {'url': 'https://e.com', 'name': '甲', 'level': 1,
             'viewpoint': 'official', 'upstream': '新华社'},
            {'url': 'https://e2.com', 'name': '乙', 'level': 1,
             'viewpoint': 'independent', 'upstream': ' 新华社 '},
        ]
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('同一上游' in w or '独立上游' in w for w in r['warnings']))

    def test_mixed_upstream_two_xinhua_one_independent_no_warning(self):
        # 2 条同一上游 + 1 条独立上游 = 2 个独立上游，满足独立性；不应因为出现重复就报警
        tl = _tl()
        tl['groups'][0]['events'][0]['sources'] = [
            {'url': 'https://e.com', 'name': '甲', 'level': 1,
             'viewpoint': 'official', 'upstream': '新华社'},
            {'url': 'https://e2.com', 'name': '乙', 'level': 1,
             'viewpoint': 'official', 'upstream': '新华社'},
            {'url': 'https://e3.com', 'name': '丙', 'level': 1,
             'viewpoint': 'independent', 'upstream': '财新'},
        ]
        r = verify(tl, CFG)
        self.assertEqual(r['errors'], [])
        self.assertFalse(any('同一上游' in w or '独立上游' in w for w in r['warnings']))

    def test_global_viewpoint_four_sources_warning(self):
        groups = []
        for i in range(4):
            groups.append({'label': f'2022年2月{20 + i}日', 'events': [{
                'time': '全天', 'category': '军事', 'major': True,
                'title': f'事件{i}', 'content': '内容[日期核验: 多源一致]',
                'sources': [{'url': f'https://e{i}.com', 'name': '源', 'level': 1,
                             'viewpoint': 'official', 'upstream': f'机构{i}'}],
            }]})
        tl = _tl(groups=groups, stats=[])
        r = verify(tl, _cfg(order='asc'))
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('视角集中' in w for w in r['warnings']))

    def test_global_viewpoint_three_sources_no_warning(self):
        groups = []
        for i in range(3):
            groups.append({'label': f'2022年2月{20 + i}日', 'events': [{
                'time': '全天', 'category': '军事', 'major': True,
                'title': f'事件{i}', 'content': '内容[日期核验: 多源一致]',
                'sources': [{'url': f'https://e{i}.com', 'name': '源', 'level': 1,
                             'viewpoint': 'official', 'upstream': f'机构{i}'}],
            }]})
        tl = _tl(groups=groups, stats=[])
        r = verify(tl, _cfg(order='asc'))
        self.assertEqual(r['errors'], [])
        self.assertFalse(any('视角集中' in w for w in r['warnings']))

    def test_global_viewpoint_below_coverage_no_warning(self):
        groups = []
        for i in range(10):
            source = {'url': f'https://e{i}.com', 'name': '源', 'level': 1}
            if i < 7:
                source['viewpoint'] = 'official'
            groups.append({'label': f'2022年2月{10 + i}日', 'events': [{
                'time': '全天', 'category': '军事', 'major': True,
                'title': f'事件{i}', 'content': '内容[日期核验: 多源一致]',
                'sources': [source],
            }]})
        tl = _tl(groups=groups, stats=[])
        r = verify(tl, _cfg(order='asc'))
        self.assertEqual(r['errors'], [])
        self.assertFalse(any('视角集中' in w for w in r['warnings']))

    def test_global_viewpoint_concentration_warning(self):
        groups = []
        for i in range(6):
            groups.append({'label': f'2022年2月{20 + i}日', 'events': [{
                'time': '全天', 'category': '军事', 'major': True,
                'title': f'事件{i}', 'content': '内容[日期核验: 多源一致]',
                'sources': [{'url': f'https://e{i}.com', 'name': '源', 'level': 1,
                             'viewpoint': 'official', 'upstream': f'机构{i}'}],
            }]})
        tl = _tl(groups=groups, stats=[])
        r = verify(tl, _cfg(order='asc'))
        self.assertEqual(r['errors'], [])
        self.assertTrue(any('视角集中' in w for w in r['warnings']))

    def test_representative_valid(self):
        """合法 representative 不报错。"""
        tl = _tl()
        tl['topic']['representative'] = {
            'type': 'video', 'url': 'https://www.bilibili.com/video/BV1xx',
            'label': '正太扭腰舞蹈原视频', 'login': 'free', 'remote': False}
        result = verify(tl, CFG)
        self.assertEqual(result['errors'], [])

    def test_representative_invalid(self):
        """非法 representative 报错。"""
        cases = [
            {'type': 'image', 'url': 'https://e.com', 'label': 'x', 'login': 'free'},      # type 非法
            {'type': 'video', 'url': 'not-a-url', 'label': 'x', 'login': 'free'},          # url 非法
            {'type': 'video', 'url': 'https://e.com', 'label': 'x', 'login': 'guest'},     # login 非法
            {'type': 'video', 'url': 'https://e.com', 'label': '', 'login': 'free'},       # label 空
            {'type': 'video', 'url': 'https://e.com', 'label': 'x', 'login': 'free',
             'remote': 'yes'},                                                            # remote 非布尔
        ]
        for rep in cases:
            tl = _tl()
            tl['topic']['representative'] = rep
            result = verify(tl, CFG)
            self.assertTrue(result['errors'], f'应报错: {rep}')
