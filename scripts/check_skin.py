#!/usr/bin/env python3
"""check_skin.py — 皮肤布局越界检查（SKIN-GUIDE §0 铁律的自动执行）

用法: python3 scripts/check_skin.py [html模板路径]
     不传参数则默认检查 /tmp/dual-template.html（调试模板）

原理：解析模板 <style> 内每个 `/* ===== SKIN: <name> */` 块，
把皮肤规则里的布局属性与原版（classic）同名元素逐项对比。
布局属性 = margin/padding/position/top/left/right/bottom/width/height/transform/font-size。

分级：
  WARNING  布局被改动（margin/padding/position/尺寸/字号/transform，非伪元素）——必须为 0
  INFO     伪元素尺寸/display/border 线宽与默认不同——确认是有意为之

退出码：0=无 WARNING / 1=发现 WARNING
"""
import re
import sys

LAYOUT_PROPS = [
    'margin', 'margin-top', 'margin-right', 'margin-bottom', 'margin-left',
    'padding', 'padding-top', 'padding-right', 'padding-bottom', 'padding-left',
    'position', 'top', 'right', 'bottom', 'left',
    'width', 'height', 'transform', 'font-size',
]

INFO_PROPS = ['display', 'border-top-width', 'border-right-width', 'border-bottom-width', 'border-left-width']

DEFAULT_TEMPLATE = '/tmp/dual-template.html'


def parse_rules(css_text):
    """把 CSS 文本解析为 [(selector, {prop: value}), ...]。去掉注释，跳过 @media 顶层块。"""
    css_text = re.sub(r'/\*.*?\*/', '', css_text, flags=re.S)
    rules = []
    i = 0
    n = len(css_text)
    while i < n:
        brace = css_text.find('{', i)
        if brace == -1:
            break
        selector = css_text[i:brace].strip()
        j = brace + 1
        depth = 1
        while j < n and depth > 0:
            if css_text[j] == '{':
                depth += 1
            elif css_text[j] == '}':
                depth -= 1
            j += 1
        decls = css_text[brace + 1:j - 1]
        i = j
        if selector.startswith('@'):
            continue
        props = {}
        for d in decls.split(';'):
            d = d.strip()
            if ':' in d:
                k, v = d.split(':', 1)
                props[k.strip().lower()] = v.strip()
        if selector and props:
            rules.append((selector, props))
    return rules


def element_key(selector):
    """从皮肤选择器中提取元素键：最后一个（含类的）选择器段 + 状态伪类。
    例：body.skin-newsprint .event-card.major:hover -> event-card.major:hover
        html[data-theme="dark"] body.skin-kraft .category-tag -> category-tag
    """
    sel = re.sub(r'\[[^\]]*\]', '', selector)
    sel = re.sub(r'::[\w-]+', '', sel)
    states = re.findall(r':([\w-]+)', sel)
    sel = re.sub(r':[\w-]+', '', sel)
    segments = sel.split()
    key = None
    for seg in reversed(segments):
        classes = [c for c in re.findall(r'\.([\w-]+)', seg) if not c.startswith('skin-')]
        if classes:
            key = '.'.join(classes)
            break
    if key and states:
        key += ':' + ':'.join(states)
    return key


def is_pseudo(selector):
    return '::' in selector


def expand_shorthand(prop, value):
    """展开 margin/padding 简写为四边；其余属性原样返回。"""
    if prop in ('margin', 'padding'):
        parts = value.split()
        n = len(parts)
        if n == 1:
            t = r = b = l = parts[0]
        elif n == 2:
            t, r = parts
            b = l = t
        elif n == 3:
            t, r, b = parts
            l = r
        else:
            t, r, b, l = parts[:4]
        return {f'{prop}-top': t, f'{prop}-right': r, f'{prop}-bottom': b, f'{prop}-left': l}
    return {prop: value}


def classic_expanded(classic_props):
    """原版规则属性集：展开 margin/padding 简写。"""
    out = {}
    for p, v in classic_props.items():
        out.update(expand_shorthand(p, v))
    return out


# 伪元素上的定位/尺寸属装饰层（不占文档流、不影响其他元素），归 INFO 人工确认
PSEUDO_LAYOUT = {'position', 'top', 'left', 'right', 'bottom', 'height', 'width', 'transform'}


def main(path):
    text = open(path, encoding='utf-8').read()
    m = re.search(r'<style[^>]*>(.*?)</style>', text, re.S)
    if not m:
        print('错误：找不到 <style> 区'); return 1
    css = m.group(1)

    # 定位各皮肤块
    skin_starts = [(m.start(), m.group(1)) for m in re.finditer(r'/\* ===== SKIN: ([\w-]+)', css)]
    if not skin_starts:
        print('警告：未找到任何 SKIN 块'); return 0

    classic_end = skin_starts[0][0]
    classic_rules = parse_rules(css[:classic_end])
    classic_map = {}
    classic_imp = {}  # key -> set(prop)：原版带 !important 的样式属性（布局属性除外）
    classic_glass = set()  # 原版带 backdrop-filter 的元素 key
    for sel, props in classic_rules:
        key = element_key(sel)
        if key:
            classic_map.setdefault(key, {})
            classic_map[key].update(props)
            for p, v in props.items():
                if v.rstrip().endswith('!important') and p not in LAYOUT_PROPS:
                    classic_imp.setdefault(key, set()).add(p)
            if any('backdrop-filter' in p for p in props):
                classic_glass.add(key)

    warnings = []
    infos = []
    # 皮肤块区间（用于游离规则检测）
    skin_spans = {}
    for idx, (pos, name) in enumerate(skin_starts):
        end = skin_starts[idx + 1][0] if idx + 1 < len(skin_starts) else len(css)
        skin_spans[name] = (pos, end)
    # ===== 游离皮肤规则检测：含 body.skin-x 的规则必须位于该皮肤块内，
    # 否则 check 不到布局越界（历史先例：455 行游离 kraft 规则）=====
    for sel, props in parse_rules(css):
        m = re.match(r'(?:html\[data-theme="dark"\])?\s*body\.skin-([\w-]+)', sel)
        if not m:
            continue
        skin = m.group(1)
        span = skin_spans.get(skin)
        if not span:
            continue
        # 精确匹配全部位置（防子串误报 + 同一 selector 可能在游离处和块内都出现）
        positions = [m.start() for m in re.finditer(r'(?<![\w-])' + re.escape(sel) + r'(?![\w-])', css)]
        if positions and not any(span[0] <= p <= span[1] for p in positions):
            warnings.append((skin, sel, '游离皮肤规则（在皮肤块外）', '—', '—'))
    for idx, (pos, name) in enumerate(skin_starts):
        end = skin_starts[idx + 1][0] if idx + 1 < len(skin_starts) else len(css)
        block = css[pos:end]
        for sel, props in parse_rules(block):
            key = element_key(sel)
            if not key or key.startswith('skin-'):
                continue
            classic = classic_map.get(key, {})
            classic_exp = classic_expanded(classic)
            for prop in LAYOUT_PROPS:
                if prop not in props:
                    continue
                pval = props[prop]
                for sp, sv in expand_shorthand(prop, pval).items():
                    cval = classic_exp.get(sp)
                    if cval is not None and cval == sv:
                        continue
                    if is_pseudo(sel) and sp in PSEUDO_LAYOUT:
                        infos.append((name, sel, sp, cval or '（原版未定义）', sv))
                    elif ':active' in sel and sp == 'transform':
                        # :active 瞬态按压反馈（松手即复原，物理反馈非布局，SKIN-GUIDE 允许）
                        infos.append((name, sel, sp, cval or '（原版未定义）', sv))
                    else:
                        warnings.append((name, sel, sp, cval or '（原版未定义）', sv))
            for prop in INFO_PROPS:
                if prop in props:
                    cval = classic.get(prop)
                    pval = props[prop]
                    if cval is None or cval != pval:
                        infos.append((name, sel, prop, cval or '（原版未定义）', pval))
            # ===== !important 覆盖检测：原版带 !important 的样式属性，皮肤覆盖必须同带 !important，
            # 否则原版会压掉皮肤（toc-link.active / disputed-tag 教训）=====
            imp = classic_imp.get(key, set())
            for prop, pval in props.items():
                if prop in LAYOUT_PROPS:
                    continue
                if prop in imp and not pval.rstrip().endswith('!important'):
                    warnings.append((name, sel, prop, '原版 !important（会被压掉）', pval))
            for prop in sorted(imp):
                if prop not in props:
                    infos.append((name, sel, prop, '原版 !important（皮肤未覆盖，确认是否自适应）', '—'))
            # ===== 玻璃残留检测：原版 backdrop-filter 元素，皮肤未覆盖背景（半透明残留会保留 blur）=====
            if key in classic_glass and 'background' not in props and 'background-color' not in props:
                infos.append((name, sel, 'backdrop-filter', '原版玻璃元素（皮肤未覆盖背景）', '—'))
        # ===== 深色块缺失检测：皮肤只写浅色，深色下皮肤浅色值会覆盖原版深色 =====
        if 'html[data-theme="dark"]' not in block:
            warnings.append((name, 'body.skin-' + name, '深色块', '缺失（深色下会亮屏）', '仅浅色'))

    print(f'检查文件: {path}')
    print(f'皮肤块: {[n for _, n in skin_starts]}')
    print()
    if infos:
        print('== INFO（确认是否有意为之） ==')
        for name, sel, prop, cval, pval in infos:
            print(f'  [{name}] {sel}\n      {prop}: 原版 {cval} -> 皮肤 {pval}')
        print()
    if warnings:
        print('== WARNING（布局越界，必须修复，见 SKIN-GUIDE §0） ==')
        for name, sel, prop, cval, pval in warnings:
            print(f'  [{name}] {sel}\n      {prop}: 原版 {cval} -> 皮肤 {pval}')
        print()
        print(f'共 {len(warnings)} 处 WARNING —— 未通过')
        return 1
    print(f'共 {len(warnings)} 处 WARNING —— 通过（无布局越界）')
    return 0


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TEMPLATE
    sys.exit(main(path))
