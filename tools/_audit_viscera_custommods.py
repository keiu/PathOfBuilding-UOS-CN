"""排查所有 Viscera 内脏词缀在「自定义修正」中文路径下能否完整解析。

做法是：把 Viscera.lua 里的英文原文与 I18n 词典按「归一化签名」配对，
取出对应中文译文（含玩家常用别名），再跑 ReverseToEnglish -> parseMod。

在 tools/ 目录下运行：python _audit_viscera_custommods.py
"""
from pathlib import Path

from lupa import LuaRuntime

ROOT = str(Path(__file__).resolve().parent.parent).replace("\\", "/")

PRELUDE = '''
package.path = "%s/src/?.lua;" .. package.path
ROOT = "%s"
function ConPrintf(...) end
function LoadModule(n) return assert(loadfile(ROOT .. "/src/" .. n .. ".lua"))() end
colorCodes = setmetatable({}, { __index = function() return "^7" end })
launch = { devMode = false }
unpack = table.unpack
function copyTable(t, depth)
  depth = depth or 1
  if type(t) ~= "table" then return t end
  local out = {}
  for k, v in pairs(t) do out[k] = (depth > 1 and type(v) == "table") and copyTable(v, depth - 1) or v end
  return out
end
bit = { band = function(a, b) return a & b end, bor = function(a, b) return a | b end, bnot = function(a) return ~a end }
LoadModule("Data/Global")
data = { skills = {}, gems = {}, gemForBaseName = {}, keystones = {}, clusterJewels = { keystones = {}, jewels = {}, notableSortOrder = {} },
  nonDamagingAilmentTypeList = {}, nonDamagingAilment = { Chill = {default=0}, Shock = {default=0}, Scorch = {default=0}, Brittle = {default=0}, Sap = {default=0} },
  modSource = "test" }
require("Modules.ModTools")
for k, v in pairs(LoadModule("Data/ModCache")) do modLib.parseModCache[k] = v end
I18n = require("Modules.I18n")
''' % (ROOT, ROOT)

AUDIT = '''
local function norm(s)
  s = s:gsub("%(%s*%d+%s*%-%s*%d+%s*%)", "#")
  s = s:gsub("%d+", "#")
  s = s:lower():gsub("[%p%s]", "")
  return s
end

local function fill(s)
  s = s:gsub("{(%d+)([^}]*)}", "47")
  s = s:gsub("{}", "47")
  s = s:gsub("(%d+)%s*%-%s*(%d+)", "47")
  s = s:gsub("#", "47")
  return s
end

local dictIndex = {}
for en, zh in pairs(I18n.dict) do
  if type(en) == "string" and type(zh) == "string" and en:find("[A-Za-z]") then
    local sig = norm(en)
    if sig ~= "" then
      dictIndex[sig] = dictIndex[sig] or {}
      local dup = false
      for _, item in ipairs(dictIndex[sig]) do if item.zh == zh then dup = true end end
      if not dup then dictIndex[sig][#dictIndex[sig] + 1] = { en = en, zh = zh } end
    end
  end
end

local seenRaw, tested, bad, nomod, unmatched = {}, {}, {}, {}, {}
local nTested = 0
local function testOne(zh, source)
  if tested[zh] then return end
  tested[zh] = true
  nTested = nTested + 1
  local back = I18n.ReverseToEnglish(zh)
  if not back then
    bad[#bad + 1] = { zh = zh, src = source, back = "<nil>", extra = "<no reverse>" }
    return
  end
  -- 带括号的是未取具体值的 roll 区间，不是玩家粘贴的具体词缀
  if back:find("[%(%)]", 1, false) then return end
  local mods, extra = modLib.parseMod(back)
  if mods and #mods > 0 and (not extra or extra == "") then return end
  if mods and #mods > 0 and extra and extra ~= "" then
    bad[#bad + 1] = { zh = zh, src = source, back = back, extra = tostring(extra) }
  else
    nomod[#nomod + 1] = { zh = zh, src = source, back = back }
  end
end

local data = LoadModule("Data/Viscera")
for _, block in ipairs(data) do
  local lines = {}
  for line in block:gmatch("[^\\n]+") do lines[#lines + 1] = line end
  for i = 4, #lines do
    local raw = lines[i]:match("^%s*(.-)%s*$")
    if raw and raw ~= "" and not seenRaw[raw] then
      seenRaw[raw] = true
      local sig = norm(raw)
      local candidates = dictIndex[sig]
      if not candidates or #candidates == 0 then
        unmatched[#unmatched + 1] = raw
      else
        for _, item in ipairs(candidates) do
          testOne(fill(item.zh), raw)
        end
      end
    end
  end
end

-- 玩家从游戏/poedb 复制、与词典译法不同的内脏词缀别名
testOne("已装备的头盔、胸甲、手套和鞋子的护甲提高 46%", "<alias>")
testOne("已装备的头盔、胸甲、手套和鞋子的护甲提高 35%", "<alias>")
testOne("受到的混沌伤害无法穿透能量护盾的 16%", "<alias>")

table.sort(bad, function(a, b) return a.zh < b.zh end)
table.sort(nomod, function(a, b) return a.zh < b.zh end)
table.sort(unmatched)
print(string.format("TESTED=%d  BAD=%d  NOMOD=%d  UNMATCHED=%d", nTested, #bad, #nomod, #unmatched))
for _, r in ipairs(bad) do
  print("BAD " .. r.zh)
  print("  SRC: " .. r.src)
  print("  EN:  " .. r.back)
  print("  extra: " .. r.extra)
end
'''

ALIAS_CASES = [
    "已装备的头盔、胸甲、手套和鞋子的护甲提高 46%",
    "已装备的头盔、胸甲、手套和鞋子的护甲提高 35%",
    "受到的混沌伤害无法穿透能量护盾的 16%",
]


def main():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(PRELUDE)
    lua.execute(AUDIT)


if __name__ == "__main__":
    main()
