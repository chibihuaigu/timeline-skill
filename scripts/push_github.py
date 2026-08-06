# -*- coding: utf-8 -*-
"""push_github.py — 可选：把主题目录三文件推送到 GitHub（Contents API，不碰密码）

用法: python3 scripts/push_github.py --repo owner/repo [--dir <主题目录>]
token 从环境变量 GITHUB_TOKEN 读取（不落盘、不写代码库）。
"""
import argparse
import base64
import json
import os
import sys
import time
import urllib.request

FILES = ['timeline.json', 'config.json', 'index.html']


def _build_url(repo, path, api_base='https://api.github.com'):
    return f'{api_base}/repos/{repo}/contents/{path}'


def _http_request(url, method, token, body=None):
    req = urllib.request.Request(url, method=method)
    req.add_header('Authorization', f'token {token}')
    req.add_header('Accept', 'application/vnd.github+json')
    req.add_header('User-Agent', 'timeline-skill')
    if body is not None:
        req.add_header('Content-Type', 'application/json')
        req.data = json.dumps(body).encode('utf-8')
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return str(resp.status), resp.read().decode('utf-8')
    except urllib.error.HTTPError as e:
        return str(e.code), e.read().decode('utf-8', errors='replace')
    except Exception as e:
        return '0', str(e)


def push_files(repo, token, files, api_base='https://api.github.com'):
    """files: {仓库内路径: 本地文件路径}。返回 {"success": [...], "failed": [...]}"""
    success, failed = [], []
    for path, local in files.items():
        with open(local, 'rb') as f:
            content = base64.b64encode(f.read()).decode('utf-8')
        ok = False
        # GET+PUT 包进同一个重试循环：每轮先 GET 拿 sha（404 表示新文件）再 PUT。
        # 修复前 GET 只探一次，瞬时失败时 sha 拿不到，PUT 不带 sha 必 422，后续重试全白打
        for attempt in range(3):
            sha = None
            status, resp = _http_request(_build_url(repo, path, api_base), 'GET', token)
            if status == '200':
                try:
                    sha = json.loads(resp)['sha']
                except Exception:
                    sha = None
            body = {'message': f'update {path}', 'content': content}
            if sha:
                body['sha'] = sha
            status, resp = _http_request(_build_url(repo, path, api_base), 'PUT', token, body)
            if status.startswith('2'):
                ok = True
                break
            time.sleep(2)
        (success if ok else failed).append(path)
    return {'success': success, 'failed': failed}


def main():
    parser = argparse.ArgumentParser(description='推送时间线文件到 GitHub')
    parser.add_argument('--repo', required=True, help='格式 owner/repo')
    parser.add_argument('--dir', default='.', help='主题工作目录（默认当前目录）')
    args = parser.parse_args()
    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        sys.stderr.write('错误: 未设置 GITHUB_TOKEN 环境变量\n')
        sys.exit(1)
    files = {p: os.path.join(args.dir, p) for p in FILES}
    missing = [p for p, l in files.items() if not os.path.exists(l)]
    if missing:
        sys.stderr.write(f'错误: 缺少文件 {missing}\n')
        sys.exit(1)
    r = push_files(args.repo, token, files)
    print(f"成功: {len(r['success'])}, 失败: {len(r['failed'])}")
    for p in r['failed']:
        print(f'  失败: {p}')
    if r['failed']:
        sys.exit(1)


if __name__ == '__main__':
    main()
