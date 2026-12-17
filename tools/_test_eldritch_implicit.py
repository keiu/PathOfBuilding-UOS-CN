"""回归测试：添加隐式词缀弹窗（焚界者/裂界者）类型下拉译文。

在 tools/ 目录下运行：python _test_eldritch_implicit.py
"""
import json
import sys
from pathlib import Path

from lupa import LuaRuntime

ROOT = str(Path(__file__).resolve().parent.parent).replace("\\", "/")
DATA = Path(__file__).resolve().parent / "data" / "eldritch_implicit_corrections.json"

PRELUDE = '''
package.path = "%s/src/?.lua;" .. package.path
ROOT = "%s"
function ConPrintf(...) end
function LoadModule(n) return assert(loadfile(ROOT .. "/src/" .. n .. ".lua"))() end
colorCodes = setmetatable({}, { __index = function() return "^7" end })
launch = { devMode = false }
''' % (ROOT, ROOT)


def main():
    failures = []

    def check(cond, msg):
        if not cond:
            failures.append(msg)

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(PRELUDE + "\nI18n = require('Modules.I18n')")
    T = lua.eval("function(s) return I18n.T(s) end")

    entries = json.loads(DATA.read_text(encoding="utf-8"))["Common.lua"]
    print("词条数:", len(entries))

    # 截图中红框内可见条目（# 与 ## 两种占位符形式）
    samples = {
        "#% increased Global Physical Damage": "全局物理伤害提高 #%",
        "##% increased Global Physical Damage": "全局物理伤害提高 ##%",
        "##% increased Global Damage": None,
        "##% increased Fire Damage": None,
        "+#% to Critical Strike Multiplier for Attack Damage": None,
        "+#% to all Elemental Resistances": "获得 +#% 元素抗性",
        "While a Unique Enemy is in your Presence, #% increased Attack Speed": "有一个传奇怪物出现在你面前：攻击速度加快 #%",
        "While a Pinnacle Atlas Boss is in your Presence, #% increased Attack Speed": "有一个异界图鉴最终首领出现在你面前：攻击速度加快 #%",
    }
    for key, expected in samples.items():
        got = T(key)
        print("%s -> %s" % (key, got))
        check(got != key, "未翻译: " + key)
        if expected is not None:
            check(got == expected, "译文不符: %s -> %s (期望 %s)" % (key, got, expected))

    # 全量校验：每个生成的 key 都应被 I18n.T 命中
    mismatch = []
    for key, expected in entries.items():
        got = T(key)
        if got != expected:
            mismatch.append((key, expected, got))
    check(not mismatch, "全量命中差异 %d 条，样例: %s" % (len(mismatch), mismatch[:3]))
    print("全量命中差异:", len(mismatch))

    if failures:
        print("\nFAILED %d" % len(failures))
        for f in failures[:10]:
            print(" ", f)
        sys.exit(1)
    print("\nALL OK")


if __name__ == "__main__":
    main()
