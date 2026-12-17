# -*- coding: utf-8 -*-
"""从 poedb Unique_item 中英文页面提取英中词缀模板对照。"""
import html as htmlmod
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
US = os.path.join(ROOT, 'tools', '_poedb_unique_item_us.html')
CN = os.path.join(ROOT, 'tools', '_poedb_unique_item.html')

ID_RE = re.compile(r'data-hover="\?s=Data%5CUniqueItems%2F([A-Za-z0-9_]+)"')
MOD_RE = re.compile(r'<div class="explicitMod">(.*?)</div>', re.S)
VALUE_RE = re.compile(r'<span class=[\'"]mod-value[\'"]>(.*?)</span>', re.S)


def clean_mod(fragment):
    values = []
    # 先展开 mod-value 内的 ndash 子 span，避免出现嵌套 </span>
    fragment = re.sub(r'<span class=[\'"]ndash[\'"]>(.*?)</span>', r'\1', fragment, flags=re.S)

    def repl(m):
        values.append(htmlmod.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip())
        return '{%d}' % (len(values) - 1)

    text = VALUE_RE.sub(repl, fragment)
    text = htmlmod.unescape(re.sub(r'<[^>]+>', '', text))
    text = re.sub(r'\s+', ' ', text).strip()
    return text, values


def parse_page(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    out = {}
    for block in text.split('<div class="d-flex border-top rounded">')[1:]:
        m = ID_RE.search(block)
        if not m:
            continue
        ident = m.group(1)
        mods = [clean_mod(m.group(1))[0] for m in MOD_RE.finditer(block)]
        out.setdefault(ident, mods)
    return out


def norm_template(text):
    """把模板归一化为比较键；占位符编号按首次出现顺序重排。"""
    mapping = {}

    def ph(m):
        tok = m.group(0)
        if tok not in mapping:
            mapping[tok] = '{%d}' % len(mapping)
        return mapping[tok]

    s = re.sub(r'\{[^{}]*\}', ph, text)
    # poedb 把正负号放进 mod-value，PoB 模板把符号留在占位符外；比对时统一去掉
    s = re.sub(r'[+-]\{', '{', s)
    s = s.replace('—', '-').replace('–', '-').lower()
    s = re.sub(r'\s+', ' ', s)
    return re.sub(r'\s*([,.:;])\s*', r'\1', s).strip()


def concrete_to_template(text):
    """把具体数值词缀转成 {0}/{1} 模板，供 poedb 对照。"""
    index = [0]
    pattern = re.compile(
        r'\(\s*[-+]?[\d.]+\s*-\s*[-+]?[\d.]+\s*\)|[-+]?\d+(?:\.\d+)?')

    def repl(m):
        tok = m.group(0)
        sign = '' if tok.startswith('(') else (tok[0] if tok[0] in '+-' else '')
        res = '{%d}' % index[0]
        index[0] += 1
        return sign + res

    return pattern.sub(repl, text)


def build_mapping():
    us, cn = parse_page(US), parse_page(CN)
    mapping = {}
    for ident in sorted(set(us) & set(cn)):
        en_mods, zh_mods = us[ident], cn[ident]
        if len(en_mods) != len(zh_mods):
            continue
        for en, zh in zip(en_mods, zh_mods):
            if not en or not zh:
                continue
            key = norm_template(en)
            if key not in mapping:
                mapping[key] = zh
    return mapping


if __name__ == '__main__':
    d = build_mapping()
    print('poedb Unique 对照模板:', len(d))
    for k in list(d)[:8]:
        print(repr(k), '->', repr(d[k]))
