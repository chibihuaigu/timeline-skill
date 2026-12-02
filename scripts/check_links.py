# -*- coding: utf-8 -*-
"""check_links.py — 时间线链接体检（可达性分类，不判死）

用途：交付/更新时对 timeline.json 里所有 URL 做一次体检，把"可达 / 反爬 / 连接失败 /
疑似失效"分开，避免把网络问题误当成死链（或反过来）。

用法:
    python3 scripts/check_links.py <timeline.json> [--timeout 8] [--workers 10]

退出码:
    0 = 无"疑似失效"（404/410）
    1 = 存在疑似失效链接（仍需人工复核后才可判死）

设计依据（SKILL.md「链接实测纪律」）:
- 单次失败不算失效；404/410 也只是"疑似"，判死需多证据 + 人工确认
- 反爬（401/403/429）与连接超时属"未实测"，不得据此删来源
"""
import argparse
import json
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, urlparse

UA_DESKTOP = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")
UA_MOBILE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
             "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")

# 分类桶
OK = 'ok'                  # 2xx
BLOCKED = 'blocked'        # 401/403/429：反爬或限流，链接本身未必坏
MISSING = 'missing'        # 404/410：疑似失效，需人工确认
UNREACHABLE = 'unreachable'  # DNS/超时/SSL/连接中断


def encode_url(url):
    """仅编码非 ASCII 部分，保留已有 %XX 与 URL 结构字符。"""
    return quote(url, safe=":/?&=#%+@!$'()*,;~[]")


def classify(status=None, exc=None):
    """把一次请求结果映射到分类桶（纯函数，便于测试）。"""
    if exc is not None:
        return UNREACHABLE
    if status is None:
        return UNREACHABLE
    if 200 <= status < 300:
        return OK
    if status in (401, 403, 429):
        return BLOCKED
    if status in (404, 410):
        return MISSING
    # 5xx / 3xx 未跟随 / 其它：当作服务端暂时问题，不判死
    return BLOCKED


def fetch(url, timeout=8, mobile=False):
    """发一次 GET，返回 (status, exception)。异常不抛出，交给 classify。"""
    req = urllib.request.Request(encode_url(url), method='GET', headers={
        'User-Agent': UA_MOBILE if mobile else UA_DESKTOP,
        'Accept': 'text/html,application/xhtml+xml,image/*,*/*;q=0.8',
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, None
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as e:  # DNS / 超时 / SSL / 连接重置
        return None, e


def check_one(url, timeout=8):
    """两级判定：默认 UA 失败且疑似失效时，换移动端 UA 复核（对照实验）。"""
    status, exc = fetch(url, timeout=timeout)
    bucket = classify(status, exc)
    statuses = [status]
    if bucket == MISSING:
        status2, exc2 = fetch(url, timeout=timeout, mobile=True)
        statuses.append(status2)
        bucket = classify(status2, exc2)
    return {'url': url, 'bucket': bucket, 'statuses': statuses}


def control_ok(url, timeout=8):
    """对照组：同域名根路径是否可达，用于区分"站点挂了"与"页面没了"。"""
    p = urlparse(url)
    if not p.scheme or not p.netloc:
        return None
    status, exc = fetch(f'{p.scheme}://{p.netloc}/', timeout=timeout)
    return classify(status, exc)


def extract_urls(timeline):
    """收集所有 URL：events[].sources[].url + topic.image + topic.representative.url。"""
    entries = []  # (url, kind, level)
    for g in timeline.get('groups', []):
        for e in g.get('events', []):
            for s in e.get('sources', []) or []:
                u = s.get('url')
                if u:
                    entries.append((u, 'source', s.get('level')))
    topic = timeline.get('topic', {}) or {}
    if topic.get('image'):
        entries.append((topic['image'], 'image', None))
    rep = topic.get('representative') or {}
    if rep.get('url'):
        entries.append((rep['url'], 'representative', None))
    return entries


def summarize(entries, results):
    """汇总：不同 URL 数、分类计数、来源集中度（复用次数最高的 URL）。"""
    counts = {}
    for u, _, _ in entries:
        counts[u] = counts.get(u, 0) + 1
    buckets = {}
    for r in results:
        buckets[r['bucket']] = buckets.get(r['bucket'], 0) + 1
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:3]
    return {
        'entries': len(entries),
        'distinct': len(counts),
        'buckets': buckets,
        'top_reused': [{'url': u, 'times': n} for u, n in top if n > 1],
        'missing': [r for r in results if r['bucket'] == MISSING],
        'blocked': [r for r in results if r['bucket'] == BLOCKED],
        'unreachable': [r for r in results if r['bucket'] == UNREACHABLE],
    }


def main():
    ap = argparse.ArgumentParser(description='时间线链接体检（可达性分类，不判死）')
    ap.add_argument('timeline')
    ap.add_argument('--timeout', type=float, default=8)
    ap.add_argument('--workers', type=int, default=10)
    args = ap.parse_args()

    with open(args.timeline, encoding='utf-8') as f:
        timeline = json.load(f)
    entries = extract_urls(timeline)
    urls = list(dict.fromkeys(u for u, _, _ in entries))

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(lambda u: check_one(u, timeout=args.timeout), urls))

    s = summarize(entries, results)
    b = s['buckets']
    print(f"链接体检：{s['entries']} 条引用 / {s['distinct']} 个不同 URL")
    print(f"  可达 {b.get(OK, 0)} | 反爬或限流 {b.get(BLOCKED, 0)}（未判死） | "
          f"连接失败 {b.get(UNREACHABLE, 0)}（未判死） | 疑似失效 {b.get(MISSING, 0)}")

    if s['top_reused']:
        print("来源集中度（同一 URL 被多条事件复用）：")
        for t in s['top_reused']:
            print(f"  {t['times']} 次  {t['url'][:100]}")
        if s['top_reused'][0]['times'] * 2 > max(1, len(timeline.get('groups', []))):
            print("  [提示] 单一来源复用超过半数分组，来源多样性偏低")

    if s['missing']:
        print("疑似失效（仍须人工确认，见 SKILL「判死三步法」）：")
        for r in s['missing']:
            ctl = control_ok(r['url'], timeout=args.timeout)
            note = '域名正常，疑似页面已删' if ctl == OK else '域名也异常，可能是站点问题'
            print(f"  {r['statuses']}  {r['url'][:95]}  [{note}]")

    if s['blocked']:
        print("反爬或限流（换 UA 仍拒绝，属未实测，不得据此删来源）：")
        for r in s['blocked'][:10]:
            print(f"  {r['statuses']}  {r['url'][:95]}")

    if s['unreachable']:
        print("连接失败（网络受限/超时，属未实测，不得据此删来源）：")
        for r in s['unreachable'][:10]:
            print(f"  {r['url'][:95]}")

    return 1 if s['missing'] else 0


if __name__ == '__main__':
    sys.exit(main())
