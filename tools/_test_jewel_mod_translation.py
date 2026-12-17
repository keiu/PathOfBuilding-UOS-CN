"""回归：珠宝相关英文词缀未翻译（命运的拘束 / 崇高愿景）。

1) 命运的拘束（Bound by Destiny）：下拉框词缀名在 unique_mods.lua 里曾带
   尾随空格（"Elder 2: Phys ES Leech "），而下拉框实际文本无尾随空格，
   整串精确匹配失手；另有一条塑界者 ES 偷取说明行原文无 "are"，与
   StatDescriptionsMain 的 {0} 模板失配。
2) 崇高愿景（Sublime Vision / WatchersEye）：Arcane Surge 词缀的模板用空
   占位符 {}，而 I18n 数字归一化只认 {0}，导致 80% 实数值整行未翻译。

运行：cd tools && python _test_jewel_mod_translation.py
"""
import sys
from pathlib import Path

from lupa import LuaRuntime

ROOT = str(Path(__file__).resolve().parent.parent).replace("\\", "/")
failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)
        print("FAIL:", msg)


lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute(f'''
package.path="{ROOT}/src/?.lua;"..package.path
ROOT="{ROOT}"
function ConPrintf(...) end
function LoadModule(n) return assert(loadfile(ROOT.."/src/"..n..".lua"))() end
colorCodes=setmetatable({{}},{{__index=function() return "^7" end}})
launch={{devMode=false}}
I18n=require('Modules.I18n')
''')
T = lua.eval("I18n.T")

# 1) 命运的拘束：下拉框名（无尾随空格）与说明行
check(T("Elder 2: Phys ES Leech") == "裂界者 2：物理伤害偷取能量护盾", "Phys ES Leech 下拉名")
check(T("Shaper 2: Ele ES Leech") == "塑界者 2：元素伤害偷取能量护盾", "Ele ES Leech 下拉名")
check(T("(1-3)% of Elemental Damage Leeched as Energy Shield if 2 Shaper Items Equipped")
      == "若装备 2 件塑界者物品，元素伤害的 (1-3)% 转化为能量护盾偷取", "塑界者 ES 偷取说明行")
check(T("(1-3)% of Physical Damage Leeched as Energy Shield if 2 Elder Items are Equipped")
      == "若装备 2 件裂界者物品，物理伤害的 (1-3)% 转化为能量护盾偷取", "裂界者 ES 偷取说明行用「裂界者」")

# 2) 崇高愿景：WatchersEye SublimeVisionClarity 的三条词缀
check(T("80% increased Effect of Arcane Surge on you while affected by Clarity")
      == "受到清晰光环影响时，你的秘术增强效果提高 80%", "Arcane Surge 清晰 80% 实数值")
check(T("50% increased Effect of Arcane Surge on you while affected by Clarity")
      == "受到清晰光环影响时，你的秘术增强效果提高 50%", "Arcane Surge 模板兼容其它数值")
check(T("Auras from your Skills have (20-40)% increased Effect on you") !=
      "Auras from your Skills have (20-40)% increased Effect on you", "光环效果词缀")
check(T("Aura Skills other than Clarity are Disabled") == "禁用除清晰之外的其他光环技能", "禁用其它光环")

# 3) 全量审计：WatchersEye / BoundByDestiny 所有 mod 行都必须可翻译
lua.execute('''
function auditUnique(name)
  local f = assert(loadfile(ROOT .. "/src/Data/Uniques/Special/" .. name .. ".lua"))
  local d = f()
  local miss = {}
  for k, v in pairs(d) do
    for i = 1, #v do
      local line = v[i]
      if type(line) == "string" and I18n.T(line) == line then
        miss[#miss + 1] = line
      end
    end
  end
  return miss
end
''')
for name in ("WatchersEye", "BoundByDestiny"):
    miss = lua.execute('return auditUnique("%s")' % name)
    vals = list(miss.values()) if miss else []
    check(not vals, "%s 全部词缀可翻译，缺失: %s" % (name, vals))
check(T("4 Warlord Items are Equipped ^8(Not supported in PoB yet)")
      == "已装备 4 件督军物品 ^8(PoB 尚不支持)", "督军物品数量行含未支持后缀")

# 4) 物品列表：英文基底名与状态标记
check(T("(Unused)") == "（未使用）", "Unused 标记")
check(T("Used in") == "用于", "Used in 标记")
check(T("Viridian Jewel") == "翠绿珠宝", "翠绿珠宝基底")
check(T("Crimson Jewel") == "赤红珠宝", "赤红珠宝基底")
item_list = Path(ROOT + "/src/Classes/ItemListControl.lua").read_text(encoding="utf-8")
check('I18n.T("(Unused)")' in item_list, "物品列表翻译 Unused 标记")
check('I18n.T(base)' in item_list, "物品列表翻译英文基底名")

# 5) 崇高愿景 flavortext（poedb 国服）
for line, zh in [
    ("This world is not good enough for her,", "这个世界对她来说还不够美好，"),
    ("so I will make a better one. Nothing", "所以我要把它变好。没什么"),
    ("matters but the pursuit of perfection.", "比追求完美更重要了。"),
]:
    check(T(line) == zh, "flavortext: %s" % line)

if failures:
    print("\n%d FAILED" % len(failures))
    sys.exit(1)
print("ALL OK")
