# -*- coding: utf-8 -*-
"""把内脏（Viscera）物品名写入 I18n/zh_CN/Bases.lua。

译名来源：https://poedb.tw/cn/Viscera（中文）与 /us/Viscera（英文）配对。
规则：
  * Lesser X -> 次级<X中文>
  * Greater X -> 高级<X中文>
  * 名称末尾的 1/2/3 等编号原样保留
数据来自 src/Data/Viscera.lua 的 441 条配置（437 个去重显示名），
只写词典，不改自动生成的数据文件。

运行：python tools/add_viscera_names.py
"""
import html
import os
import re
import urllib.request

from i18n_dict import append_entries

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VISCERA = os.path.join(ROOT, 'src', 'Data', 'Viscera.lua')
CACHE_CN = os.path.join(os.path.dirname(__file__), '_poedb_viscera_cn.html')
CACHE_EN = os.path.join(os.path.dirname(__file__), '_poedb_viscera_en.html')
URLS = {'cn': ('https://poedb.tw/cn/Viscera', CACHE_CN),
        'en': ('https://poedb.tw/us/Viscera', CACHE_EN)}


def fetch(lang):
    url, path = URLS[lang]
    if not os.path.exists(path) or os.path.getsize(path) < 10000:
        print('下载', url)
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        data = urllib.request.urlopen(req, timeout=60).read()
        with open(path, 'wb') as fh:
            fh.write(data)
    return open(path, encoding='utf-8', errors='replace').read()


def poedb_pairs(lang):
    text = fetch(lang)
    out = {}
    pattern = r'<a class="whiteitem Viscera"[^>]*href="([^"]+)"[^>]*>(.*?)</a>'
    for slug, name in re.findall(pattern, text, re.S):
        name = html.unescape(re.sub(r'<[^>]+>', '', name)).strip()
        if name:
            out.setdefault(slug, name)
    return out


def main():
    en_slugs = poedb_pairs('en')
    cn_slugs = poedb_pairs('cn')
    by_en = {name: cn_slugs[slug] for slug, name in en_slugs.items() if slug in cn_slugs}

    text = open(VISCERA, encoding='utf-8').read()
    blocks = re.findall(r'\[\[\n(.*?)\n\]\]', text, re.S)
    full_names = sorted(set(b.split('\n')[0] for b in blocks))

    translations = {}
    missing = []
    for name in full_names:
        prefix = ''
        rest = name
        for word, zh in (('Lesser ', '次级'), ('Greater ', '高级')):
            if rest.startswith(word):
                prefix, rest = zh, rest[len(word):]
                break
        match = re.search(r'\s(\d+)$', rest)
        number = (' ' + match.group(1)) if match else ''
        if match:
            rest = rest[:match.start()]
        zh_base = by_en.get(rest)
        if zh_base is None:
            missing.append(name)
            continue
        # 保留官方译文字样；缺字由重新生成字体包解决
        translations[name] = prefix + zh_base + number

    if missing:
        raise RuntimeError('poedb 缺少译名: ' + ', '.join(missing))

    def lua_escape(s):
        return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')

    lines = ['\t-- 内脏物品 Viscera（译名参考 poedb.tw/cn/Viscera；Greater=高级 Lesser=次级）']
    for name in full_names:
        lines.append('\t["%s"] = "%s",' % (lua_escape(name), lua_escape(translations[name])))
    count = append_entries('bases', lines)
    print('Viscera 显示名:', len(full_names), '写入词条:', count)


if __name__ == '__main__':
    main()
