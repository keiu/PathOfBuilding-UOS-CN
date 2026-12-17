"""验证 I18n.T 的大小写回退：全小写 tooltip 文本也能命中词典。"""
import os

from lupa import LuaRuntime

ROOT = os.path.dirname(os.getcwd()).replace('\\', '/')
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute('''
package.path = "%s/src/?.lua;" .. package.path
ROOT = "%s"
function ConPrintf(...) end
function LoadModule(n) return assert(loadfile(ROOT .. "/src/" .. n .. ".lua"))() end
colorCodes = setmetatable({}, { __index = function() return "^7" end })
launch = { devMode = false }
I18n = require("Modules.I18n")
''' % (ROOT, ROOT))

cases = [
    ('Fire Damage', '火焰伤害'),
    ('fire damage', '火焰伤害'),
    ('FIRE DAMAGE', '火焰伤害'),
    ('^7fire damage', '^7火焰伤害'),
    ('^xFF7700fire damage', '^xFF7700火焰伤害'),
    ('Critical Strike Multiplier', '暴击伤害'),
    ('critical strike multiplier', '暴击伤害'),
    ('This is definitely not in the dictionary 12345', 'This is definitely not in the dictionary 12345'),
]

# 无所遁形（Impossible Escape）：56 个关键天赋变体的 tooltip 整句与风味文本
import json

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
names = json.load(open(os.path.join(TOOLS_DIR, 'data', 'impossible_escape_keystones.json'), encoding='utf-8'))
for en, zh in names.items():
    src = 'Passive Skills in radius of %s can be allocated without being connected to your tree' % en
    cases.append((src, zh + '范围内的天赋技能无需连接到你的天赋树即可配置'))

cases.extend([
    ('She was the last of countless progeny bred to test the limits of limitless power.',
     '她是最后一批被培养来测试无限之力的人选。'),
    ('In the cosmic prison of her birth, her siblings fought each other to the death',
     '在她出生的洪荒监狱里，她的兄弟姐妹为争夺霸权'),
    ('for supremacy. She alone reached her limit... and broke through.',
     '战斗至死。但只有她达到了极限……并完成了突破。'),
])

# 2026-12-08 Grants Level 类词缀：截图中 Grants Level 25 Blight 未译，
# 系统排查后补齐全部 32 条真实漏译，逐条验证不得回退为英文。
grants_cases = [
    ('Grants Level 1 Icestorm', '赋予 1 级冰风暴'),
    ('Grants Level 1 Petrification Statue', '赋予 1 级召唤石化雕像'),
    ('Grants Level 15 Blood Offering', '赋予 15 级血脉奉献'),
    ('Grants Level 15 Envy', '赋予 15 级嫉妒'),
    ('Grants Level 20 Approaching Flames', '赋予 20 级烈焰之触'),
    ('Grants Level 20 Aspect of the Avian', '赋予 20 级鸟之势'),
    ('Grants Level 20 Aspect of the Cat', '赋予 20 级猫之势'),
    ('Grants Level 20 Aspect of the Crab', '赋予 20 级蟹之势'),
    ('Grants Level 20 Aspect of the Spider', '赋予 20 级蛛之势'),
    ('Grants Level 20 Brandsurge', '赋予 20 级烙印喷涌'),
    ('Grants Level 20 Death Wish', '赋予 20 级死亡之愿'),
    ("Grants Level 20 Doryani's Touch", '赋予 20 级多里亚尼之触'),
    ('Grants Level 20 Gluttony of Elements', '赋予 20 级元素之愈'),
    ('Grants Level 20 Illusory Warp', '赋予 20 级幻象传送'),
    ('Grants Level 20 Savage Barnacle', '赋予 20 级凶猛藤壶'),
    ('Grants Level 20 Summon Bestial Rhoa', '赋予 20 级召唤兽化恐喙鸟'),
    ('Grants Level 20 Summon Bestial Snake', '赋予 20 级召唤兽化巨蛇'),
    ('Grants Level 20 Summon Bestial Ursa', '赋予 20 级召唤兽化之爪'),
    ("Grants Level 20 Summon Doedre's Effigy Skill", '赋予 20 级召唤德瑞的塑像'),
    ('Grants Level 20 Summon Shaper Memory', '赋予 20 级召唤塑界者的记忆'),
    ('Grants Level 20 Thirst for Blood', '赋予 20 级鲜血渴求'),
    ('Grants Level 20 Unhinge', '赋予 20 级精神失常'),
    ("Grants Level 20 Witchhunter's Pyre", '赋予 20 级猎巫者之火'),
    ('Grants Level 22 Blight', '赋予 22 级枯萎'),
    ('Grants Level 22 Wintertide Brand', '赋予 22 级冬潮烙印'),
    ('Grants Level 25 Blight', '赋予 25 级枯萎'),
    ('Grants Level 25 Wintertide Brand', '赋予 25 级冬潮烙印'),
    ('Grants Level 30 Herald of the Hive', '赋予 30 级虫群之捷'),
    ('Grants Level 30 Purity of Fire', '赋予 30 级火焰净化'),
    ('Grants Level 30 Purity of Ice', '赋予 30 级冰霜净化'),
    ('Grants Level 30 Purity of Lightning', '赋予 30 级闪电净化'),
    ('Grants Level 30 Will of the Lords', '赋予 30 级君主意志'),
]
cases.extend(grants_cases)

failed = 0
for src, expected in cases:
    actual = lua.execute('return I18n.T(...)', src)
    ok = actual == expected
    failed += not ok
    print('[%s] %r -> %r (期望 %r)' % ('OK' if ok else 'FAIL', src, actual, expected))

if failed:
    raise SystemExit('%d 个用例失败' % failed)
print('全部通过')
