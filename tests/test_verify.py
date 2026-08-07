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
