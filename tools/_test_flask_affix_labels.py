"""回归测试：药剂「修改基底」前缀/后缀下拉框的 # 静态词缀译文。

在 tools/ 目录下运行：python _test_flask_affix_labels.py
"""
import json
import sys
from pathlib import Path

from lupa import LuaRuntime

ROOT = str(Path(__file__).resolve().parent.parent).replace("\\", "/")
DATA = Path(__file__).resolve().parent / "data" / "flask_affix_label_corrections.json"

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
    lua.execute('MODS = loadfile("%s/src/Data/ModFlask.lua")()' % ROOT)
    lua.execute('''
function collect()
  local out = {}
  for id, mod in pairs(MODS) do
    if type(mod) == "table" then
      local s = table.concat(mod, "/")
      out[#out+1] = s:gsub("%(%-?[%d%.]+%-%-?[%d%.]+%)", "#"):gsub("%-?%d+%.?%d*", "#")
    end
  end
  return out
end
''')
    T = lua.eval("function(s) return I18n.T(s) end")

    entries = json.loads(DATA.read_text(encoding="utf-8"))["Common.lua"]
    print("词条数:", len(entries))

    labels = set(lua.eval("collect()").values())
    bad = [s for s in labels if T(s) == s]
    print("药剂 # 静态 label:", len(labels), "未翻译:", len(bad))
    check(not bad, "未翻译 %d 条，样例: %s" % (len(bad), bad[:5]))

    samples = {
        "#% increased Duration": "持续时间延长 #%",
        "#% additional Elemental Resistances during Effect": "生效期间，元素抗性额外提高 #%",
        "#% Chance to Avoid being Stunned during Effect": None,
    }
    for key, expected in samples.items():
        got = T(key)
        print("%s -> %s" % (key, got))
        check(got != key, "未翻译: " + key)
        if expected is not None:
            check(got == expected, "译文不符: %s -> %s (期望 %s)" % (key, got, expected))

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
