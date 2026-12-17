# -*- coding: utf-8 -*-
"""端到端模拟：加载真实 I18n.lua + 所有词典，验证计算页 tip 翻译。"""
import os
from lupa import LuaRuntime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\', '/')
lua = LuaRuntime(unpack_returned_tuples=False)
lua.execute('''
package.path = "%s/src/?.lua;" .. package.path
ROOT = "%s"
function ConPrintf(...) end
function LoadModule(name)
    local f = assert(loadfile(ROOT .. "/src/" .. name .. ".lua"))
    return f()
end
''' % (ROOT, ROOT))

# 先编译检查修改过的文件
for p in ['src/Modules/I18n.lua', 'src/Modules/I18n/zh_CN/CalcTips.lua', 'src/Classes/CalcsTab.lua',
          'src/Classes/CalcBreakdownControl.lua', 'src/Classes/CalcSectionControl.lua']:
    ok, err = lua.eval('function(p) local f,e = loadfile(p); return f ~= nil, e end')(ROOT + '/' + p)
    print(('语法 OK  ' if ok else '语法 FAIL'), p, '' if ok else err)

lua.execute('I18N = require("Modules.I18n")')
I18n = lua.globals().I18N

tests = [
    'This controls the calculation of the stats shown in this tab.\nThe stats in the sidebar are always shown in Effective DPS mode, regardless of this setting.\n\nUnbuffed: No auras, buffs, or other support skills or effects will apply. This is equivalent to standing in town.\nBuffed: Aura and buff skills apply. This is equivalent to standing in your hideout with auras and buffs turned on.\nIn Combat: Charges and combat buffs such as Onslaught will also apply. This will show your character sheet stats in combat.\nEffective DPS: Curses and enemy properties (such as resistances and status conditions) will also apply. This estimates your true DPS.',
    'Show stats for the minion instead of the player.',
    'Manage Spectres...',
    'Total from Item:',
    'Total from Tree:',
    'Total from Skill:',
    'Total from Pantheon:',
    '^7  Common:',
    'Build A only:',
    'Skill type: Attack',
    'Base flag: Melee',
    'Monster Tag: beast',
    'Skill: Cyclone',
    'Condition: Enemy has Bleeding',
    'When in slot #1',
    'Limited to 3',
    'Override: 5',
    '12% increased',
    '13% reduced',
    '9% more',
    '8% less',
    '19 base',
    '+19 base',
    '5 per 10 Intelligence, Condition: Enemy has Bleeding',
    '50% of Enemy Life, Skill: Cyclone',
    'All Types:',
    'Effective Impact',
    'Beam Chains',
    'Compare Build',
    'Cyclone (Mirage)',
    'Best Bleed DPS',
    'Full DoT DPS',
    'Condition: Enemy has Bleeding',
    'Attack, Condition: Enemy has Bleeding',
    'Spell, Skill type: Attack, Physical',
    'Melee, per 10 Strength',
]
print('\n翻译结果：')
for s in tests:
    out = I18n.T(s)
    flag = 'OK ' if out != s else 'MISS'
    print(flag, repr(s.split('\n')[0][:60]), '->', repr(out.split('\n')[0][:100]))
