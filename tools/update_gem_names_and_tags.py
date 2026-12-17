# -*- coding: utf-8 -*-
"""
按 poedb 国服 Gem 页面核对并更新：
  1. 技能石名称（src/Modules/I18n/zh_CN/Gems.lua 中的英文 gem 名 -> 中文名）
  2. 宝石 tagString 整行（Attack, AoE, Melee... -> 攻击，效果区域，近战...）
  3. 单独的标签词（AoE -> 效果区域 等），统一为 poedb 用词
  4. Gem tooltip 的两条静态提示（Legacy Gem / 仅存在于标准联盟）

同时输出核对明细 tools/data/gem_names_check.json。

运行：python tools/update_gem_names_and_tags.py
"""
import collections
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_gem_descriptions as gd
from i18n_dict import ROOT

HTML_PATH = gd.HTML_PATH
GEMS_I18N = os.path.join(gd.DICT_DIR, 'Gems.lua')
DATA_PATH = os.path.join(ROOT, 'tools', 'data', 'gem_names_check.json')

TAG_RE = re.compile(r'<a class="GemTags"[^>]*href="([^"]+)"[^>]*>([^<]+)</a>')
ENTRY_RE = re.compile(r'\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"')

STATIC_UI = {
    'Legacy Gem': '旧版宝石',
    'Gem only exists in Standard League': '该宝石仅存在于标准联盟',
}


def read_tags_by_slug():
    raw = open(HTML_PATH, encoding='utf-8', errors='replace').read()
    result = collections.defaultdict(list)
    tagdict = collections.defaultdict(collections.Counter)
    for m in gd.CARD_RE.finditer(raw):
        slug = gd.unquote(html.unescape(m.group(1))).strip()
        tags = [(html.unescape(a).strip(), html.unescape(b).strip())
                for a, b in TAG_RE.findall(m.group(4))]
        result[slug].extend(tags)
        for en, zh in tags:
            tagdict[en][zh] += 1
    return result, tagdict


def most_common(counter):
    return counter.most_common(1)[0][0] if counter else None


def read_existing_entries():
    text = open(GEMS_I18N, encoding='utf-8').read()
    entries = ENTRY_RE.findall(text)
    header = text[:text.index('return {')] if 'return {' in text else '-- Path of Building - I18n dictionary: 技能石与技能标签\n\n'
    return header, entries


def main():
    cards = gd.read_cards()
    gems = gd.read_pob_gems()
    tags_by_slug, tagdict = read_tags_by_slug()
    by_slug, by_norm = gd.make_index(cards)

    name_map = {}
    tag_string_map = {}
    name_diff = []
    missing_tags = collections.defaultdict(int)

    for gem in gems:
        name = gem['name']
        hits = gd.lookup_card(name, by_slug, by_norm)
        if not hits:
            continue
        zh_name = gd.fix_font(most_common(collections.Counter(h['name'] for h in hits)))
        name_map[name] = zh_name

        ts = gem.get('tagString', '')
        if not ts:
            continue
        tokens = [t.strip() for t in ts.split(',')]

        # 优先使用当前宝石对应 poedb 卡片的标签译法，缺的再回退到全站标签表。
        card_tags = {}
        for card in hits:
            for en, zh in tags_by_slug.get(card['slug'], []):
                card_tags[en] = zh
        parts = []
        for token in tokens:
            zh = card_tags.get(token)
            if not zh and tagdict.get(token):
                zh = most_common(tagdict[token])
            if not zh:
                missing_tags[token] += 1
                zh = token
            parts.append(gd.fix_font(zh))
        tag_string_map[ts] = '，'.join(parts)

    # 单独标签词：按 poedb 全站出现次数最多的译法统一。
    tag_map = {}
    for en, counter in tagdict.items():
        tag_map[en] = gd.fix_font(most_common(counter))

    header, entries = read_existing_entries()
    old = dict(entries)
    for name, zh in name_map.items():
        if old.get(name) != zh:
            name_diff.append({'name': name, 'old': old.get(name), 'new': zh})

    all_new = {}
    all_new.update(tag_map)
    all_new.update(tag_string_map)
    all_new.update(name_map)
    all_new.update(STATIC_UI)

    # 同名 key 全部改成最终值，然后只保留第一次出现，避免 Lua 表后出现覆盖前的旧值。
    final_entries = []
    seen = set()
    for key, _ in entries:
        if key in seen:
            continue
        seen.add(key)
        final_entries.append((key, all_new.get(key, old.get(key, ''))))
    for key in sorted(all_new):
        if key not in seen:
            final_entries.append((key, all_new[key]))

    lines = [header.rstrip(), 'return {']
    for key, value in final_entries:
        lines.append('\t[%s] = %s,' % (gd.lua_quote(key), gd.lua_quote(value)))
    lines.append('}')
    with open(GEMS_I18N, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')

    with open(DATA_PATH, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump({
            'source': 'https://poedb.tw/cn/Gem',
            'gems': len(gems),
            'nameEntries': len(name_map),
            'nameDiff': len(name_diff),
            'tagStringEntries': len(tag_string_map),
            'tagEntries': len(tag_map),
            'missingTags': dict(missing_tags),
            'nameDiffDetails': name_diff,
            'tagStrings': tag_string_map,
        }, fh, ensure_ascii=False, indent=2)
        fh.write('\n')

    print('PoB 宝石:', len(gems), '名称对齐:', len(name_map), '名称改写:', len(name_diff))
    print('tagString 唯一值:', len(tag_string_map), '标签词:', len(tag_map))
    print('未命中的标签 token:', dict(missing_tags) if missing_tags else '无')
    print('Gems.lua 词条:', len(final_entries), '(去重后)')
    print('明细:', os.path.relpath(DATA_PATH, ROOT))
    print('提示：若出现新字形需重启 PoB 重载字体，否则 F5 即可。')


if __name__ == '__main__':
    main()
