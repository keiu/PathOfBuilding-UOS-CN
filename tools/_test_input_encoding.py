import os
from lupa import LuaRuntime

lua = LuaRuntime(unpack_returned_tuples=True)

def utf8_len(s):
    try:
        s.encode('latin-1').decode('utf-8')
        return len(s)
    except Exception:
        return None

lua.globals().py_utf8_len = utf8_len
lua.globals().py_gbk_to_utf8 = lambda s: s.encode('latin-1').decode('gbk').encode('utf-8').decode('utf-8')

lua.execute('''
package.preload["lua-utf8"] = function()
    return { len = function(s) return py_utf8_len(s) end }
end
function newClass(name, ...)
    local c = { }; c.__index = c
    return c
end
function ControlHost() end
function Control() end
function UndoHandler() end
function TooltipHost() end
''')

src = open('../src/Classes/EditControl.lua', encoding='utf-8').read()
src += '''
_G.__norm = normalizeInput
_G.__setConverter = function(f) gbkToUtf8 = f end
'''
lua.execute(src)

# 用 Python 侧的真实 GBK 解码器代替 Windows API
lua.execute('''
__setConverter(function(s) return py_gbk_to_utf8(s) end)
''')

cases = [
    ('搜索', 'utf8', '搜索'),
    ('信念之砧', 'utf8', '信念之砧'),
    ('fire', 'ascii', 'fire'),
    ('中文', 'gbk', '中文'),
    ('戒指', 'gbk', '戒指'),
]
for text, kind, expected in cases:
    if kind == 'gbk':
        raw = text.encode('gbk').decode('latin-1')
    else:
        raw = text
    out = lua.execute('return __norm(...)', raw)
    print('%-6s %-10s -> %s  %s' % (kind, repr(raw), repr(out), 'OK' if out == expected else 'FAIL'))
