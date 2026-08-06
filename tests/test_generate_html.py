# -*- coding: utf-8 -*-
import json
import os
import tempfile
import unittest
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
from generate_html import generate_html, resolve_order

class TestGenerateHtml(unittest.TestCase):
    def _write(self, tmp, name, obj):
        p = os.path.join(tmp, name)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False)
        return p

    def test_generate_output_contains_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            tl = self._write(tmp, 'tl.json', {
                'version': '1.0', 'mode': 'event',
                'topic': {'title': 'T', 'subtitle': 'S'},
                'groups': [{'label': '2022年2月24日', 'events': [{
                    'time': '凌晨', 'category': '军事', 'major': True,
                    'title': '事件A', 'content': '内容',
                    'sources': [{'url': 'https://e.com', 'name': '源', 'level': 1}]}]}],
                'stats': []
            })
            cfg = self._write(tmp, 'cfg.json', {'update': {'mode': 'manual'}, 'categories': {'军事': '#c0392b'}})
            out = os.path.join(tmp, 'index.html')
            result = generate_html(tl, cfg, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'templates', 'index_template.html'), out)
            self.assertEqual(result['events'], 1)
            with open(out, encoding='utf-8') as f:
                content = f.read()
            self.assertIn('事件A', content)
            self.assertIn('2022年2月24日', content)

    def test_script_tag_escaped(self):
        with tempfile.TemporaryDirectory() as tmp:
            tl = self._write(tmp, 'tl.json', {
                'version': '1.0', 'mode': 'event', 'topic': {'title': 'T'},
                'groups': [{'label': '2022年2月24日', 'events': [{
                    'time': '全天', 'category': '军事', 'major': False,
                    'title': '含脚本', 'content': '</script><script>alert(1)</script>',
                    'sources': [{'url': 'https://e.com', 'name': '源', 'level': 1}]}]}],
                'stats': []
            })
            cfg = self._write(tmp, 'cfg.json', {'categories': {'军事': '#c0392b'}})
            out = os.path.join(tmp, 'index.html')
            generate_html(tl, cfg, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'templates', 'index_template.html'), out)
            with open(out, encoding='utf-8') as f:
                content = f.read()
            self.assertIn(r'<\/script>', content)
            self.assertNotIn('</script><script>alert', content)

    def test_resolve_order_defaults(self):
        self.assertEqual(resolve_order({}, 'event'), 'desc')
        self.assertEqual(resolve_order({}, 'person'), 'asc')
        self.assertEqual(resolve_order({}, 'concept'), 'asc')
        self.assertEqual(resolve_order({'order': 'asc'}, 'event'), 'asc')

    def test_groups_sorted_by_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            tl = self._write(tmp, 'tl.json', {
                'version': '1.0', 'mode': 'event', 'topic': {'title': 'T'},
                'groups': [
                    {'label': '2022年2月24日', 'events': []},
                    {'label': '2022年2月25日', 'events': []},
                ], 'stats': []
            })
            cfg = self._write(tmp, 'cfg.json', {'categories': {}})
            out = os.path.join(tmp, 'index.html')
            generate_html(tl, cfg, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'templates', 'index_template.html'), out)
            with open(out, encoding='utf-8') as f:
                content = f.read()
            self.assertLess(content.index('2022年2月25日'), content.index('2022年2月24日'))
