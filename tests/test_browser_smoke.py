# -*- coding: utf-8 -*-
"""浏览器冒烟测试（Playwright）。

覆盖模板 JS 行为：渲染 / XSS 转义 / modal 弹窗 / 筛选栏吸顶 / 吸底 TOC 透明 / 皮肤切换 / 分享图标 / footer 按钮可点。

运行方式：
    python3 tests/run_all_tests.py            # 自动发现
    .venv/bin/python -m unittest tests.test_browser_smoke -v   # 单独跑（venv 内）

依赖：playwright 库 + chromium 浏览器（缺失时自动跳过本模块，不影响其他测试）。
浏览器下载：.venv/bin/playwright install chromium
"""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))

try:
    from playwright.sync_api import sync_playwright
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False

from generate_html import generate_html

TEMPLATE = os.path.join(ROOT, 'templates', 'index_template.html')

SAMPLE_DATA = {
    'version': '1.0', 'mode': 'event',
    'topic': {'title': '测试主题', 'subtitle': '副标题', 'intro': '简介内容'},
    'groups': [
        {'label': '2022年2月24日', 'events': [
            {'time': '凌晨', 'category': '军事', 'star': True,
             'title': '事件A', 'content': '内容描述',
             'sources': [{'url': 'https://example.com/a', 'name': '示例来源', 'level': 1}]},
            {'time': '上午', 'category': '军事',
             'title': '事件B', 'content': '无来源事件', 'sources': []},
        ]},
        {'label': '2022年2月25日', 'events': [
            {'time': '晚上', 'category': '外交',
             'title': '事件C', 'content': '内容C',
             'sources': [{'url': 'https://example.com/c', 'name': '源C', 'level': 2}]},
        ]},
    ],
    'stats': [
        {'key': 'events', 'label': '事件数', 'value': '3 条',
         'sources': [{'url': 'https://example.com/s', 'name': '统计源', 'level': 1}]},
        {'key': 'multi', 'label': '多口径', 'value': 'X 与 Y 说法不一',
         'note': '来源A 称 X；来源B 称 Y'},
    ],
}

XSS_DATA = json.loads(json.dumps(SAMPLE_DATA))
XSS_DATA['groups'][0]['events'][0]['title'] = '<img src=x onerror="window.__XSS=1">'
XSS_DATA['groups'][0]['events'][1]['content'] = '<script>window.__XSS2=1</script>正文'
XSS_DATA['stats'][1]['note'] = '注""释<恶意>'

CONFIG = {'update': {'mode': 'manual'}, 'categories': {'军事': '#c0392b', '外交': '#2980b9'}}

TAGGED_DATA = {
    'version': '1.0', 'mode': 'event',
    'topic': {'title': '标签测试', 'subtitle': '副标题', 'intro': '简介内容'},
    'groups': [
        {'label': '2022年2月24日', 'events': [
            {'time': '凌晨', 'category': '军事', 'major': True, 'star': True,
             'tags': ['抖音', '理论', '争议话题', '额外'],
             'title': '事件A', 'content': 'A 内容[日期核验: 多源一致]',
             'sources': [{'url': 'https://example.com/a', 'name': '源A', 'level': 1}]},
            {'time': '上午', 'category': '军事', 'major': True,
             'tags': ['微博', '理论'],
             'title': '事件B', 'content': 'B 内容[日期核验: 多源一致]',
             'sources': [{'url': 'https://example.com/b', 'name': '源B', 'level': 1}]},
            {'time': '下午', 'category': '外交', 'major': False,
             'tags': ['抖音', '实验'],
             'title': '事件C', 'content': 'C 内容[日期核验: 多源一致]',
             'sources': [{'url': 'https://example.com/c', 'name': '源C', 'level': 1}]},
        ]},
    ],
    'stats': [],
}

TAGGED_CONFIG = {
    'update': {'mode': 'manual'},
    'categories': {'军事': '#c0392b', '外交': '#2980b9'},
    'facets': [
        {'name': '平台', 'values': ['抖音', '微博']},
        {'name': '性质', 'values': ['理论', '实验', '争议话题', '额外']},
    ],
}


def _launch(p):
    """启动浏览器；版本不匹配时 fallback 到本机已存在的任意 chromium 可执行文件。"""
    try:
        return p.chromium.launch()
    except Exception:
        pass
    import glob
    patterns = [
        os.path.expanduser('~/Library/Caches/ms-playwright/chromium-*/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing'),
        os.path.expanduser('~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell'),
    ]
    for pat in patterns:
        for exe in sorted(glob.glob(pat)):
            try:
                return p.chromium.launch(executable_path=exe)
            except Exception:
                continue
    raise RuntimeError('未找到可用的 chromium 浏览器，请运行 .venv/bin/playwright install chromium')


def _build_page(data, config=None):
    """用模板生成测试页，返回 (临时目录, html 路径)。"""
    tmp = tempfile.mkdtemp(prefix='timeline-smoke-')
    tl = os.path.join(tmp, 'tl.json')
    cfg = os.path.join(tmp, 'cfg.json')
    with open(tl, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    with open(cfg, 'w', encoding='utf-8') as f:
        json.dump(config or CONFIG, f, ensure_ascii=False)
    out = os.path.join(tmp, 'index.html')
    generate_html(tl, cfg, TEMPLATE, out)
    return tmp, 'file://' + out


@unittest.skipUnless(HAS_PLAYWRIGHT, 'playwright 库未安装（.venv/bin/pip install playwright），浏览器测试跳过')
class TestBrowserSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp_normal, cls.url_normal = _build_page(SAMPLE_DATA)
        cls.tmp_xss, cls.url_xss = _build_page(XSS_DATA)
        cls._pw = sync_playwright().start()
        cls.browser = _launch(cls._pw)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls._pw.stop()
        for tmp in (cls.tmp_normal, cls.tmp_xss):
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def _new_page(self, url):
        page = self.browser.new_page()
        page.goto(url)
        page.wait_for_timeout(300)
        return page

    def test_page_renders(self):
        page = self._new_page(self.url_normal)
        self.assertEqual(page.locator('.event-card').count(), 3)
        titles = page.locator('.event-title-text').all_text_contents()
        self.assertIn('事件A', titles)
        self.assertIn('事件B', titles)
        self.assertIn('事件C', titles)
        page.close()

    def test_tags_render_top3_and_data_attributes(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            card = page.locator('.event-card').first
            self.assertEqual(card.get_attribute('data-category'), '军事')
            self.assertEqual(json.loads(card.get_attribute('data-tags')), ['抖音', '理论', '争议话题', '额外'])
            self.assertEqual(card.locator('.event-tag').count(), 3)
            self.assertEqual(card.locator('.event-tag-more').text_content().strip(), '+1')
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_facet_panel_renders_and_toggles(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            toggle = page.locator('#facetToggle')
            self.assertEqual(toggle.count(), 1)
            toggle.click()
            panel = page.locator('#facetPanel')
            self.assertNotEqual(panel.evaluate('el => getComputedStyle(el).display'), 'none')
            self.assertIn('平台', panel.text_content())
            self.assertIn('性质', panel.text_content())
            self.assertGreaterEqual(panel.locator('[data-tag]').count(), 4)
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_no_facet_panel_without_tags(self):
        page = self._new_page(self.url_normal)
        self.assertEqual(page.locator('#facetToggle').count(), 0)
        page.close()

    def test_tag_filter_or_within_facet(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            page.locator('#facetToggle').click()
            page.locator('[data-tag="抖音"]').click()
            self.assertEqual(page.locator('.event-card:not(.hidden)').count(), 2)
            page.locator('[data-tag="微博"]').click()
            self.assertEqual(page.locator('.event-card:not(.hidden)').count(), 3)
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_tag_filter_and_across_facets(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            page.locator('#facetToggle').click()
            page.locator('[data-tag="抖音"]').click()
            page.locator('[data-tag="理论"]').click()
            titles = page.locator('.event-card:not(.hidden) .event-title-text').all_text_contents()
            self.assertEqual(titles, ['事件A'])
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_clear_tag_filters_restores_all(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            page.locator('#facetToggle').click()
            page.locator('[data-tag="抖音"]').click()
            self.assertLess(page.locator('.event-card:not(.hidden)').count(), 3)
            page.locator('#clearTagFilters').click()
            self.assertEqual(page.locator('.event-card:not(.hidden)').count(), 3)
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_search_and_tag_filter_combine(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            page.locator('#facetToggle').click()
            page.locator('[data-tag="微博"]').click()
            page.locator('#searchInput').fill('事件A')
            page.wait_for_timeout(100)
            self.assertEqual(page.locator('.event-card:not(.hidden)').count(), 0)
            page.locator('#searchInput').fill('事件B')
            page.wait_for_timeout(100)
            titles = page.locator('.event-card:not(.hidden) .event-title-text').all_text_contents()
            self.assertEqual(titles, ['事件B'])
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_category_and_tag_filter_combine(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            page.locator('.filter-btn[data-filter="军事"]').click()
            page.locator('#facetToggle').click()
            page.locator('[data-tag="理论"]').click()
            titles = page.locator('.event-card:not(.hidden) .event-title-text').all_text_contents()
            self.assertEqual(sorted(titles), ['事件A', '事件B'])
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_special_and_tag_filter_combine(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            page.locator('.filter-btn[data-filter="star"]').click()
            page.locator('#facetToggle').click()
            page.locator('[data-tag="抖音"]').click()
            self.assertEqual(page.locator('.event-card:not(.hidden) .event-title-text').all_text_contents(), ['事件A'])
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_active_tag_bar_removes_tag(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            page.locator('#facetToggle').click()
            page.locator('[data-tag="抖音"]').click()
            page.locator('.facet-panel-close').click()
            bar = page.locator('#activeTagBar')
            self.assertFalse(bar.is_hidden())
            self.assertIn('抖音', bar.text_content())
            bar.locator('.active-tag').click()
            page.wait_for_timeout(100)
            self.assertEqual(page.locator('.event-card:not(.hidden)').count(), 3)
            self.assertTrue(bar.is_hidden())
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_facet_panel_escape_and_outside_close(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            page.locator('#facetToggle').click()
            self.assertFalse(page.locator('#facetPanel').is_hidden())
            page.keyboard.press('Escape')
            self.assertTrue(page.locator('#facetPanel').is_hidden())
            self.assertEqual(page.locator('#facetToggle').get_attribute('aria-expanded'), 'false')
            page.locator('#facetToggle').click()
            page.mouse.click(10, 300)
            page.wait_for_timeout(100)
            self.assertTrue(page.locator('#facetPanel').is_hidden())
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_keyboard_navigation_resets_after_filter(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            page.keyboard.press('j')
            page.locator('#facetToggle').click()
            page.locator('[data-tag="微博"]').click()
            page.keyboard.press('j')
            outlines = page.evaluate("Array.from(document.querySelectorAll('.event-card.hidden')).map(c => c.style.outline)")
            self.assertTrue(all(o in ('', 'none') for o in outlines), '筛选变化后隐藏卡片仍保留键盘焦点轮廓')
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_facets_without_tags_no_button(self):
        tmp, url = _build_page(SAMPLE_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            self.assertEqual(page.locator('#facetToggle').count(), 0)
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_facet_panel_mobile_scrolled_hit_test(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self.browser.new_page(viewport={'width': 390, 'height': 844})
        page.goto(url)
        page.wait_for_timeout(300)
        try:
            page.evaluate('window.scrollTo(0, 900)')
            page.wait_for_timeout(200)
            page.locator('#facetToggle').click()
            page.wait_for_timeout(150)
            footer = page.locator('#clearTagFilters')
            box = footer.bounding_box()
            self.assertIsNotNone(box)
            hit = page.evaluate("""([x, y]) => {
                const el = document.elementFromPoint(x, y);
                return !!(el && el.closest('#facetPanel'));
            }""", [box['x'] + box['width'] / 2, box['y'] + box['height'] / 2])
            self.assertTrue(hit, '滚动状态下“清除筛选”被 TOC/悬浮按钮遮挡')
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_facet_panel_short_viewport_clamped(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self.browser.new_page(viewport={'width': 1280, 'height': 560})
        page.goto(url)
        page.wait_for_timeout(300)
        try:
            page.locator('#facetToggle').click()
            page.wait_for_timeout(150)
            box = page.locator('#facetPanel').bounding_box()
            self.assertLessEqual(box['y'] + box['height'], 560)
            page.locator('#facetPanel').evaluate('el => { el.scrollTop = el.scrollHeight; }')
            footer = page.locator('#clearTagFilters')
            fbox = footer.bounding_box()
            hit = page.evaluate("""([x, y]) => {
                const el = document.elementFromPoint(x, y);
                return !!(el && el.closest('#facetPanel'));
            }""", [fbox['x'] + fbox['width'] / 2, fbox['y'] + fbox['height'] / 2])
            self.assertTrue(hit, '短视口下“清除筛选”不可达')
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_all_resets_tag_filters(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self._new_page(url)
        try:
            page.locator('#facetToggle').click()
            page.locator('[data-tag="抖音"]').click()
            self.assertLess(page.locator('.event-card:not(.hidden)').count(), 3)
            page.locator('.filter-btn[data-filter="all"]').click()
            self.assertEqual(page.locator('.event-card:not(.hidden)').count(), 3)
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_facet_panel_mobile_no_overflow(self):
        tmp, url = _build_page(TAGGED_DATA, TAGGED_CONFIG)
        page = self.browser.new_page(viewport={'width': 390, 'height': 844})
        page.goto(url)
        page.wait_for_timeout(300)
        try:
            page.locator('#facetToggle').click()
            self.assertEqual(page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth'), 0)
            self.assertGreaterEqual(page.locator('#facetPanel [data-tag]').first.bounding_box()['height'], 44)
        finally:
            page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_disputed_filter_shows_only_disputed_events(self):
        """「争议」快速筛选：只显示 disputed 事件；无争议数据时不渲染按钮。"""
        data = json.loads(json.dumps(SAMPLE_DATA))
        data['groups'][0]['events'][0]['disputed'] = True
        data['groups'][0]['events'][0]['content'] = 'A 方称 X；B 方回应 Y'
        tmp, url = _build_page(data)
        page = None
        try:
            page = self._new_page(url)
            btn = page.locator('.filter-btn[data-filter="disputed"]')
            self.assertEqual(btn.count(), 1, '有争议事件时应渲染「争议」筛选按钮')
            btn.click()
            page.wait_for_timeout(100)
            titles = page.locator('.event-card:not(.hidden) .event-title-text').all_text_contents()
            self.assertEqual(titles, ['事件A'], '「争议」筛选应只显示 disputed 事件')
            self.assertIn('争议事件', page.locator('#filterResult').text_content())
        finally:
            if page:
                page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

        # 无争议数据：不渲染死按钮
        page2 = self._new_page(self.url_normal)
        try:
            self.assertEqual(page2.locator('.filter-btn[data-filter="disputed"]').count(), 0)
        finally:
            page2.close()

    def test_search_highlight_does_not_execute_or_corrupt(self):
        """搜索高亮只操作文本节点，不能把转义文本重新当 HTML 解析。"""
        page = self._new_page(self.url_xss)
        try:
            page.locator('#searchInput').fill('img')
            page.wait_for_timeout(150)
            self.assertFalse(page.evaluate('window.__XSS !== undefined'), '搜索高亮触发了 XSS')
            self.assertEqual(page.locator('.star-badge').count(), 1, '搜索破坏了星标徽章')
            page.locator('#searchInput').fill('')
            page.wait_for_timeout(100)
            titles = page.locator('.event-title-text').all_text_contents()
            self.assertTrue(any('<img' in t for t in titles), '清空搜索后原文被破坏')
        finally:
            page.close()

    def test_xss_escaped(self):
        """注入的脚本不得执行，恶意内容渲染为纯文本。"""
        page = self._new_page(self.url_xss)
        self.assertFalse(page.evaluate('window.__XSS !== undefined'), 'XSS 脚本被注入执行')
        self.assertFalse(page.evaluate('window.__XSS2 !== undefined'), 'XSS 脚本被注入执行')
        # 恶意标题渲染为纯文本（含 <img 字面量），且无注入元素
        titles = page.locator('.event-title-text')
        found = False
        for i in range(titles.count()):
            txt = titles.nth(i).text_content()
            if '<img' in txt:
                found = True
                self.assertEqual(titles.nth(i).locator('img').count(), 0, '注入的 img 元素被执行')
                break
        self.assertTrue(found, '未找到恶意标题（转义可能失效）')
        # note 属性注入被转义：弹窗数据安全（data-note 值含引号不破坏属性）
        badge = page.locator('.bio-badge[data-note]').first
        self.assertIsNotNone(badge.get_attribute('data-note'))
        page.close()

    def test_modal_opens_visible(self):
        """点击"数据来源与方法论"→ 弹窗真正可见（opacity=1，防透明 bug 回归）。"""
        page = self._new_page(self.url_normal)
        page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
        page.wait_for_timeout(300)
        page.locator('.footer-link-btn').click()
        page.wait_for_timeout(500)  # 等 opacity 动画
        modal = page.locator('#methodologyModal')
        self.assertIn('active', modal.get_attribute('class') or '')
        self.assertEqual(modal.evaluate('el => getComputedStyle(el).opacity'), '1')
        page.close()

    def test_toolbar_sticky_triggered_at_top(self):
        """筛选栏滑到视口顶才吸顶（修复提前吸顶回归）。"""
        page = self._new_page(self.url_normal)
        tb = page.locator('#mainToolbar')
        anchor = tb.evaluate('el => el.getBoundingClientRect().top')
        page.evaluate('window.scrollTo(0, 0)')
        stuck_at = None
        for y in range(0, int(anchor) + 200, 10):
            page.evaluate(f'window.scrollTo(0, {y})')
            page.wait_for_timeout(10)
            if page.evaluate('document.getElementById("mainToolbar").classList.contains("is-stuck")'):
                stuck_at = y
                break
        self.assertIsNotNone(stuck_at, '吸顶未触发')
        self.assertLessEqual(abs(stuck_at - anchor), 60, f'吸顶过早：触发点 {stuck_at}，实际位置 {anchor}')
        page.close()

    def test_toc_stuck_transparent_all_skins(self):
        """吸底 TOC 容器在全部皮肤下透明（防纸色条回归）。"""
        page = self._new_page(self.url_normal)
        page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
        page.wait_for_timeout(400)
        for skin in ['skin-glacier', 'skin-kraft', 'skin-newsprint', 'skin-neumorph']:
            page.evaluate(f"document.body.className = '{skin}'")
            page.wait_for_timeout(200)
            bg = page.evaluate("getComputedStyle(document.querySelector('.toc.toc-stuck')).backgroundColor")
            self.assertEqual(bg, 'rgba(0, 0, 0, 0)', f'{skin} 吸底 TOC 不透明: {bg}')
        page.close()

    def test_skin_switch_changes_theme(self):
        page = self._new_page(self.url_normal)
        page.evaluate("document.body.className = 'skin-newsprint'")
        page.wait_for_timeout(200)
        self.assertEqual(page.evaluate('document.body.className'), 'skin-newsprint')
        bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
        self.assertNotEqual(bg, 'rgba(0, 0, 0, 0)')
        page.close()

    def test_share_icon_is_svg(self):
        """分享按钮是标准 SVG 图标（无 emoji 🔗 回归）。"""
        page = self._new_page(self.url_normal)
        btn = page.locator('.sticky-btns .ctrl-btn').nth(2)
        self.assertEqual(btn.locator('svg').count(), 1)
        self.assertNotIn('🔗', btn.text_content())
        page.close()

    def test_topic_overview_renders_and_hides(self):
        """有 overview 数据时渲染概览区块；无数据时容器隐藏（不破坏布局）。"""
        # 无 overview → 隐藏
        page = self._new_page(self.url_normal)
        ov = page.locator('#topicOverview')
        self.assertEqual(ov.evaluate('el => getComputedStyle(el).display'), 'none')
        page.close()
        # 带 overview → 渲染条目
        data = json.loads(json.dumps(SAMPLE_DATA))
        data['topic']['overview'] = [
            {'label': '阶段一', 'text': '概述内容一'},
            {'label': '阶段二', 'text': '概述内容二'},
        ]
        tmp, url = _build_page(data)
        page2 = None
        try:
            page2 = self._new_page(url)
            ov2 = page2.locator('#topicOverview')
            self.assertEqual(ov2.locator('.topic-overview-item').count(), 2)
            self.assertIn('阶段一', ov2.text_content())
        finally:
            if page2:
                page2.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_representative_renders_and_hides(self):
        """有 representative 渲染横条；无数据时隐藏。"""
        # 无 representative → 隐藏（SAMPLE_DATA 默认无）
        page = self._new_page(self.url_normal)
        rep = page.locator('#topicRepresentative')
        self.assertEqual(rep.evaluate('el => getComputedStyle(el).display'), 'none')
        page.close()
        # 带 representative → 渲染链接 + 标注
        data = json.loads(json.dumps(SAMPLE_DATA))
        data['topic']['representative'] = {
            'type': 'video', 'url': 'https://www.bilibili.com/video/BV1test',
            'label': '正太扭腰舞蹈原视频', 'login': 'required', 'remote': True}
        tmp, url = _build_page(data)
        page2 = None
        try:
            page2 = self._new_page(url)
            rep2 = page2.locator('#topicRepresentative')
            self.assertNotEqual(rep2.evaluate('el => getComputedStyle(el).display'), 'none')
            link = rep2.locator('.topic-representative-link')
            self.assertEqual(link.get_attribute('href'), 'https://www.bilibili.com/video/BV1test')
            self.assertIn('正太扭腰舞蹈原视频', link.text_content())
            self.assertIn('需登录可看', rep2.text_content())
            self.assertIn('海外平台', rep2.text_content())
        finally:
            if page2:
                page2.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_representative_music_uses_play_mark(self):
        """music 类型使用 🎵 标记。"""
        data = json.loads(json.dumps(SAMPLE_DATA))
        data['topic']['representative'] = {
            'type': 'music', 'url': 'https://music.163.com/song/1',
            'label': '原曲', 'login': 'free'}
        tmp, url = _build_page(data)
        page = None
        try:
            page = self._new_page(url)
            link = page.locator('#topicRepresentative .topic-representative-link')
            self.assertIn('🎵', link.text_content())
            self.assertNotIn('需登录可看', page.locator('#topicRepresentative').text_content())
        finally:
            if page:
                page.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def test_footer_button_not_covered(self):
        """footer 按钮不被吸底 TOC 遮挡（elementFromPoint 命中按钮本身）。"""
        page = self._new_page(self.url_normal)
        page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
        page.wait_for_timeout(400)
        hit = page.evaluate("""() => {
            const btn = document.querySelector('.footer-link-btn');
            const r = btn.getBoundingClientRect();
            const el = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2);
            return el === btn || (el && el.closest && el.closest('button') === btn);
        }""")
        self.assertTrue(hit, 'footer 按钮被其他元素遮挡')
        page.close()


if __name__ == '__main__':
    unittest.main()
