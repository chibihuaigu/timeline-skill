# -*- coding: utf-8 -*-
"""发布一致性检查：版本号、测试数、CI 标签、发布清单。

这些是 2026-12 v1.3.0 发布时实际踩过的漂移：
- Manual 入口版本停在 v1.2
- INSTALL / tests README / AGENTS 的测试数不同步
- CI 步骤名还写着旧的“115 例”
- tag 打完后才发现还该补 chore
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestReleaseConsistency(unittest.TestCase):
    def _read(self, *parts):
        with open(os.path.join(ROOT, *parts), encoding='utf-8') as f:
            return f.read()

    def test_versions_match(self):
        """SKILL、Manual 入口、CHANGELOG 最新版本必须一致。"""
        versions = []
        for rel in (('SKILL.md',), ('skills-manual', 'SKILL.md')):
            m = re.search(r'版本：v([0-9.]+)', self._read(*rel))
            self.assertIsNotNone(m, f'{"/".join(rel)} 缺版本号')
            versions.append(m.group(1))
        changelog = self._read('CHANGELOG.md')
        m = re.search(r'^## v([0-9.]+)', changelog, re.M)
        self.assertIsNotNone(m, 'CHANGELOG 缺版本标题')
        versions.append(m.group(1))
        self.assertEqual(len(set(versions)), 1, f'版本号不一致: {versions}')

    def test_test_counts_match(self):
        """tests README 的表合计、INSTALL、AGENTS 必须与 README 标题一致。"""
        readme = self._read('tests', 'README.md')
        m = re.search(r'当前 (\d+) 个用例', readme)
        self.assertIsNotNone(m, 'tests/README.md 缺“当前 N 个用例”')
        expected = int(m.group(1))

        rows = re.findall(r'^\|.*\|\s*(\d+)\s*\|\s*$', readme, re.M)
        self.assertTrue(rows, 'tests/README.md 用例表为空')
        table_total = sum(int(n) for n in rows)
        self.assertEqual(table_total, expected, f'tests/README.md 表格合计 {table_total} ≠ 标题 {expected}')

        install = self._read('INSTALL.md')
        m = re.search(r'（(\d+) 个用例', install)
        self.assertIsNotNone(m, 'INSTALL.md 缺“N 个用例”')
        self.assertEqual(int(m.group(1)), expected, 'INSTALL.md 测试数与 tests/README.md 不一致')

        agents = self._read('AGENTS.md')
        counts = {int(n) for n in re.findall(r'(\d+) 例(?:通过|全过)', agents)}
        self.assertEqual(counts, {expected}, f'AGENTS.md 测试数 {counts} 与 tests/README.md {expected} 不一致')

    def test_ci_label_has_no_stale_count(self):
        """CI 步骤名不应写死测试数，避免每加测试就过期。"""
        workflow = self._read('.github', 'workflows', 'test.yml')
        self.assertIsNone(re.search(r'\d+\s*例', workflow), 'CI 步骤名仍含写死的测试数')

    def test_release_checklist_documented(self):
        """AGENTS 必须保留发布检查清单，并引用本测试。"""
        agents = self._read('AGENTS.md')
        self.assertIn('## 发布检查', agents, 'AGENTS.md 缺发布检查清单')
        self.assertIn('test_release_consistency', agents, '发布检查未引用 test_release_consistency')


if __name__ == '__main__':
    unittest.main()
