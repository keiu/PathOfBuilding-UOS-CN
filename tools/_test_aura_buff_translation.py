"""回归：光环与增益面板（Aura and Buff Skills / breakdown）里的英文残留。

两类来源：
1. 光环技能名本身（SkillType.Aura / AuraDebuff / aura=true），
   在技能组标签、breakdown「来源名称」列显示。全部必须能翻译。
2. breakdown「状态」列与「备注」列是 FormatModName() 从驼峰内部名拆出的
   动态名（SelfManaOnKill -> "Self Mana On Kill"、AuraDebuff -> "Aura Debuff"），
   整串查词必须命中；截图曾出现 5 行英文即此类。

运行：cd tools && python _test_aura_buff_translation.py
"""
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


def fmt_mod_name(name):
    """复刻 CalcBreakdownControl:FormatModName 的拆词规则。"""
    return re.sub(r"([a-z0-9]:?)([A-Z])", r"\1 \2", name)


# 1) 截图里实际出现的英文行（此前全部未译）
screenshot_rows = [
    "Self Mana On Kill", "Self Life On Kill", "Self Crit Multiplier",
    "Self Crit Chance", "Physical Damage Taken", "Aura Debuff",
    "Lightning Golem Wrath",
]
for s in screenshot_rows:
    check(T(s) != s, "截图英文行可翻译: %s" % s)

check(T("Self Crit Multiplier") == "自身暴击伤害加成", "Self Crit Multiplier 不用「倍率」")
check(T("Lightning Golem Wrath") == "闪电魔像之怒", "闪电魔像之怒译名")

# 2) 所有 aura 技能名必须可翻译
aura_names = set()
for f in Path(ROOT + "/src/Data/Skills").glob("*.lua"):
    s = f.read_text(encoding="utf-8")
    for m in re.finditer(r'skills\["[^"]+"\]\s*=\s*\{', s):
        st = m.start()
        nxt = s.find("\nskills[", st + 1)
        block = s[st:nxt if nxt > 0 else len(s)]
        nm = re.search(r'\n\s*name\s*=\s*"([^"]+)"', block)
        if nm and re.search(r"\[SkillType\.Aura\]|\[SkillType\.AuraDebuff\]|\baura\s*=\s*true", block):
            aura_names.add(nm.group(1))
check(len(aura_names) > 40, "aura 技能样本量足够: %d" % len(aura_names))
for n in sorted(aura_names):
    check(T(n) != n, "aura 技能名可翻译: %s" % n)
check(T("Zealotry") == "奋锐光环", "奋锐光环译名")

# 3) 所有 effectType 的 FormatModName 显示名必须可翻译
effect_types = set()
for pattern in (ROOT + "/src/Modules/*.lua", ROOT + "/src/Data/Skills/*.lua"):
    for f in Path(ROOT).glob(pattern[len(ROOT) + 1:]):
        s = f.read_text(encoding="utf-8")
        effect_types.update(re.findall(r'effectType\s*=\s*"([^"]+)"', s))
for e in sorted(effect_types):
    display = fmt_mod_name(e)
    check(T(display) != display, "effectType 显示名可翻译: %s -> %s" % (e, display))

# 4) 动态拆词测试：确认 bug 机制本身会被测试覆盖（防止删掉词条后测试仍通过）
check(fmt_mod_name("SelfManaOnKill") == "Self Mana On Kill", "FormatModName 复刻正确")
check(T(fmt_mod_name("SelfManaOnKill")) == "自身击杀回魔", "SelfManaOnKill 动态拆词后可翻译")

if failures:
    print("\n%d FAILED" % len(failures))
    sys.exit(1)
print("ALL OK")
