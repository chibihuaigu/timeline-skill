# -*- coding: utf-8 -*-
"""check_links 单元测试：分类逻辑 / URL 提取 / 集中度统计（不联网）。

联网行为（fetch/control_ok）用 monkeypatch 替身验证分支，避免测试依赖网络。
"""
import io
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from scripts import check_links as cl  # noqa: E402


class TestClassify(unittest.TestCase):
    def test_2xx_is_ok(self):
        for code in (200, 204, 301):
            self.assertEqual(cl.classify(code, None), cl.OK if code != 301 else cl.BLOCKED)

    def test_anti_bot_is_blocked_not_dead(self):
        for code in (401, 403, 429):
            self.assertEqual(cl.classify(code, None), cl.BLOCKED,
                             f'{code} 属反爬/限流，不得判死')

    def test_404_410_are_missing(self):
        for code in (404, 410):
            self.assertEqual(cl.classify(code, None), cl.MISSING)

    def test_exception_is_unreachable_not_dead(self):
        self.assertEqual(cl.classify(None, TimeoutError('t')), cl.UNREACHABLE)
        self.assertEqual(cl.classify(None, OSError('dns')), cl.UNREACHABLE)

    def test_5xx_not_dead(self):
        self.assertEqual(cl.classify(500, None), cl.BLOCKED)


class TestExtractUrls(unittest.TestCase):
    def _timeline(self):
        return {
            'topic': {
                'image': 'https://example.com/a.png',
                'representative': {'url': 'https://example.com/v'},
            },
            'groups': [
                {'label': 'g1', 'events': [
                    {'title': 'e1', 'sources': [
                        {'url': 'https://a.example/1', 'level': 1},
                        {'url': 'https://a.example/1', 'level': 1},  # 重复引用
                    ]},
                ]},
                {'label': 'g2', 'events': [
                    {'title': 'e2', 'sources': [{'url': 'https://b.example/2', 'level': 2}]},
                    {'title': 'e3', 'sources': [{'url': '', 'level': 0}]},  # 内置知识无 URL
                ]},
            ],
        }

    def test_collects_sources_and_topic_media(self):
        entries = cl.extract_urls(self._timeline())
        urls = [u for u, _, _ in entries]
        self.assertIn('https://a.example/1', urls)
        self.assertIn('https://b.example/2', urls)
        self.assertIn('https://example.com/a.png', urls)
        self.assertIn('https://example.com/v', urls)
        self.assertNotIn('', urls, '空 URL（内置知识）不应计入')

    def test_dedupes_but_keeps_reference_count(self):
        entries = cl.extract_urls(self._timeline())
        s = cl.summarize(entries, [])
        self.assertEqual(s['entries'], 5)      # 含重复引用
        self.assertEqual(s['distinct'], 4)     # 去重后
        self.assertEqual(s['top_reused'][0]['times'], 2)


class TestFetchBranches(unittest.TestCase):
    def test_missing_retries_with_mobile_ua(self):
        calls = []

        def fake_fetch(url, timeout=8, mobile=False):
            calls.append(mobile)
            return (404, None) if not mobile else (200, None)

        with mock.patch.object(cl, 'fetch', side_effect=fake_fetch):
            r = cl.check_one('https://dead.example/x')
        self.assertEqual(calls, [False, True], '疑似失效必须换 UA 复核一次')
        self.assertEqual(r['bucket'], cl.OK, '换 UA 后 200 应改判可达')

    def test_403_does_not_retry(self):
        calls = []

        def fake_fetch(url, timeout=8, mobile=False):
            calls.append(mobile)
            return (403, None)

        with mock.patch.object(cl, 'fetch', side_effect=fake_fetch):
            r = cl.check_one('https://bot.example/x')
        self.assertEqual(calls, [False], '反爬无需复核')
        self.assertEqual(r['bucket'], cl.BLOCKED)


class TestEncodeUrl(unittest.TestCase):
    def test_encodes_non_ascii_only(self):
        u = 'https://zh.wikipedia.org/zh-hans/爱因斯坦'
        out = cl.encode_url(u)
        self.assertTrue(out.startswith('https://zh.wikipedia.org/zh-hans/'))
        self.assertNotIn('爱', out)
        self.assertIn('%E7%88%B1', out)

    def test_keeps_existing_percent_encoding(self):
        u = 'https://x.example/a%20b?q=1&r=2'
        self.assertEqual(cl.encode_url(u), u)


if __name__ == '__main__':
    unittest.main()
