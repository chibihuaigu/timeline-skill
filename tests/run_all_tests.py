#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""timeline-skill 统一测试入口。

用法（在 skill 根目录执行）：
    python3 tests/run_all_tests.py

退出码：
    0 = 全部通过
    1 = 存在失败/错误

权威说明见 tests/README.md。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST_DIR = os.path.join(ROOT, 'tests')


def main():
    sys.path.insert(0, ROOT)
    suite = unittest.defaultTestLoader.discover(TEST_DIR, pattern='test_*.py')
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    print('=' * 50)
    print(
        f'测试汇总: {result.testsRun} 个用例 | '
        f'失败 {len(result.failures)} | 错误 {len(result.errors)} | 跳过 {len(result.skipped)}'
    )
    if result.wasSuccessful():
        print('全部通过')
        return 0
    print('存在失败，请修复后重跑')
    return 1


if __name__ == '__main__':
    sys.exit(main())
