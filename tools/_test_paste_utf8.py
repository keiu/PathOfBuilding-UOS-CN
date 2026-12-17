"""回归：EditControl 的 Ctrl+V 粘贴路径必须保留中文（UTF-8 / GBK）。"""
import os

from lupa import LuaRuntime

ROOT = os.path.dirname(os.getcwd()).replace('\\', '/')
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute('''
package.path = "%s/src/?.lua;" .. package.path
package.preload["lua-utf8"] = function() return utf8 end
function newClass(name, ...)
    local c = { }
    c.__index = c
    setmetatable(c, { __call = function(self, ...)
        local o = setmetatable({ }, self)
        if self[name] then self[name](self, ...) end
        return o
    end })
    return c
end
function ConPrintf(...) end
function GetTime() return 0 end
function IsKeyDown() return PASTE_CTRL end
function Paste() return PASTE_TEXT end
PASTE_CTRL = true
PASTE_TEXT = ""
''' % ROOT)

src = open(ROOT + '/src/Classes/EditControl.lua', encoding='utf-8').read()
src += '\n_G.EC = EditClass\n'
lua.execute(src)

CASE = '''
local self = setmetatable({
    buf = "", caret = 1, sel = nil,
    filter = "%%c", filterPattern = "[%%c]",
    IsShown = function() return true end,
    IsEnabled = function() return true end,
    GetMouseOverControl = function() return nil end,
    ScrollCaretIntoView = function() end,
    AddUndoState = function() end,
    ResetUndo = function() end,
}, EC)
self:OnKeyDown("v", false)
return self.buf
'''

cases = [
    ('UTF-8 中文', '法师之血', '法师之血'),
    ('UTF-8 部分名称', '重革腰带', '重革腰带'),
    ('UTF-8 中英混合', 'Mageblood 法师之血', 'Mageblood 法师之血'),
    ('UTF-8 含全角逗号', '法师之血，重革腰带', '法师之血，重革腰带'),
    ('纯英文', 'Mageblood', 'Mageblood'),
    ('GBK 字节（无 FFI 环境原样保留）', '法师'.encode('gbk').decode('latin-1'), '法师'.encode('gbk').decode('latin-1')),
]

failed = 0
for label, text, expected in cases:
    lua.globals().PASTE_TEXT = text
    actual = lua.execute(CASE) or ''
    ok = (actual == expected)
    failed += not ok
    print('[%s] %s -> %r (期望 %r)' % ('OK' if ok else 'FAIL', label, actual, expected))

if failed:
    raise SystemExit('%d 个用例失败' % failed)
print('全部通过')
