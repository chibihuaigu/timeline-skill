# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
from push_github import push_files, _build_url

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
        req.side_effect = [('500', 'err')] * 4
        r = push_files('chibi/repo', 'token', {'timeline.json': self.local},
                       api_base='https://api.github.com')
        self.assertEqual(r['success'], [])
        self.assertEqual(len(r['failed']), 1)
        self.assertEqual(req.call_count, 4)  # 1 次 GET 探 sha + 3 次 PUT 重试
