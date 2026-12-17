"""回归测试：配置页「自定义修正」中文词缀生效 + Mod Browser 中文搜索。

在 tools/ 目录下运行：python _test_custom_mod_chinese.py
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
''' % (ROOT, ROOT)


def new_lua(extra=""):
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(PRELUDE + "\n" + extra + "\nI18n = require('Modules.I18n')")
    return lua


def main():
    failures = []

    def check(cond, msg):
        print(("OK   " if cond else "FAIL ") + msg)
        if not cond:
            failures.append(msg)

    lua = new_lua()

    # 1) 反查：截图里的词缀「物理攻击伤害上限总增10%」必须还原成英文原文
    R = lua.eval("function(s) return I18n.ReverseToEnglish(s) end")
    cases = {
        "物理攻击伤害上限总增 10%": "10% more Maximum Physical Attack Damage",
        "物理攻击伤害上限总增10%": "10% more Maximum Physical Attack Damage",
        # 官方英文 "against Rare monsters" 会被 parseMod 留下未识别尾巴，
        # 反查时改用解析器认识的同义写法，确保自定义修正框显示生效。
        "击中伤害对稀有怪物提高 47%":
            "47% increased Damage with Hits against rare and unique enemies",
        "击中伤害对稀有怪物提高47%":
            "47% increased Damage with Hits against rare and unique enemies",
        # 截图里第二/第三组的内脏词缀
        "若你近期内使用过位移技能，则攻击和施法速度加快 12%":
            "12% increased Attack and Cast Speed if you've used a Movement Skill Recently",
        "已装备的头盔、胸甲、手套和鞋子的护甲提高 46%":
            "46% increased Armour from Equipped Helmet, Body Armour, Gloves, and Boots",
        "已装备的头盔、胸甲、手套和鞋子的护甲提高 35%":
            "35% increased Armour from Equipped Helmet, Body Armour, Gloves, and Boots",
        "受到的混沌伤害无法穿透能量护盾的 16%":
            "16% of Chaos Damage taken does not bypass Energy Shield",
        "消耗生命的技能有 7% 的几率造成双倍伤害":
            "Skills that Cost Life have 7% chance to deal Double Damage",
        "+(10-12)% 物理持续伤害加成": "+(10-12)% to Physical Damage over Time Multiplier",
        "暴击时有 27% 的几率获得 1 充能":
            "27% chance to gain a Flask Charge when you deal a Critical Strike",
        "每 2% 品质 +1 最大生命": "Grants +1 to Maximum Life per 2% Quality",
        "有一个传奇怪物出现在你面前：+(26-27)% 物理持续伤害加成":
            "While a Unique Enemy is in your Presence, +(26-27)% to Physical Damage over Time Multiplier",
    }
    for zh, want in cases.items():
        got = R(zh)
        check(got == want, "反查 %s -> %s (期望 %s)" % (zh, got, want))

    # 2) 英文原文原样返回，中文才反查
    en = "10% more Maximum Physical Attack Damage"
    check(R(en) == en, "英文输入原样返回")
    check(R("这是一条随便写的中文") in (None, False), "无对应词条的中文返回 nil")

    # 2b) 英文界面（en_US）不翻译显示，但仍保留中文反查能力
    lua_en = new_lua("_G.I18N_LOCALE = 'en_US'")
    check(lua_en.eval("I18n.enabled") is False, "en_US 关闭显示翻译")
    R_en = lua_en.eval("function(s) return I18n.ReverseToEnglish(s) end")
    check(R_en("击中伤害对稀有怪物提高 47%") ==
          "47% increased Damage with Hits against rare and unique enemies",
          "en_US 下中文自定义修正仍能反查")
    T_en = lua_en.eval("function(s) return I18n.T(s) end")
    check(T_en("46% increased Armour from Equipped Helmet, Body Armour, Gloves, and Boots") ==
          "46% increased Armour from Equipped Helmet, Body Armour, Gloves, and Boots",
          "en_US 下显示英文原文")

    # 3) I18n.T(反查结果) 能翻回原文（证明逆运算自洽）
    T = lua.eval("function(s) return I18n.T(s) end")
    back = T(R("物理攻击伤害上限总增 10%"))
    check("物理攻击伤害上限总增" in back, "反查->译文自洽: %s" % back)
    check(T("46% increased Armour from Equipped Helmet, Body Armour, Gloves, and Boots") ==
          "已装备的头盔、胸甲、手套和鞋子的护甲提高 46%", "英文存储后中文界面显示别名译文")
    check(T("47% increased Damage with Hits against rare and unique enemies") ==
          "击中伤害对稀有怪物提高 47%", "解析器同义写法显示回原中文")

    # 4) ConfigModBrowser 中文搜索：加载 fuzzyScore 段并验证
    src = (ROOT + "/src/Modules/ConfigModBrowser.lua")
    text = Path(src).read_text(encoding="utf-8")
    seg = text[:text.index("local modTemplateCache")] + "\n_G.__fs = fuzzyScore\n"
    lua.execute(seg)
    lua.execute('function rank(m,q) local w={} for x in q:lower():gmatch("%S+") do w[#w+1]=x end return __fs(m,q:lower(),w) end')
    rank = lua.eval("rank")

    mod = "10% more Maximum Physical Attack Damage"
    dot = "+(10-12)% to Physical Damage over Time Multiplier"
    for q, want in [("物理攻击伤害上限", mod), ("上限总增", mod), ("物理持续伤害", dot)]:
        check(rank(want, q) == 1, "中文搜索 %s 命中 %s" % (q, want))
    check(rank(mod, "命中") is None, "无关查询不误命中")
    check(rank(mod, "physical attack") is not None, "英文搜索不受影响")

    # 5) ConfigTab 源文件确实接入了反查（防止同步遗漏）
    src_text = Path(ROOT + "/src/Classes/ConfigTab.lua").read_text(encoding="utf-8")
    check("parseCustomModLine" in src_text and "I18n.ReverseToEnglish" in src_text,
          "ConfigTab 已接入中文反查")
    check(src_text.count("parseCustomModLine(strippedLine)") >= 3,
          "三处解析路径（inactiveText + 两个 BuildModList）都已改用反查辅助")
    check("canonicalizeCustomModText" in src_text and "localizeCustomModText" in src_text,
          "自定义修正改为英文存储 + 按语言显示")
    check("function textEdit:OnFocusLost()" in src_text and "function textEdit:OnFocusGained()" in src_text,
          "离开/进入输入框时规范化与恢复译文")

    # 6) 多行：离开输入框后每行都要独立反查/翻译，不能拼成一行（截图回归）
    check(r'for line in text:gmatch("([^\n]*\n?)") do' in src_text,
          "mapCustomModLines 必须保留行尾换行符")
    lua_lines = new_lua("function StripEscapes(s) return s:gsub('%^%d', '') end")
    seg_start = src_text.index("local function mapCustomModLines")
    seg_end = src_text.index("---@class CustomModBlockControl")
    lua_lines.execute(src_text[seg_start:seg_end] + r'''
function __canon(text)
  return mapCustomModLines(text, function(s)
    if s == "" then return "" end
    return I18n.ReverseToEnglish(s) or s
  end)
end
function __loc(text)
  return mapCustomModLines(text, function(s)
    if s == "" then return "" end
    return I18n.T(s) or s
  end)
end
''')
    canon, loc = lua_lines.eval("__canon"), lua_lines.eval("__loc")
    zh_two = "击中伤害对稀有怪物提高 47%\n物理攻击伤害上限总增 10%"
    en_two = ("47% increased Damage with Hits against rare and unique enemies\n"
              "10% more Maximum Physical Attack Damage")
    check(canon(zh_two) == en_two, "两行中文分别反查为英文，保留换行: %r" % canon(zh_two))
    check(loc(canon(zh_two)) == zh_two, "两行英文存储后中文界面逐行还原: %r" % loc(canon(zh_two)))

    if failures:
        print("\n失败 %d 项" % len(failures))
        raise SystemExit(1)
    print("\n全部通过")


if __name__ == "__main__":
    main()
