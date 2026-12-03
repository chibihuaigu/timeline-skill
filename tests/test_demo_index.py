# -*- coding: utf-8 -*-
"""demo/index.html 离线检查：导航页里的本地链接必须指向真实存在的文件。

导航页是手写的（不走生成器），改文件名时最容易漏改。此测试不联网。
"""
import os
import re
import unittest
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = os.path.join(ROOT, 'demo')


class TestDemoIndex(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(DEMO, 'index.html'), encoding='utf-8') as f:
            self.html = f.read()
        self.hrefs = re.findall(r'href="([^"]+)"', self.html)

    def test_local_links_exist(self):
        missing = []
        for href in self.hrefs:
            if href.startswith(('http://', 'https://', 'data:', 'mailto:', '#')):
                continue
            target = os.path.join(DEMO, urlparse(href).path)
            if not os.path.exists(target):
                missing.append(href)
        self.assertEqual(missing, [], f'demo/index.html 指向了不存在的文件: {missing}')

    def test_covers_all_demos(self):
        """每份 demo/*.html（除导航页）都应在导航页里有入口。"""
        demos = {f for f in os.listdir(DEMO) if f.endswith('.html') and f != 'index.html'}
        linked = {os.path.basename(h) for h in self.hrefs if h.endswith('.html')}
        self.assertEqual(demos - linked, set(), '有 demo 页面没出现在导航页')


if __name__ == '__main__':
    unittest.main()
