"""回归测试：巫会女王之冠头部内脏 + 1-4 条基底词缀选择弹窗。

在 tools/ 目录下运行：python _test_coven_queen.py
"""
from pathlib import Path

from lupa import LuaRuntime

ROOT = str(Path(__file__).resolve().parent.parent).replace("\\", "/")
failures = []


def check(cond, msg):
    print(("OK   " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute("""
package.path = "%s/src/?.lua;" .. package.path
ROOT = "%s"
function ConPrintf(...) end
function LoadModule(n) return assert(loadfile(ROOT .. "/src/" .. n .. ".lua"))() end
colorCodes = setmetatable({}, { __index = function() return "^7" end })
launch = { devMode = false }
main = { defaultItemAffixQuality = 0.5 }
function main:OpenPopup() end
function main:ClosePopup() end
itemLib = { applyRange = function(line) return line end }
function newClass(...) return {} end
function new(...)
  local o = {}
  return setmetatable(o, { __index = function(t) return t end, __call = function(t) return t end })
end
""" % (ROOT, ROOT))
lua.execute("data = { viscera = LoadModule('Data/Viscera') }")
lua.execute("I18n = require('Modules.I18n')")
lua.execute("CovenQueenMods = require('Modules.CovenQueenMods')")

names = lua.eval("function() local t={} for _,raw in ipairs(data.viscera) do local n=raw:match('^([^\\n]+)') t[#t+1]=n end return table.concat(t,'|') end")()
check("Coven Queen's Crown" in str(names), "Viscera.lua 含巫会女王之冠条目")
check(lua.eval("CovenQueenMods.itemName") == "Coven Queen's Crown", "模块物品名正确")

pool_size = lua.eval("function() local n=0 for _ in ipairs(CovenQueenMods.getPool()) do n=n+1 end return n end")()
check(pool_size == 457, "词缀池保留全部内脏词缀档位，条目数=%d" % pool_size)
check(lua.eval("""function()
  for _, e in ipairs(CovenQueenMods.getPool()) do
    if e.line == "(10-12)% increased Attack and Cast Speed if you've used a Movement Skill Recently" then return true end
  end
  return false
end""")(), "位移技能攻击施法速度 (10-12)% 档位不再被模板去重吞掉")
check(lua.eval("""function()
  local prev
  for _, e in ipairs(CovenQueenMods.getPool()) do
    local label = I18n.T(e.line)
    if prev and prev > label then return false end
    prev = label
  end
  return true
end""")(), "下拉词缀按当前语言译文排序")
check(lua.eval("CovenQueenMods.hasRange('(10-12)% more Maximum Physical Attack Damage')") is True,
      "带范围词缀识别为可拖动")
check(lua.eval("CovenQueenMods.hasRange('+1 to maximum number of Spectres')") is False,
      "固定数值词缀不配滑块")

tpl = lua.eval("CovenQueenMods.templateOf('(10-12)% more Maximum Physical Attack Damage')")
check("#" in str(tpl), "模板归一化: %s" % tpl)

popup_src = Path(ROOT + "/src/Modules/CovenQueenPopup.lua").read_text(encoding="utf-8")
check("local s_format = string.format" in popup_src,
      "弹窗模块定义 s_format，打开时不会触发 nil 调用")
check("if cur and cur.template then" in popup_src,
      "已有词缀按模板预填，不依赖不存在的 entry 字段")
check("itemLib.applyRange(line, sel and sel.range" in popup_src,
      "滑块数值走 applyRange 插值显示")

src = Path(ROOT + "/src/Classes/ItemsTab.lua").read_text(encoding="utf-8")
check("displayItemCovenQueen" in src, "ItemsTab 加入专属按钮")
check("covenQueenPopup.OpenCovenQueenPopup" in src, "按钮调用选择弹窗")
popup = Path(ROOT + "/src/Modules/CovenQueenPopup.lua").read_text(encoding="utf-8")
check("MAX_MODS = 4" in popup, "弹窗支持 1-4 条词缀")
check("SliderControl" in popup and "modSlider" in popup, "每条词缀配数值滑块")
check("{range:" in Path(ROOT + "/src/Modules/CovenQueenMods.lua").read_text(encoding="utf-8"),
      "range 存档格式说明存在")

bases_dict = Path(ROOT + "/src/Modules/I18n/zh_CN/Bases.lua").read_text(encoding="utf-8")
check('["Coven Queen\'s Crown"] = "巫会女王之冠"' in bases_dict,
      "基底中文名为 poedb 译名「巫会女王之冠」")

lua.execute("CovenQueenPopup = require('Modules.CovenQueenPopup')")
check(lua.eval('function() local item = { name = "Coven Queen\'s Crown", baseName = "Coven Queen\'s Crown", implicitModLines = {} } CovenQueenPopup.OpenCovenQueenPopup({}, item) return true end')(),
      "CovenQueenPopup.OpenCovenQueenPopup 可正常打开")

if failures:
    print("\n失败 %d 项" % len(failures))
    raise SystemExit(1)
print("\n全部通过")
