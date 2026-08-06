# -*- coding: utf-8 -*-
"""测试辅助：加载测试夹具 JSON。"""
import json
import os
import unittest

FIXTURES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures')

def load_fixture(name):
    with open(os.path.join(FIXTURES_DIR, name), encoding='utf-8') as f:
        return json.load(f)


class TestHelpers(unittest.TestCase):
    def test_load_fixture(self):
        data = load_fixture('valid_timeline.json')
        self.assertEqual(data['mode'], 'event')
        self.assertEqual(data['groups'][0]['events'][0]['title'], '测试事件')
