# -*- coding: utf-8 -*-
"""生成计算页 breakdown 弹窗里未翻译的英文文本清单。"""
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

FILES = ['CalcOffence.lua', 'CalcDefence.lua', 'CalcBreakdown.lua', 'CalcPerform.lua',
         'CalcTriggers.lua', 'CalcMirages.lua', 'CalcSetup.lua', 'Calcs.lua']

def unescape(s):
    return s.replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\')

skip = ('Failed to', 'Error', 'error', 'Warning', 'ConPrint', 'TODO', 'debug',
        '[calcs', '[build', 'attempt to', 'nil value')
miss = {}
for fname in FILES:
    text = open(os.path.join(ROOT, 'src', 'Modules', fname), encoding='utf-8').read()
    for m in re.finditer(r'"((?:\\.|[^"\\])*)"', text):
        s = unescape(m.group(1))
        if not s or not re.search(r'[A-Za-z]', s):
            continue
        if ' ' not in s and not s.endswith(':'):
            continue
        if re.match(r'^[A-Za-z][A-Za-z0-9_.]*$', s):
            continue
        if re.search(r'[{}%^|]', s) or '=' in s:
            continue
        if any(w in s for w in skip):
            continue
        if s.startswith(('[', '--', '//')):
            continue
        if T(s) == s:
            miss.setdefault(s, set()).add(fname)

lines = sorted(miss, key=lambda x: (-len(x), x))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_calc_breakdown_miss.txt')
with open(out, 'w', encoding='utf-8') as fh:
    fh.write('\n'.join(lines))
print('筛选后待翻译:', len(lines), '->', out)
