# -*- coding: utf-8 -*-
"""防漂移自检：验证双模式维护纪律未被违反。

检查项（对应 AGENTS.md 双模式维护纪律）：
1. skills-manual/SKILL.md 存在且保持指针形式（含"完整规则 ="引用行）
2. MANUAL-MODE.md 存在且含 3 个暂停点标记
3. MANUAL-MODE.md 不含主手册的逻辑规则内容（防止复制规则导致漂移）
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 主手册核心规则术语（出现在差异文件中即视为"复制了规则内容"）
RULE_TERMS = ['source_levels', 'date_id', 'disputed', 'R1', '60-300', 'star: true']


class TestManualMode(unittest.TestCase):
    def _read(self, *parts):
        path = os.path.join(ROOT, *parts)
        if not os.path.exists(path):
            return None
        with open(path, encoding='utf-8') as f:
            return f.read()

    def test_manual_entry_is_pointer(self):
        content = self._read('skills-manual', 'SKILL.md')
        self.assertIsNotNone(content, 'skills-manual/SKILL.md 不存在')
        self.assertIn('完整规则', content, 'Manual 入口必须是指针形式（含"完整规则"引用行）')
        self.assertIn('../SKILL.md', content, 'Manual 入口必须引用主手册路径（../SKILL.md）')

    def test_manual_diff_file_exists_with_pauses(self):
        content = self._read('MANUAL-MODE.md')
        self.assertIsNotNone(content, 'MANUAL-MODE.md 不存在')
        self.assertIn('P1', content)
        self.assertIn('P2', content)
        self.assertIn('P3', content)

    def test_manual_diff_contains_no_rule_content(self):
        """差异文件只写交互差异，不复制逻辑规则（防漂移）。"""
        content = self._read('MANUAL-MODE.md') or ''
        leaked = [t for t in RULE_TERMS if t in content]
        self.assertEqual(leaked, [], f'MANUAL-MODE.md 疑似复制了逻辑规则内容: {leaked}')

    def test_manual_version_matches_main(self):
        """Manual 指针入口的版本号必须与主手册一致。"""
        main = self._read('SKILL.md') or ''
        manual = self._read('skills-manual', 'SKILL.md') or ''
        main_match = re.search(r'版本：v([0-9.]+)', main)
        manual_match = re.search(r'版本：v([0-9.]+)', manual)
        changelog_match = re.search(r'## v([0-9.]+)', self._read('CHANGELOG.md') or '')
        self.assertIsNotNone(main_match, '主手册缺版本号')
        self.assertIsNotNone(manual_match, 'Manual 入口缺版本号')
        self.assertIsNotNone(changelog_match, 'CHANGELOG 缺最新版本号')
        self.assertEqual(manual_match.group(1), main_match.group(1))
        self.assertEqual(manual_match.group(1), changelog_match.group(1))


if __name__ == '__main__':
    unittest.main()
