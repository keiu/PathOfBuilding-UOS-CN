# -*- coding: utf-8 -*-
"""审计计算相关模块中未被 I18n 覆盖的英文字面文本。"""
import os, re
from lupa import LuaRuntime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\', '/')
lua = LuaRuntime()
lua.execute('''
package.path = "%s/src/?.lua;" .. package.path
ROOT = "%s"
function ConPrintf(...) end
function LoadModule(n) return assert(loadfile(ROOT .. "/src/" .. n .. ".lua"))() end
colorCodes = setmetatable({}, {__index = function() return "^7" end})
I18N = require("Modules.I18n")
''' % (ROOT, ROOT))
T = lua.globals().I18N.T

FILES = [f for f in os.listdir(os.path.join(ROOT, 'src', 'Modules')) if f.startswith('Calc') and f.endswith('.lua')]

def unescape(s):
    return s.replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\')

miss = {}
for fname in FILES:
    text = open(os.path.join(ROOT, 'src', 'Modules', fname), encoding='utf-8').read()
    # 双引号字符串
    for m in re.finditer(r'"((?:\\.|[^"\\])*)"', text):
        raw = m.group(1)
        s = unescape(raw)
        if not s or not re.search(r'[A-Za-z]', s):
            continue
        if ' ' not in s and not s.endswith(':'):
            continue
        if re.match(r'^[A-Za-z][A-Za-z0-9_.]*$', s):
            continue
        if re.search(r'[{}%^|]', s) or '=' in s:
            continue
        if s.startswith('--') or s.startswith('//'):
            continue
        if T(s) == s:
            miss.setdefault(s, set()).add(fname)

print('计算模块:', len(FILES), ' 未覆盖英文文本:', len(miss))
for s in sorted(miss, key=lambda x: (-len(x), x)):
    print('  |', repr(s[:120]), '|', ','.join(sorted(miss[s])))
