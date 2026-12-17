"""回归测试：焚界者/裂界者「修正」下拉框的具体数值词缀译文。

在 tools/ 目录下运行：python _test_eldritch_mod_labels.py
"""
import json
import sys
from pathlib import Path

from lupa import LuaRuntime

ROOT = str(Path(__file__).resolve().parent.parent).replace("\\", "/")
DATA = Path(__file__).resolve().parent / "data" / "eldritch_mod_label_corrections.json"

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
    lua.execute('MODS = loadfile("%s/src/Data/ModEldritch.lua")()' % ROOT)
    lua.execute('''
function collect()
  local out = {}
  for id, mod in pairs(MODS) do
    if type(mod) == "table" and (mod.type == "Exarch" or mod.type == "Eater") then
      out[#out+1] = table.concat(mod, "/")
    end
  end
  return out
end
''')
    T = lua.eval("function(s) return I18n.T(s) end")

    entries = json.loads(DATA.read_text(encoding="utf-8"))["Common.lua"]
    print("词条数:", len(entries))

    # 全量命中：每个实际词缀串都应有译文
    labels = list(lua.eval("collect()").values())
    bad = [s for s in labels if T(s) == s]
    print("实际词缀串:", len(labels), "未翻译:", len(bad))
    check(not bad, "未翻译 %d 条，样例: %s" % (len(bad), bad[:5]))

    samples = {
        "+(17-18)% to Physical Damage over Time Multiplier": "+(17-18)% 物理持续伤害加成",
        "While a Pinnacle Atlas Boss is in your Presence, +(23-25)% to Physical Damage over Time Multiplier": "有一个异界图鉴最终首领出现在你面前：+(23-25)% 物理持续伤害加成",
        "Adds (1-2) to (22-24) Lightning Damage to Attacks": "攻击附加 (1-2) - (22-24) 基础闪电伤害",
    }
    for key, expected in samples.items():
        got = T(key)
        print("%s -> %s" % (key, got))
        check(got == expected, "译文不符: %s -> %s (期望 %s)" % (key, got, expected))

    # 全量词典条目命中
    mismatch = [(k, v, T(k)) for k, v in entries.items() if T(k) != v]
    print("全量命中差异:", len(mismatch))
    check(not mismatch, "全量命中差异 %d 条，样例: %s" % (len(mismatch), mismatch[:3]))

    if failures:
        print("\nFAILED %d" % len(failures))
        for f in failures[:10]:
            print(" ", f)
        sys.exit(1)
    print("\nALL OK")


if __name__ == "__main__":
    main()
