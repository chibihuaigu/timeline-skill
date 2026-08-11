# -*- coding: utf-8 -*-
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
from push_github import push_files, _build_url, main as push_github_main

class TestPushGithub(unittest.TestCase):
    def setUp(self):
        fd, self.local = tempfile.mkstemp(suffix='.json')
        with os.fdopen(fd, 'wb') as f:
            f.write(b'{}')

    def tearDown(self):
        os.unlink(self.local)

    def test_build_url(self):
        self.assertEqual(
            _build_url('chibi/repo', 'timeline.json'),
            'https://api.github.com/repos/chibi/repo/contents/timeline.json')

    @mock.patch('push_github._http_request')
    def test_push_success(self, req):
        # 第一次 GET 返回 404（文件不存在）→ 第二次 PUT 返回 200
        req.side_effect = [
            ('404', '{"message":"Not Found"}'),
            ('200', '{"content":{}}'),
        ]
        r = push_files('chibi/repo', 'token', {'timeline.json': self.local},
                       api_base='https://api.github.com')
        self.assertEqual(r['success'], ['timeline.json'])
        self.assertEqual(r['failed'], [])

    @mock.patch('push_github._http_request')
    def test_push_failure_retries(self, req):
        req.side_effect = [('500', 'err')] * 6
        r = push_files('chibi/repo', 'token', {'timeline.json': self.local},
                       api_base='https://api.github.com')
        self.assertEqual(r['success'], [])
        self.assertEqual(len(r['failed']), 1)
        self.assertEqual(req.call_count, 6)  # 3 轮重试 ×（GET 探 sha + PUT）

    def test_main_missing_token_exits(self):
        """未设置 GITHUB_TOKEN 时 main 报错退出（退出码 1）。"""
        import io
        with mock.patch.dict('os.environ', {}, clear=True):
            with mock.patch.object(sys, 'argv', ['push_github.py', '--repo', 'a/b', '--dir', '.']):
                with mock.patch('sys.stderr', new_callable=io.StringIO) as err:
                    with self.assertRaises(SystemExit) as ctx:
                        push_github_main()
        self.assertEqual(ctx.exception.code, 1)
        self.assertIn('GITHUB_TOKEN', err.getvalue())

    @mock.patch('push_github._http_request')
    def test_push_existing_file_sends_sha(self, req):
        # GET 200 返回 sha → PUT 请求 body 必须带 sha
        req.side_effect = [
            ('200', '{"sha":"abc123","content":{}}'),
            ('200', '{"content":{}}'),
        ]
        r = push_files('chibi/repo', 'token', {'timeline.json': self.local},
                       api_base='https://api.github.com')
        self.assertEqual(r['success'], ['timeline.json'])
        self.assertEqual(r['failed'], [])
        put_call = req.call_args_list[1]
        self.assertEqual(put_call[0][1], 'PUT')
        self.assertEqual(put_call[0][3]['sha'], 'abc123')

    @mock.patch('push_github._http_request')
    def test_push_get_transient_error_retries_then_success(self, req):
        # 模拟 GitHub 真实行为：GET 瞬时失败拿不到 sha → PUT 无 sha 必 422；
        # 修复后重试轮会重新 GET 拿到 sha → PUT 带 sha 成功。
        # 修复前：GET 只探一次，之后 3 次 PUT 全无 sha 全 422 → 全部失败白打重试。
        n = [0]

        def fake_request(url, method, token, body=None):
            n[0] += 1
            if method == 'GET' and n[0] == 1:
                return ('0', 'network error')  # 第 1 轮 GET 瞬时失败
            if method == 'GET':
                return ('200', '{"sha":"abc123"}')
            if method == 'PUT' and (body is None or 'sha' not in body):
                return ('422', 'sha not supplied')
            return ('200', '{"content":{}}')

        req.side_effect = fake_request
        r = push_files('chibi/repo', 'token', {'timeline.json': self.local},
                       api_base='https://api.github.com')
        self.assertEqual(r['success'], ['timeline.json'])
        self.assertEqual(r['failed'], [])
        put_call = req.call_args_list[3]
        self.assertEqual(put_call[0][1], 'PUT')
        self.assertEqual(put_call[0][3]['sha'], 'abc123')
