# -*- coding: utf-8 -*-
"""提取 src/Data/Uniques 下的 mod 文本，并列出 I18n.T 仍未翻译的条目。"""
import glob
import lupa
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
UNIQUES = os.path.join(SRC, 'Data', 'Uniques')

META_RE = re.compile(
    r'^(?:Variant|Source|League|Requires|Sockets|Implicits|Has Alt Variant|'
    r'Has Variant|Item Level|Placement|Note|Corrupted|Unidentified|Foil|'
    r'Rarity|Tags?)\b', re.I)
BRACE_RE = re.compile(r'^\{[^{}]*\}')


def strip_prefix(line):
    while True:
        m = BRACE_RE.match(line)
        if not m:
            break
        line = line[m.end():]
    return line.strip()


def likely_mod(s):
    if not s or META_RE.match(s):
        return False
    if len(s) < 5 or not re.search(r'[A-Za-z]', s):
        return False
    if '\n' in s or '\t' in s:
        return False
    return True


def from_long_blocks(path):
    text = open(path, encoding='utf-8').read()
    for block in re.findall(r'\[\[\n(.*?)\n\]\]', text, re.S):
        lines = block.split('\n')
        idx = next((i for i, l in enumerate(lines) if l.startswith('Implicits:')), None)
        for line in lines[(idx + 1) if idx is not None else 2:]:
            s = strip_prefix(line)
            if likely_mod(s):
                yield s


def from_special_tables(path):
    text = open(path, encoding='utf-8').read()
    # WatchersEye / BoundByDestiny: affix = "", "<mod text>", ...
    for m in re.finditer(r'affix\s*=\s*"[^"]*"\s*,\s*"((?:[^"\\]|\\.)*)"', text):
        s = strip_prefix(m.group(1))
        if likely_mod(s):
            yield s


def from_generated(path):
    text = open(path, encoding='utf-8').read()
    # 只取独立字符串字面量；被 .. 拼接的是动态片段，不是完整词缀
    for m in re.finditer(r'(?<!\.\.)\"((?:[^\"\\\n]|\\.)*)\"(?!\s*\.\.)', text):
        s = strip_prefix(m.group(1)).strip()
        if not likely_mod(s):
            continue
        # Generated.lua 中的正则模式、表键、技能名等不是词缀
        if s.startswith(('Variant:', 'Source:', 'League:', 'Has ', 'Requires ', '%', '(')):
            continue
        if '%' in s and any(p in s for p in ('%d', '%.', '%[', '%(')):
            continue
        yield s


def load_translator():
    lua = lupa.LuaRuntime()
    lua.execute('function ConPrintf(...) end')
    lua.execute('''
function LoadModule(name)
  local f=assert(io.open([[''' + SRC.replace('\\', '/') + ''']].."/"..name..".lua","r"))
  local s=f:read("*a"); f:close()
  return assert(load(s,name))()
end
''')
    lua.execute(open(os.path.join(SRC, 'Modules', 'I18n.lua'), encoding='utf-8').read())
    return lua.eval('I18n.T')


def main():
    candidates = set()
    for path in sorted(glob.glob(os.path.join(UNIQUES, '**', '*.lua'), recursive=True)):
        name = os.path.basename(path)
        if name == 'Generated.lua':
            gen = from_generated(path)
        elif name in ('WatchersEye.lua', 'BoundByDestiny.lua'):
            gen = from_special_tables(path)
        else:
            gen = from_long_blocks(path)
        candidates.update(gen)

    T = load_translator()
    untranslated = sorted(s for s in candidates if T(s) == s)
    print('候选 mod 文本:', len(candidates))
    print('I18n.T 未翻译:', len(untranslated))
    for s in untranslated:
        print(repr(s))


if __name__ == '__main__':
    main()
