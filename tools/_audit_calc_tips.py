# -*- coding: utf-8 -*-
"""临时审计：提取计算页相关 Lua 源码中的英文字面提示，检查词典覆盖。"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICT_DIR = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN')

FILES = [
    'src/Classes/CalcsTab.lua',
    'src/Classes/CalcBreakdownControl.lua',
    'src/Classes/CalcSectionControl.lua',
    'src/Classes/CompareCalcsHelpers.lua',
    'src/Modules/CalcSections.lua',
]

all_text = '\n'.join(open(os.path.join(ROOT, p), encoding='utf-8').read() for p in FILES)
keys = set()
for p in os.listdir(DICT_DIR):
    if p.endswith('.lua'):
        txt = open(os.path.join(DICT_DIR, p), encoding='utf-8').read()
        keys.update(re.findall(r'\["((?:[^"\\]|\\.)*)"\]\s*=', txt))

def norm(s):
    s = s.replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\')
    return s.strip()

def candidates(s):
    out = {s}
    out.add(s + ':')
    out.add(s + '^7:')
    out.add('^7' + s)
    out.add('^7' + s + ':')
    out.add('^7' + s + '^7:')
    return out

def covered(s):
    return any(c in keys for c in candidates(s))

# 提取所有英文字符串字面量：双引号、单引号、长括号
strings = []
for m in re.finditer(r'"((?:\\.|[^"\\])*)"', all_text):
    strings.append(norm(m.group(1)))
for m in re.finditer(r"'((?:\\.|[^'\\])*)'", all_text):
    strings.append(norm(m.group(1)))
for m in re.finditer(r'\[\[(.*?)\]\]', all_text, re.S):
    for line in norm(m.group(1)).split('\n'):
        line = line.strip()
        if line:
            strings.append(line)

# 英文句子 = 至少 3 个词、含空格；排除纯代码 token / 格式串 / 注释
sentences = []
for s in strings:
    if not re.search(r'[A-Za-z]', s):
        continue
    if ' ' not in s:
        continue
    if re.match(r'^[A-Za-z][A-Za-z0-9_.]*$', s):
        continue
    if re.search(r'[{}%]', s) and re.search(r'[:=]', s):
        continue
    if s.startswith('--') or s.startswith('//'):
        continue
    if s not in sentences:
        sentences.append(s)

missing = [s for s in sentences if not covered(s)]
print('提取英文句子:', len(sentences))
print('未命中词典:', len(missing))
for s in missing:
    print('  |', s.replace('\n', ' '))
