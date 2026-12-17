"""回归：物品页三类词缀选择下拉框的英文残留。

1) 物品编辑面板的词缀下拉框：# 静态词缀译文（图1）
2) 「添加词缀」弹窗 Crafting Bench/Veiled/Fossil 等来源：
   "<mod> ^8(Prefix|Suffix)" 复合 label（图2）
3) 「添加词缀」弹窗 Essence 来源：
   "<精华名>   ^8[<mod>] (Prefix|Suffix)" 复合 label（图3）

在 tools/ 目录下运行：python _test_item_mod_dropdown.py
"""
import sys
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
I18n = require('Modules.I18n')
""" % (ROOT, ROOT))
T = lua.eval("I18n.T")

# --- 1) # 静态词缀（物品编辑面板词缀下拉框） ---
hash_mods = {
    "# to maximum Life": "最大生命 #",
    "# to maximum Mana": "最大魔力 #",
    "# to maximum Energy Shield": "最大能量护盾 #",
    "#% to Item Rarity": "物品稀有度提高 #%",
    "#% increased Physical Damage": "物理伤害提高 #%",
    "Adds # to Item Mana": "附加 # 点物品魔力",
    "+# to maximum Life": "最大生命 +#",
    "+# to maximum Energy Shield": "最大能量护盾 +#",
    "+# to maximum Mana": "最大魔力 +#",
    "Skills that leave Lingering Blades have +(5-10) to Maximum Lingering Blades":
        "产生徘徊之刃的技能的徘徊之刃上限 +(5-10)",
}
for key, expect in hash_mods.items():
    got = T(key)
    check(got != key and got == expect, "# 词缀 %s -> %s" % (key, got))

# --- 2) Crafting Bench 来源复合 label ---
craft_labels = {
    "Adds (13-18) to (22-30) Fire Damage to Attacks ^8(Prefix)":
        "攻击附加 (13-18) - (22-30) 基础火焰伤害 ^8（前缀）",
    "(15-25) to maximum Life ^8(Prefix)": "最大生命 (15-25) ^8（前缀）",
    "(31-45) to maximum Mana ^8(Prefix)": "最大魔力 (31-45) ^8（前缀）",
    "Adds (7-10) to (14-20) Lightning Damage to Attacks ^8(Prefix)": None,
    # 截图：数值开头的词缀不能被误当成颜色码前缀；slash 组合词缀逐段翻译
    "100% chance to Avoid being Frozen ^8(Prefix)":
        "100% 几率避免被冰冻 ^8（前缀）",
    "+(26-30) to maximum Mana/Regenerate 2 Mana per second ^8(Prefix)":
        "最大魔力 +(26-30)/每秒再生 2 魔力 ^8（前缀）",
    "+(36-40) to maximum Mana/(10-12)% increased Mana Cost Efficiency ^8(Prefix)":
        "最大魔力 +(36-40)/魔力消耗效能提高 (10-12)% ^8（前缀）",
    "+(36-40) to maximum Mana/6% of Damage taken Recouped as Mana ^8(Prefix)":
        "最大魔力 +(36-40)/将所受伤害的6%吸纳为魔力 ^8（前缀）",
}
for key, expect in craft_labels.items():
    got = T(key)
    check(got != key and "（前缀）" in got, "Crafting label 已翻译: %s -> %s" % (key, got))
    if expect is not None:
        check(got == expect, "Crafting label 译文精确匹配: %s" % got)

# Veiled/Fossil 来源（无颜色码的 (Prefix) 后缀）
veiled = "Adds (5-13) to (10-18) Physical Damage to Attacks (Prefix)"
got = T(veiled)
check("（前缀）" in got, "Veiled/Fossil label 已翻译: %s" % got)

# 全量 Crafting Bench 下拉标签不得残留英文主体
lua.execute("MM = LoadModule('Data/ModMaster')")
master_miss = list(lua.eval("""
(function()
	local out = { }
	for _, craft in pairs(MM) do
		local label = table.concat(craft, "/") .. " ^8(" .. craft.type .. ")"
		local zh = I18n.T(label)
		if zh:find("[A-Za-z]") then out[#out + 1] = label end
	end
	table.sort(out)
	return out
end)()
""").values())
check(not master_miss, "全部 %d 个工艺词缀 label 已汉化（残留 %d: %s）" % (
    lua.eval("(function() local n=0 for _ in pairs(MM) do n=n+1 end return n end)()"),
    len(master_miss), master_miss[:5]))

# --- 3) Essence 来源复合 label ---
ess_labels = [
    "Essence of Delirium   ^8[(6-7)% Chance to Block Spell Damage] (Suffix)",
    "Screaming Essence of Wrath   ^8[(21-30)% increased Lightning Damage] (Prefix)",
    "Deafening Essence of Envy   ^8[(20-30)% increased Chaos Damage] (Prefix)",
]
for key in ess_labels:
    got = T(key)
    check(got != key and "精华" in got and ("前缀" in got or "后缀" in got),
          "Essence label 已翻译: %s -> %s" % (key, got))

# 全量精华名（poedb 国服官方译法）
lua.execute("ESS = LoadModule('Data/Essence')")
ess_names = set(lua.eval("(function() local o={} for _,v in pairs(ESS) do o[#o+1]=v.name end return o end)()").values())
ess_miss = [n for n in sorted(ess_names) if T(n) == n]
check(len(ess_names) >= 100, "精华名样本数 >= 100（实际 %d）" % len(ess_names))
check(not ess_miss, "全部 %d 个精华名可翻译（缺失 %d: %s）" % (
    len(ess_names), len(ess_miss), ess_miss[:5]))

# --- 4) 四张截图中的具体新残留 ---
screenshot_mods = {
    # 解密来源：冰/火电复合词缀
    "Adds (14-16) to (20-22) Cold Damage/Adds (14-16) to (20-22) Lightning Damage ^8(Prefix)":
        "该装备附加 (14-16) - (20-22) 基础冰霜伤害/该装备附加 (14-16) - (20-22) 基础闪电伤害 ^8（前缀）",
    "Socketed Gems are Supported by Level 1 Arcane Surge Support": "镶嵌的宝石被 1 级秘术增强辅助",
    "Spells Triggered this way have 150% more Cost": "以此法触发的法术消耗提高 150%",
    # 野兽工艺：Aspect 等级 20/30
    "Grants Level 30 Aspect of the Avian": "赋予 30 级鸟之势",
    "Grants Level 20 Aspect of Arakaali": "赋予 20 级阿拉卡力之相",
    "Grants Level 20 Aspect of the Brine King": "赋予 20 级惊海之王之相",
    # 裂隙掉落限定：复合能量护盾再生
    "+(44-47) to maximum Energy Shield/Regenerate 0.4% of Energy Shield per second ^8(Prefix)":
        "最大能量护盾 +(44-47)/每秒再生 0.4% 能量护盾 ^8（前缀）",
    "Trigger a Socketed Spell when you Use a Skill, with a 8 second Cooldown":
        "使用技能时触发一个镶嵌法术，冷却时间为 8 秒",
    # 交易查询词缀（QueryMods）：+#% / ++ 变体归一化
    "+#% to Global Critical Strike Multiplier": "+#% 全域暴击伤害加成",
    "+#% to Damage over Time Multiplier": "+#% 持续伤害加成",
    "++ to all Attributes": "全属性 +#",
    "++ to Dexterity": "敏捷 +#",
    "++ to Accuracy Rating": "命中值 +#",
    "+" + "#% to Critical Strike Multiplier": "+#% 暴击伤害加成",
    # 工艺基底类别
    "Thrusting One Handed Sword": "细剑",
}
for key, expect in screenshot_mods.items():
    got = T(key)
    check(got == expect, "截图残留 %s -> %s（期望 %s）" % (key, got, expect))

# 全量四类下拉来源不得残留英文主体
lua.execute("""
VM = LoadModule('Data/ModVeiled')
BC = LoadModule('Data/BeastCraft')
ID = LoadModule('Data/IncursionDropOnly')
""")
for name in ("Data/ModVeiled", "Data/BeastCraft", "Data/IncursionDropOnly"):
    miss = list(lua.eval("""
(function()
	local data = LoadModule('%s')
	local out = { }
	for _, mod in pairs(data) do
		local label = table.concat(mod, "/") .. " (" .. (mod.type or "Prefix") .. ")"
		local zh = I18n.T(label)
		if zh:find("[A-Za-z]") then out[#out + 1] = label end
	end
	table.sort(out)
	return out
end)()
""" % name).values())
    check(not miss, "全部 %s 词缀 label 已汉化（残留 %d: %s）" % (name, len(miss), miss[:5]))

# 不误伤：普通含 ^8(...) 的文本仍原样
check(T("Some random text ^8(hello)") == "Some random text ^8(hello)",
      "不误伤普通 ^8() 文本")

if failures:
    print("\n失败 %d 项" % len(failures))
    raise SystemExit(1)
print("\n全部通过")
