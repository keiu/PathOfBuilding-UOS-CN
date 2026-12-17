# -*- coding: utf-8 -*-
"""
按 poedb 官方译名重写 I18n/zh_CN/Uniques.lua：
  - key 形如「传奇名, 基底名」：传奇名取 poedb，基底名取 I18n/zh_CN/Bases.lua
  - key 为纯传奇名：取 poedb
  - poedb 未收录的条目保留原译文
poedb 的 UniqueItems ID 常带版本数字后缀（aulsuprising1282），
因此同时建立「去尾数字」回退索引。
缺字按词级同义替换，避免重新生成字体。
"""
import os
import re
import sys
import json
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POEDB_JSON = os.path.join(ROOT, 'tools', 'data', 'poedb_uniques.json')
BASES_LUA = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN', 'Bases.lua')
UNIQUES_LUA = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN', 'Uniques.lua')
FONT_TGF = os.path.join(ROOT, 'runtime', 'SimpleGraphic', 'Fonts',
                        'Liberation Sans.tgf')

# 词级替换优先，字级兜底；替换字均已被字体覆盖
FIXES = {
    '轮回的梦魇': '轮回的噩梦',
    '碧影梦魇': '碧影噩梦',
    '青影梦魇': '青影噩梦',
    '赤影梦魇': '赤影噩梦',
    '无尽梦魇': '无尽噩梦',
    '梦魇': '噩梦',
    '鬣犬': '土狼',
    '缰绳': '绳索',
    '血谑': '血戏',
    '蹒跚': '摇晃',
    '恐惧之缶': '恐惧之罐',
    '菁华': '精华',
    '金珏': '金玉',
    '月岚': '月岭',
    '骤起狂岚': '骤起狂风',
    '奈可妲': '奈可达',
    '囚神杵': '囚神棍',
    '碎镞雨': '碎箭雨',
    '蹂躏': '践踏',
    '泯光': '灭光',
    '祭祀': '献祭',
    '苍空之翎': '苍空之羽',
    '水疱': '水泡',
    '苍蟒': '苍蛇',
    '蝮吻': '蛇吻',
    '禁锢': '禁固',
    '砥砺': '磨炼',
    '埃拉黛丝': '埃拉达丝',
    '灵魂甲胄': '灵魂铠甲',
    '禅意': '静心',
    '黯黑': '暗黑',
    '饕餮': '贪食',
    '入殓': '入敛',
    '箴言': '预言',
    '血肉帷幕': '血肉幕帐',
    '兀鸣': '突鸣',
    '呢喃': '低语',
    '遗孀': '寡妇',
    '先知之茗': '先知之茶',
    '夭马克': '乔马克',
    '伊芙班': '伊夫班',
}

PAIR_RE = re.compile(r'\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"')


def unescape(s):
    return s.replace('\\n', '\n').replace('\\t', '\t') \
            .replace('\\"', '"').replace('\\\\', '\\')


def q(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') \
            .replace('\n', '\\n') + '"'


def norm(s):
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]', '', s.lower())


def apply_fixes(s):
    for bad, good in FIXES.items():
        s = s.replace(bad, good)
    return s


def load_poedb():
    raw = json.load(open(POEDB_JSON, encoding='utf-8'))
    exact, stripped = {}, {}
    for ident, v in raw.items():
        zh = apply_fixes(v['zh'])
        exact[ident] = zh
        stripped.setdefault(re.sub(r'\d+$', '', ident), zh)
    return exact, stripped


def load_bases():
    s = open(BASES_LUA, encoding='utf-8').read()
    by_norm = {}
    for k, v in PAIR_RE.findall(s):
        by_norm.setdefault(norm(unescape(k)), unescape(v))
    return by_norm


def font_chars():
    t = open(FONT_TGF, encoding='utf-8', errors='ignore').read()
    return set(int(a, 16) for a in re.findall(r'U\+([0-9A-Fa-f]{4})', t))


def main():
    exact, stripped = load_poedb()
    bases = load_bases()
    have = font_chars()

    src = open(UNIQUES_LUA, encoding='utf-8').read()
    pairs = [(unescape(k), unescape(v)) for k, v in PAIR_RE.findall(src)]

    rows = []
    name_hit = 0
    base_hit = 0
    for key, old_zh in pairs:
        # 用 Bases.lua 的 key 集合识别「传奇名, 基底名」结构
        name_en, base_en = key, None
        if ', ' in key:
            n, b = key.rsplit(', ', 1)
            if norm(b) in bases:
                name_en, base_en = n, b

        po_zh = exact.get(norm(name_en)) or stripped.get(norm(name_en))
        if po_zh:
            name_hit += 1

        if base_en:
            base_zh = bases.get(norm(base_en))
            if base_zh:
                base_hit += 1
            else:
                base_zh = old_zh.rsplit('，', 1)[-1]
            if po_zh:
                name_zh = po_zh
            else:
                name_zh = old_zh.rsplit('，', 1)[0] if '，' in old_zh else old_zh
            new_zh = name_zh + '，' + base_zh
        else:
            new_zh = po_zh or old_zh
        rows.append((key, new_zh))

    # 输出前复核缺字
    missing = sorted({c for _, zh in rows for c in zh
                      if ord(c) >= 0x80 and ord(c) not in have})
    if missing:
        print('字体缺字:', [(c, hex(ord(c))) for c in missing])
        sys.exit(1)

    # 保留文件头尾注释
    header = src[:src.index('\n\t[')] if '\n\t[' in src else ''
    comments = [line for line in header.splitlines() if line.strip().startswith('--')]
    with open(UNIQUES_LUA, 'w', encoding='utf-8') as f:
        f.write('return {\n')
        for line in comments:
            f.write(line + '\n')
        for key, zh in rows:
            f.write('\t[%s] = %s,\n' % (q(key), q(zh)))
        f.write('}\n')

    print('词条:', len(rows), 'poedb 传奇名命中:', name_hit,
          'Bases 基底命中:', base_hit)
    print('缺字: 0')


if __name__ == '__main__':
    main()
