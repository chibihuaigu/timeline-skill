# -*- coding: utf-8 -*-
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import preview_upload

SAMPLE_HTML = '<!DOCTYPE html><html><head><title>测试时间轴</title></head><body><h1>测试</h1></body></html>'


def make_file():
    tmp = tempfile.mkdtemp(prefix='preview-test-')
    p = os.path.join(tmp, 'index.html')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(SAMPLE_HTML)
    return tmp, p


class FakeResponse:
    def __init__(self, status, body):
        self.status = status
        self._body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.headers = {'Content-Type': 'application/json'}

    def read(self, n=None):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class TestUploadHtmltolink(unittest.TestCase):
    def test_success_returns_url_and_expiry(self):
        """官方 /api/skill/deploy 成功后返回 url 和到期时间。"""
        calls = []

        def fake_urlopen(req, timeout=None):
            calls.append((req.method, req.full_url, req.data, timeout))
            if req.full_url.endswith('/api/skill/deploy') and req.method == 'POST':
                return FakeResponse(200, {'success': True, 'shareUrl': 'https://htmlto.link/temp_abc1234',
                                          'expiresAt': '2026-08-09T00:00:00.000Z',
                                          'versionNo': 1})
            raise AssertionError('unexpected: ' + req.full_url)

        tmp, p = make_file()
        with mock.patch('urllib.request.urlopen', side_effect=fake_urlopen):
            result = preview_upload.upload_htmltolink(p)
        self.assertEqual(result['url'], 'https://htmlto.link/temp_abc1234')
        self.assertIn('expires_at', result)
        self.assertGreaterEqual(len(calls), 1)
        method, full_url, body, timeout = calls[0]
        self.assertIsInstance(body, bytes)
        self.assertIn(b'name="entry_file"', body)
        self.assertIn(b'name="file"', body)
        self.assertEqual(timeout, 15)

    def test_failure_retries_twice_then_gives_up(self):
        """上传请求持续失败 → 重试 ≤2 次后放弃，抛异常。"""
        tmp, p = make_file()
        with mock.patch('urllib.request.urlopen', side_effect=OSError('net down')):
            with self.assertRaises(RuntimeError) as ctx:
                preview_upload.upload_htmltolink(p)
        self.assertIn('htmlto.link', str(ctx.exception))

    def test_main_success_exit0(self):
        """成功路径：退出码 0，输出含国内平台/24 小时/到期时间标注。"""
        def fake_urlopen(req, timeout=None):
            if req.full_url.endswith('/api/skill/deploy') and req.method == 'POST':
                return FakeResponse(200, {'success': True, 'shareUrl': 'https://htmlto.link/temp_abc1234',
                                          'expiresAt': '2026-08-09T00:00:00.000Z',
                                          'versionNo': 1})
            return FakeResponse(200, '<!DOCTYPE html><html><head><title>index</title></head>'
                                     '<body><script>window.TIMELINE_DATA = {};</script></body></html>')

        tmp, p = make_file()
        with mock.patch('urllib.request.urlopen', side_effect=fake_urlopen):
            with mock.patch('sys.stdout', new_callable=io.StringIO) as out:
                code = preview_upload.main([p])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn('htmlto.link', text)
        self.assertIn('国内平台', text)
        self.assertIn('24 小时', text)
        self.assertIn('到期', text)

    def test_main_failure_exit1(self):
        """全部失败：退出码 1，输出失败说明（不无限重试）。"""
        tmp, p = make_file()
        with mock.patch('urllib.request.urlopen', side_effect=OSError('net down')):
            with mock.patch('sys.stdout', new_callable=io.StringIO) as out:
                code = preview_upload.main([p])
        self.assertEqual(code, 1)
        self.assertIn('失败', out.getvalue())


if __name__ == '__main__':
    unittest.main()
