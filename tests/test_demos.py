# -*- coding: utf-8 -*-
"""防馊自检：demo/*.html 必须与当前模板 + 当前示例数据一致。

背景：demo 页是仓库的门面，模板一改（templates/index_template.html）或示例数据一改，
若不重新生成，页面看起来正常但内容是旧的。本测试逐份重生成到临时目录并与仓库内文件比对，
不一致即失败，提示运行 python3 scripts/build_demos.py。
"""
import json
import os
import shutil
import tempfile
import unittest

from scripts.build_demos import build_all, build_index, DEMOS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO_DIR = os.path.join(ROOT, 'demo')


class TestDemosFresh(unittest.TestCase):
    def test_demo_files_exist(self):
        for name, _, _ in DEMOS:
            path = os.path.join(DEMO_DIR, f'{name}.html')
            self.assertTrue(os.path.exists(path), f'demo/{name}.html 不存在，请运行 python3 scripts/build_demos.py')

    def test_demo_html_matches_current_template(self):
        tmp = tempfile.mkdtemp()
        try:
            build_all(output_dir=tmp)
            for name, _, _ in DEMOS:
                fresh = os.path.join(tmp, f'{name}.html')
                committed = os.path.join(DEMO_DIR, f'{name}.html')
                with open(fresh, encoding='utf-8') as f:
                    fresh_text = f.read()
                with open(committed, encoding='utf-8') as f:
                    committed_text = f.read()
                self.assertEqual(
                    committed_text, fresh_text,
                    f'demo/{name}.html 已过期（模板或示例数据改过），请运行 python3 scripts/build_demos.py',
                )
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_demo_index_matches_sources(self):
        """demo/index.html 必须由 demo/index.json + 源数据重新生成后逐字一致。"""
        tmp = tempfile.mkdtemp()
        try:
            fresh = build_index(output_dir=tmp)
            committed = os.path.join(DEMO_DIR, 'index.html')
            with open(fresh, encoding='utf-8') as f:
                fresh_text = f.read()
            with open(committed, encoding='utf-8') as f:
                committed_text = f.read()
            self.assertEqual(committed_text, fresh_text,
                             'demo/index.html 已过期，请运行 python3 scripts/build_demos.py')
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_demo_sources_verify_clean(self):
        """示例数据本身必须能过 verify.py（0 错误 0 警告）。"""
        from scripts.verify import verify
        for name, data_file, config_file in DEMOS:
            with open(os.path.join(DEMO_DIR, 'sources', data_file), encoding='utf-8') as f:
                timeline = json.load(f)
            with open(os.path.join(DEMO_DIR, 'sources', config_file), encoding='utf-8') as f:
                config = json.load(f)
            r = verify(timeline, config)
            self.assertEqual(r['errors'], [], f'demo 数据 {data_file} 有错误: {r["errors"]}')
            self.assertEqual(r['warnings'], [], f'demo 数据 {data_file} 有警告（示例应保持干净）: {r["warnings"]}')


if __name__ == '__main__':
    unittest.main()
