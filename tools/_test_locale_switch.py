"""回归测试：选项窗口译文 + 界面语言切换（zh_CN / en_US）。

在 tools/ 目录下运行：python _test_locale_switch.py
"""
import sys
import tempfile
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

    # 1) 默认简体中文，6 个选项译文 + 语言标签
    lua = new_lua()
    T = lua.eval("function(s) return I18n.T(s) end")
    check(lua.eval("I18n.enabled") is True, "默认启用翻译")
    cases = {
        "Show search circles at viewport edge": "在视口边缘显示搜索圈",
        "Show Latest/Trending builds:": "显示最新/热门构筑：",
        "Styled Tooltips with Flavour Text:": "带风味文本的样式化提示：",
        "Show Animations:": "显示动画：",
        "Show all item affixes sliders:": "显示所有物品词缀滑块：",
        "Disable control scroll interaction:": "禁用控件滚轮交互：",
        "Interface Language (restart required):": "界面语言（重启后生效）：",
    }
    for en, zh in cases.items():
        got = T(en)
        check(got == zh, "%s -> %s" % (en, got))

    # 2) _G.I18N_LOCALE = en_US：关闭翻译，返回英文原文
    lua2 = new_lua('_G.I18N_LOCALE = "en_US"')
    T2 = lua2.eval("function(s) return I18n.T(s) end")
    check(lua2.eval("I18n.locale") == "en_US", "显式 en_US 语言")
    check(lua2.eval("I18n.enabled") is False, "en_US 关闭翻译 hook")
    check(T2("Show Animations:") == "Show Animations:", "en_US 返回英文原文")
    check(T2("Build-related options") == "Build-related options", "en_US 词条不翻译")

    # 3) 从 Settings.xml 读取语言（选项窗口保存后重启生效）
    for loc, enabled in (("en_US", False), ("zh_CN", True)):
        with tempfile.TemporaryDirectory() as td:
            Path(td, "Settings.xml").write_text(
                '<PathOfBuilding><Misc locale="%s" showAnimations="true"/></PathOfBuilding>' % loc,
                encoding="utf-8",
            )
            lua3 = new_lua('function GetScriptPath() return "%s" end' % td.replace("\\", "/"))
            check(lua3.eval("I18n.locale") == loc, "Settings.xml locale=%s" % loc)
            check(lua3.eval("I18n.enabled") is enabled, "Settings.xml %s 开关" % loc)

    # 4) 没有 locale 属性时默认中文
    with tempfile.TemporaryDirectory() as td:
        Path(td, "Settings.xml").write_text(
            "<PathOfBuilding><Misc showAnimations=\"true\"/></PathOfBuilding>", encoding="utf-8"
        )
        lua4 = new_lua('function GetScriptPath() return "%s" end' % td.replace("\\", "/"))
        check(lua4.eval("I18n.locale") == "zh_CN", "缺省语言为 zh_CN")

    if failures:
        print("\nFAILED %d" % len(failures))
        sys.exit(1)
    print("\nALL OK")


if __name__ == "__main__":
    main()
