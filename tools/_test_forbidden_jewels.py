"""回归：禁断之火/禁断之肉的下拉框变体与 tooltip 整句翻译。

- forbidden_notables.json 必须有 Scion 分类（此前整类缺失，下拉框 19 项显示英文）
- unique_mods.lua 必须同时收录 "(Scion) X" 与 "Variant: (Scion) X" 两套 key
- I18n.T 必须能把 "Allocates <天赋名> if you have the matching modifier on Forbidden X"
  翻译成「禁断之X上有匹配的词缀则配置 <译名>」（此前因带后缀失配）
- 普通 "Allocates <节点名>" 不受影响
"""
import json
import re
import sys
from pathlib import Path

from lupa import LuaRuntime

ROOT = str(Path(__file__).resolve().parent.parent).replace("\\", "/")
failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)
        print("FAIL:", msg)


# 1) 数据源：Scion 分类齐全，且覆盖游戏里的 19 个升华职业节点。
data = json.load(open(ROOT + "/tools/data/forbidden_notables.json", encoding="utf-8"))
scion = data.get("Scion", {})
check(bool(scion), "forbidden_notables.json 含 Scion 分类")
required_scion = {
    "Assassin", "Berserker", "Champion", "Chieftain", "Deadeye", "Elementalist",
    "Gladiator", "Guardian", "Hierophant", "Inquisitor", "Juggernaut",
    "Necromancer", "Occultist", "Pathfinder", "Saboteur", "Slayer", "Trickster",
    "Unleashed Potential", "Warden",
}
missing = sorted(required_scion - set(scion))
check(not missing, "Scion 覆盖截图中全部 19 项，缺: %s" % missing)

# 2) 词典：两套 key 都在（下拉框走 Variant: 前缀，tooltip/列表走裸名）。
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
D = lua.eval("I18n.dict")

for cls, entries in data.items():
    for en, zh in entries.items():
        bare = "(%s) %s" % (cls, en)
        var = "Variant: " + bare
        check(bare in D and D[bare] == "（%s）%s" % (
            {"Scion": "贵族", "Duelist": "决斗者", "Marauder": "野蛮人", "Ranger": "游侠",
             "Shadow": "暗影刺客", "Templar": "圣堂武僧", "Witch": "女巫"}.get(cls, cls), zh),
              "词条存在: %s" % bare)
        check(var in D, "词条存在: %s" % var)

# 3) tooltip 整句：全部天赋 × Forbidden Flame/Flesh 都能翻译。
for cls, entries in data.items():
    for en in entries:
        for side in ("Flame", "Flesh"):
            s = "Allocates %s if you have the matching modifier on Forbidden %s" % (en, side)
            out = T(s)
            check(out != s, "整句可翻译: %s" % s)
            side_zh = "火" if side == "Flame" else "肉"
            check(out.startswith("禁断之%s上有匹配的词缀则配置 " % side_zh),
                  "整句译文格式正确: %s -> %s" % (s, out))

# 用户截图里实际出现的两条。
check(T("Allocates Withering Presence if you have the matching modifier on Forbidden Flesh")
      == "禁断之肉上有匹配的词缀则配置 凋零姿态", "截图禁断之火 tooltip 整句")
check(T("Allocates Withering Presence if you have the matching modifier on Forbidden Flame")
      == "禁断之火上有匹配的词缀则配置 凋零姿态", "截图禁断之肉 tooltip 整句")

# 颜色码前缀保留。
check(T("^xFF7700Allocates Withering Presence if you have the matching modifier on Forbidden Flesh")
      == "^xFF7700禁断之肉上有匹配的词缀则配置 凋零姿态", "颜色码前缀保留")

# 4) 普通 Allocates 不受影响。
check(T("Allocates Enigmatic Defence") == "配置 秘巫防御", "普通 Allocates 仍可翻译")

# 5) 交易站数据里出现的每个禁断节点都必须收录（防止新增赛季节点漏掉下拉框词条）。
trade_src = Path(ROOT + "/src/Data/TradeSiteStats.lua").read_text(encoding="utf-8")
trade_names = set(re.findall(
    r'\["text"\] = "Allocates (.+?) if you have the matching modifier on Forbidden (?:Flame|Flesh)"',
    trade_src))
known_names = {en for entries in data.values() for en in entries}
missing_trade = sorted(trade_names - known_names)
check(not missing_trade, "交易站禁断节点全部收录，缺: %s" % missing_trade)

# 6) 源码里确实有处理带后缀 Allocates 行的分支。
i18n_src = Path(ROOT + "/src/Modules/I18n.lua").read_text(encoding="utf-8")
check("if you have the matching modifier on Forbidden" in i18n_src,
      "I18n.lua 含禁断珠宝 Allocates 后缀模板分支")

if failures:
    print("\n%d FAILED" % len(failures))
    sys.exit(1)
print("ALL OK")
