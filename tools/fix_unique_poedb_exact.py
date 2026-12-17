# -*- coding: utf-8 -*-
"""按 poedb Unique_item 中英页面的同一物品、同一词缀顺序校正 Unique 词缀译文。

之前按归一化英文模板全局配对，容易把多行词缀拆开或错配；这里改为：
1. 从 poedb 英文页建立 唯一物品名 -> data-hover ID -> 有序词缀列表；
2. 中文页用相同 ID 取有序中文词缀；
3. PoB Data/Uniques 中每个词缀按归一化模板找到对应英文词缀，再取同序号中文词缀；
4. 把中文里的具体数值按 PoB 词缀写法还原，或重编号占位符；
5. 覆盖 StatDescriptionsMain.lua 中已有的错误机翻。
"""
import glob
import html as htmlmod
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_stat_descriptions import lua_escape, unescape  # noqa: E402
from extract_poedb_unique_mods import US, CN, clean_mod, concrete_to_template  # noqa: E402
from extract_uniques_mods import META_RE, strip_prefix  # noqa: E402
from fill_unique_mods_from_official import canonical  # noqa: E402
from fix_stat_descriptions_official import remap_placeholders, unique_tokens  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICT = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN', 'StatDescriptionsMain.lua')
UNIQUES = os.path.join(ROOT, 'src', 'Data', 'Uniques')

BLOCK_RE = re.compile(
    r'<div class="d-flex border-top rounded">(.*?)(?=<div class="d-flex border-top rounded">|$)', re.S)
NAME_RE = re.compile(r'<span class="uniqueName">(.*?)</span>', re.S)
ID_RE = re.compile(r'data-hover="\?s=Data%5CUniqueItems%2F([A-Za-z0-9_]+)"')
MOD_RE = re.compile(r'<div class="explicitMod">(.*?)</div>', re.S)
NUM_RE = re.compile(r'\(\s*[-+]?[\d.]+\s*-\s*[-+]?[\d.]+\s*\)|[-+]?\d+(?:\.\d+)?')
HAN_RE = re.compile(r'[\u4e00-\u9fff]')
ENTRY_RE = re.compile(
    r'^(\t\["((?:[^"\\]|\\.)*)"\]\s*=\s*")((?:[^"\\]|\\.)*)(",\s*)$', re.M)

# 用户人工校对过的条目不能被覆盖
MANUAL = {
    'Birthed an additional Foulborn Currency (level 75+)',
    '{0}% chance to Birth an additional Foulborn Currency (level 75+)',
    '{0:+d}% Surpassing Chance for Remnants to have an additional Suffix Modifier',
    'Deified',
}


def parse_poedb(path):
    """{poedb ID: [有序词缀]}。"""
    text = open(path, encoding='utf-8', errors='replace').read()
    out = {}
    for block in BLOCK_RE.findall(text):
        mid = ID_RE.search(block)
        if not mid:
            continue
        mods = []
        for m in MOD_RE.finditer(block):
            frag = m.group(1).replace('<br/>', '\n').replace('<br>', '\n')
            # poedb 把多行词缀放在一个 explicitMod 里，PoB 数据按行存，需要拆开配对
            mods.extend(clean_mod(frag)[0].split('\n'))
        # 页面里同一 ID 可能在悬浮数据里重复出现，保留首个完整条目
        out.setdefault(mid.group(1), mods)
    return out


def name_to_id():
    """PoB 物品名 -> poedb ID（按英文页显示名归一化）。"""
    text = open(US, encoding='utf-8', errors='replace').read()
    out = {}
    for block in BLOCK_RE.findall(text):
        mid, name = ID_RE.search(block), NAME_RE.search(block)
        if not mid or not name:
            continue
        plain = htmlmod.unescape(re.sub(r'<[^>]+>', '', name.group(1))).strip()
        out[re.sub(r'\W+', '', plain.lower())] = mid.group(1)
    return out


def poedb_mods():
    en_us = parse_poedb(US)
    zh_cn = parse_poedb(CN)
    id_by_name = name_to_id()
    out = {}
    for name, ident in id_by_name.items():
        en, zh = en_us.get(ident), zh_cn.get(ident)
        if not en or not zh or len(en) != len(zh):
            continue
        out[name] = list(zip(en, zh))
    return out


def is_mod(line):
    if not line or META_RE.match(line):
        return False
    if not re.search(r'[A-Za-z]', line):
        return False
    return True


def pob_mods():
    """遍历 Data/Uniques 的 (物品名, 词缀文本)。"""
    for path in sorted(glob.glob(os.path.join(UNIQUES, '**', '*.lua'), recursive=True)):
        if os.path.basename(path) == 'Generated.lua':
            continue
        text = open(path, encoding='utf-8').read()
        for block in re.findall(r'\[\[\n(.*?)\n\]\]', text, re.S):
            lines = block.split('\n')
            name = re.sub(r'\W+', '', lines[0].strip().lower())
            idx = next((i for i, line in enumerate(lines)
                        if line.startswith('Implicits:')), None)
            start = idx + 1 if idx is not None else 2
            for line in lines[start:]:
                s = strip_prefix(line)
                if is_mod(s):
                    yield name, s


def dash(s):
    return s.replace('—', '-').replace('–', '-')


def to_template(text):
    """把具体数值换成占位符，但保留已有的 {0} 类占位符。"""
    saved = []

    def stash(m):
        saved.append(m.group(0))
        # 用字母占位，避免 concrete_to_template 把序号当数值
        return '\x00%s\x00' % chr(65 + len(saved) - 1)

    masked = re.sub(r'\{[^{}]*\}', stash, text)
    result = concrete_to_template(masked)
    for i, token in enumerate(saved):
        result = result.replace('\x00%s\x00' % chr(65 + i), token)
    return result


def replace_value(text, token, value):
    """避免 PoB 正负号与数值自带符号重复。"""
    pos = text.find(token)
    if pos < 0:
        return text
    if pos > 0 and text[pos - 1] in '+-' and value[:1] in '+-':
        return text[:pos - 1] + value + text[pos + len(token):]
    return text[:pos] + value + text[pos + len(token):]


def make_pair(s, en, zh):
    """返回 (PoB 原文 key, 译文) 以及模板版本。"""
    s, en, zh = dash(s), dash(en), dash(zh)
    if canonical(s) != canonical(en):
        return None
    en_t = to_template(en)
    zh_t = to_template(zh)
    src_tokens = unique_tokens(en_t)
    if len(src_tokens) != len(unique_tokens(zh_t)):
        return None
    if '{' in s:
        mapped = remap_placeholders(zh_t, en_t, s)
        if not mapped or set(unique_tokens(mapped)) != set(unique_tokens(s)):
            return None
        return [(s, mapped)]
    values = NUM_RE.findall(s)
    if len(values) != len(src_tokens):
        return None
    mapped = zh_t
    for tok, value in zip(src_tokens, values):
        mapped = replace_value(mapped, tok, value)
    if not HAN_RE.search(mapped):
        return None
    s_t = to_template(s)
    pairs = [(s, mapped)]
    if s_t != s:
        pairs.append((s_t, zh_t))
    return pairs


def build_translations():
    pairs = poedb_mods()
    translations = {}
    for name, s in pob_mods():
        for en, zh in pairs.get(name, []):
            made = make_pair(s, en, zh)
            if not made:
                continue
            for key, value in made:
                if key and value and HAN_RE.search(value):
                    translations.setdefault(key, value)
            break
    return translations


def main():
    translations = build_translations()
    text = open(DICT, encoding='utf-8').read()
    changed = []

    def repl(m):
        key = unescape(m.group(2))
        old = unescape(m.group(3))
        new = translations.get(key)
        if not new or key in MANUAL or old == new:
            return m.group(0)
        changed.append((key, old, new))
        return m.group(1) + lua_escape(new) + m.group(4)

    text = ENTRY_RE.sub(repl, text)
    if changed:
        with open(DICT, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)
    print('poedb Unique_item 精确配对译文:', len(translations))
    print('覆盖词典条目:', len(changed))
    for key, old, new in changed[:15]:
        print('\n', key, '\n 旧:', old, '\n 新:', new)


if __name__ == '__main__':
    main()
