"""回归：最大承受 tooltip 的动态 breakdown 行翻译。"""
import os
from lupa import LuaRuntime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute('''
package.path = "%s/src/?.lua;" .. package.path
ROOT="%s"
function ConPrintf(...) end
function LoadModule(n) return assert(loadfile(ROOT.."/src/"..n..".lua"))() end
launch={devMode=false}
I18n=require("Modules.I18n")
''' % (ROOT, ROOT))

C = {
    "G": "^x1AA29B", "S": "^xFF6E25", "ES": "^x88FFFF",
    "M": "^x7070FF", "L": "^xE05030", "N": "^xDD0022", "W": "^xFFFF77",
}

cases = [
    ("Shared Guard charge", "S", "(0 remaining)", "", "\t1539 " + C["S"] + "共享护卫充能 ^7（剩余 0）"),
    ("Elemental Aegis charge", "G", "(0 remaining)", "", "\t1539 " + C["G"] + "元素神盾充能 ^7（剩余 0）"),
    ("Shared Aegis charge", "G", "(0 remaining)", "", "\t1539 " + C["G"] + "共享神盾充能 ^7（剩余 0）"),
    ("Physical Aegis charge", "G", "(0 remaining)", "", "\t1539 " + C["G"] + "物理神盾充能 ^7（剩余 0）"),
    ("Fire Guard charge", "S", "(0 remaining)", "\n", "\n\t1539 " + C["S"] + "火焰护卫充能 ^7（剩余 0）"),
    ("Energy Shield", "ES", "(0 remaining)", "", "\t1539 " + C["ES"] + "能量护盾 ^7（剩余 0）"),
    ("Mana", "M", "(0 remaining)", "", "\t1539 " + C["M"] + "魔力 ^7（剩余 0）"),
    ("Life", "L", "(0 remaining)", "", "\t1539 " + C["L"] + "生命 ^7（剩余 0）"),
    ("Life ^7Loss Prevented", "L", "", "", "\t1539 " + C["L"] + "生命 ^7损失已防止"),
    ("Overkill damage", "N", "", "", "\t1539 " + C["N"] + "溢出伤害"),
    ("Ward", "W", "", "", "\t1539 " + C["W"] + "结界"),
    ("Minion Life", "G", "(0 remaining)", "", "\t1539 " + C["G"] + "召唤生物生命 ^7（剩余 0）"),
    ("Total Allied Energy shield", "G", "(0 remaining)", "", "\t1539 " + C["G"] + "盟友总能量护盾 ^7（剩余 0）"),
]

# CalcBreakdownControl 绘制前会调用 formatNumSep，数值可能带千位逗号；
# 同时覆盖最大命中公式行与明细表列标题/转换类型列。
raw_cases = [
    ("\t1,539 " + C["S"] + "Shared Guard charge ^7(0 remaining)",
     "\t1,539 " + C["S"] + "共享护卫充能 ^7（剩余 0）"),
    ("\t2,976 " + C["L"] + "Life ^7(0 remaining)",
     "\t2,976 " + C["L"] + "生命 ^7（剩余 0）"),
    ("^8Maximum hit is calculated in reverse -", "^8最大命中采用反向计算 -"),
    ("^8from health pools, via damage reductions, to the max hit:",
     "^8从生命池出发，经过伤害减免，推算至最大命中："),
    ("4,711 ^8(used pool)", "4,711 ^8（使用的资源池）"),
    ("/ 0.13 ^8(modifiers to damage taken)", "/ 0.13 ^8（承受伤害修正）"),
    ("= 36,129 ^8maximum survivable enemy damage",
     "= 36,129 ^8可承受的敌方最大伤害"),
    ("= 36,129 ^8maximum survivable enemy damage (approximate)",
     "= 36,129 ^8可承受的敌方最大伤害 （近似值）"),
    ("^7100% as Fire", "^7100% 转为火焰"),
    ("Type", "类型"), ("Pool", "资源池"), ("Incoming", "承受前伤害"),
    ("Multi", "伤害加成"), ("Taken", "承受后伤害"),
    ("= 8.36 ^8casts per second", "= 8.36 ^8每秒施法次数"),
    ("= 8.36 casts per second", "= 8.36 每秒施法次数"),
    ("= 33.45 per second", "= 33.45 每秒"),
    ("= 33.45 per second ^8", "= 33.45 每秒 ^8"),
    ("^7Usage Tips:", "^7提示："),
    ("^7Item sockets: W=W=W G", "^7插槽连接颜色： W=W=W G"),
    ("^7Item sockets: R-R-G", "^7插槽连接颜色： R-R-G"),
    ("^x808080 (Guard)", "^x808080 （近似值）"),
    ("^xE05030150,713^x808080 (Guard)", "^xE05030150,713^x808080 （近似值）"),
    ("Current build:  31回归测试", "当前BD名称：  31回归测试"),
    ("Current build:", "当前BD名称："),
    # 侧栏暴击标签：Crit Multiplier 必须是「暴击伤害加成」，不能误译成「暴击率提高」
    ("^7Crit Multiplier:", "暴击伤害加成："),
    ("^7Crit Multiplier: 440%", "^7暴击伤害加成: 440%"),
    ("Crit Multiplier: 440%", "暴击伤害加成: 440%"),
    ("^7Crit Chance:", "暴击几率："),
    # 涂油/附魔赋予天赋节点与弹窗按钮
    ("Allocates Enigmatic Defence", "配置 秘巫防御"),
    ("^7Allocates Enigmatic Defence", "^7配置 秘巫防御"),
    ("Anoint Enigmatic Defence", "涂油：秘巫防御"),
    ("Remove Enigmatic Defence", "移除：秘巫防御"),
    ("Anoint...", "涂油..."),
    ("Anoint Item", "为物品涂油"),
    ("No Anoint", "无涂油"),
    ("Allocates Unknown Node", "Allocates Unknown Node"),
    # 腐化窗口
    ("Corrupt Item", "腐化物品"),
    ("Implicits", "基底词缀"),
    ("Roll Ranges", "数值范围"),
    ("Corrupted", "腐化"),
    ("Scourge", "异度天灾"),
    # 买同款窗口
    ("^7Realm:", "^7服务器："),
    ("^7League:", "^7联盟："),
    ("^7Listed:", "^7上架："),
    ("^7Category: Helmet", "^7类别： 头部"),
    ("^7Use specific base: Faithful Helmet", "^7使用指定基底： 信仰之盔"),
    ("^7Item Level:", "^7物品等级："),
    ("Instant Buyout", "即时买断"),
    ("In Person (Online)", "当面交易（在线）"),
    ("Loading...", "加载中..."),
    ("Min:", "最小："),
    ("Open URL", "打开链接"),
    ("The URL is also copied to the clipboard.", "链接也已复制到剪贴板。"),
    # 通用固定标签规则：词典里其它以冒号结尾的标签也应生效
    ("Total damage: 1,234", "总伤害: 1,234"),
    ("^7Effective DoT Multiplier: 1.5", "^7有效持续伤害加成: 1.5"),
    ("Average Intimidating Cry Damage: 999", "平均威吓战吼伤害： 999"),
    # 未知标签不得误伤
    ("Unknown label: dynamic value", "Unknown label: dynamic value"),
]

NL = chr(10)
tip_src = NL.join([
    "",
    "^7Usage Tips:",
    "- You can copy/paste socket groups using Ctrl+C and Ctrl+V.",
    "- Ctrl + Click to enable/disable socket groups.",
    "",
])
tip_expected = NL.join([
    "",
    "^7提示：",
    "- 支持“Ctrl+C”：复制）、“Ctrl+V”：粘贴）",
    "- 支持“Ctrl + 鼠标左键”：启用/禁用技能石组",
    "",
])
raw_cases.append((tip_src, tip_expected))

failed = 0
for name, color, tail, lead, expected in cases:
    src = lead + "\t1539 " + C[color] + name + ((" ^7" + tail) if tail else "")
    got = lua.execute("return I18n.T(...)", src)
    ok = got == expected
    failed += not ok
    print(("[OK] " if ok else "[FAIL] ") + name + " -> " + repr(got))

for src, expected in raw_cases:
    got = lua.execute("return I18n.T(...)", src)
    ok = got == expected
    failed += not ok
    print(("[OK] " if ok else "[FAIL] ") + repr(src) + " -> " + repr(got))

# 未知名称不得被误翻译
unknown = "\t1539 " + C["G"] + "Unknown Resource ^7(5 remaining)"
got = lua.execute("return I18n.T(...)", unknown)
ok = got == unknown
failed += not ok
print(("[OK] " if ok else "[FAIL] ") + "未知名称保持原样 -> " + repr(got))

print("全部通过" if failed == 0 else ("失败 %d 例" % failed))
raise SystemExit(1 if failed else 0)
