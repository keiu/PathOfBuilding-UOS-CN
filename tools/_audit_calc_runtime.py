# -*- coding: utf-8 -*-
"""穷举审计：真实加载 CalcSections 数据，找出绘制时仍为英文的字符串。
只检查真正会绘制的字段：label / format 字面 / extra 字面。
"""
import os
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

lua.execute('''
SEC = assert(loadfile(ROOT .. "/src/Modules/CalcSections.lua"))()
MISS = {}
COUNT = 0
local function hasEnglish(s)
    return s:find("[A-Za-z]") and not s:find("[\\128-\\255]")
end
local function check(s, path, variants)
    if type(s) ~= "string" or s == "" or not hasEnglish(s) then return end
    if s:sub(1,1) == "{" then return end  -- 格式化串，非绘制字面
    COUNT = COUNT + 1
    local translated = false
    for _, v in ipairs(variants) do
        if I18N.T(v) ~= v then translated = true; break end
    end
    if not translated then
        MISS[s] = (MISS[s] or "") .. " " .. path
    end
end
local function visit(v, path, isLabel, isFormat)
    if type(v) == "string" then
        if isLabel then
            check(v, path, {v..":", v.."^7:", "^8"..v, "^7"..v..":", v})
        elseif isFormat then
            check(v, path, {"^7"..v, v})
        else
            check(v, path, {v})
        end
    elseif type(v) == "table" then
        for k, val in pairs(v) do
            local key = type(k) == "string" and k or "[]"
            visit(val, path.."/"..key, key == "label", key == "format" or key == "extra")
        end
    end
end
visit(SEC, "", false, false)
''')

count = lua.eval('COUNT')
miss = lua.eval('MISS')
keys = list(miss.keys())
print('CalcSections 绘制字符串:', count, ' 未翻译:', len(keys))
for k in sorted(keys):
    print('  |', repr(k), '| path:', str(miss[k])[:80])
