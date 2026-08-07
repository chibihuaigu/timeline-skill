#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""preview_upload.py — 临时预览上传：把单文件 index.html 发布到免登录平台拿临时链接。

用法: python3 scripts/preview_upload.py <index.html 路径>
退出码: 0 = 至少一个平台成功 / 1 = 全部失败

平台（2026-08-08 实测可用）：
- htmlto.link（国内可达，游客链接保留 24 小时，免登录 API：POST /api/skill/deploy）
- previewship.com（国际，无 API，仅输出手动指引）

失败纪律：每平台最多尝试 2 次、单次超时 15 秒、总时限约 90 秒、失败不重试。
"""
import io
import json
import os
import sys
import time
import uuid
import urllib.request
import zipfile

BASE = 'https://htmlto.link'
TIMEOUT = 15
MAX_ATTEMPTS = 2
RETRY_INTERVAL = 5


def _http(method, url, data=None, headers=None, timeout=TIMEOUT, attempts=MAX_ATTEMPTS):
    """带重试的 HTTP 请求：失败重试 ≤2 次，超时 15 秒。"""
    last_err = None
    for i in range(attempts):
        if i > 0:
            time.sleep(RETRY_INTERVAL)
        try:
            body = data.encode() if isinstance(data, str) else data
            req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read()
        except Exception as e:  # 网络/超时/4xx 均走重试
            last_err = e
    raise RuntimeError(f'请求失败（重试 {attempts} 次后放弃）: {url} — {last_err}')


def _multipart(fields, files):
    """构造 multipart/form-data 请求体，返回 (body, content_type)。"""
    boundary = '----htmltolink' + uuid.uuid4().hex
    chunks = []
    for name, value in fields:
        chunks.append(f'--{boundary}\r\n'
                      f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                      f'{value}\r\n'.encode('utf-8'))
    for name, (filename, ctype, data) in files.items():
        chunks.append(f'--{boundary}\r\n'
                      f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                      f'Content-Type: {ctype}\r\n\r\n'.encode('utf-8') + data + b'\r\n')
    chunks.append(f'--{boundary}--\r\n'.encode('utf-8'))
    return b''.join(chunks), f'multipart/form-data; boundary={boundary}'


def upload_htmltolink(filepath):
    """htmlto.link 免登录上传（官方 POST /api/skill/deploy），
    返回 {'url':..., 'expires_at':...} 或抛 RuntimeError。"""
    filename = os.path.basename(filepath)
    title = filename.rsplit('.', 1)[0]
    with open(filepath, 'rb') as f:
        content = f.read()

    # 1. zip 打包单文件
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(filename, content)
    buf.seek(0)

    # 2. multipart 上传
    body, content_type = _multipart(
        fields=[('entry_file', filename), ('title', title)],
        files={'file': ('htmltolink-upload.zip', 'application/zip', buf.getvalue())},
    )
    _, resp = _http('POST', f'{BASE}/api/skill/deploy', data=body,
                    headers={'Content-Type': content_type})
    data = json.loads(resp)
    if not data.get('success'):
        raise RuntimeError(f'htmlto.link 部署失败: {data}')
    if not data.get('shareUrl'):
        raise RuntimeError('htmlto.link 响应缺少 shareUrl')

    expires_at = data.get('expiresAt')
    if not expires_at:
        expires_at = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() + 86400))

    return {'url': data['shareUrl'], 'expires_at': expires_at}


def verify_link(url):
    """实测链接可访问：HTTP 200 且页面含时间轴特征标记（<!DOCTYPE html> + TIMELINE_DATA）。"""
    try:
        req = urllib.request.Request(url, method='GET',
                                     headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            if resp.status != 200:
                return False
            html = resp.read().decode('utf-8', 'ignore')
            return '<!DOCTYPE html>' in html and 'TIMELINE_DATA' in html
    except Exception:
        return False


def format_report(links, failures):
    """固定汇报格式。"""
    lines = ['【临时预览】']
    if links:
        for i, link in enumerate(links, 1):
            lines.append(f'- 链接一：{link["url"]}（国内平台 · 24 小时 · 到期 {link["expires_at"]}）'
                         if i == 1 else
                         f'- 链接二：{link["url"]}（国际平台 · 24 小时 · 到期 {link["expires_at"]}）')
    else:
        lines.append('- 链接：无')
    lines.append('- 国际平台 previewship.com 需手动：打开 previewship.com/try 拖入 index.html 即可')
    for f in failures:
        lines.append(f'- 失败说明：{f}')
    lines.append('→ 链接 24 小时后失效，可随时重新生成')
    return '\n'.join(lines)


def main(argv):
    if len(argv) < 1:
        print('用法: preview_upload.py <index.html 路径>', file=sys.stderr)
        return 1
    filepath = argv[0]
    if not os.path.isfile(filepath):
        print(f'文件不存在: {filepath}', file=sys.stderr)
        return 1

    links = []
    failures = []

    # 平台一：htmlto.link（国内，自动）
    try:
        result = upload_htmltolink(filepath)
        # 实测链接（防传坏文件）
        if verify_link(result['url']):
            links.append(result)
        else:
            failures.append('htmlto.link 上传成功但链接实测不可访问（可能被拦截/审核中），未展示')
    except Exception as e:
        failures.append(f'htmlto.link 上传失败: {e}')

    # 平台二：previewship.com（国际，无 API，手动）
    print(format_report(links, failures))
    return 0 if links else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
