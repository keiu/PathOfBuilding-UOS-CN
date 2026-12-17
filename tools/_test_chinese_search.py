import os
from lupa import LuaRuntime

R = os.path.dirname(os.getcwd()).replace('\\', '/')
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute('''
package.path = "%s/src/?.lua;" .. package.path
ROOT = "%s"
function ConPrintf(...) end
function ConPrint(...) print(...) end
function LoadModule(n) return assert(loadfile(ROOT .. "/src/" .. n .. ".lua"))() end
colorCodes = setmetatable({}, { __index = function() return "^7" end })
function newClass(name, ...)
    local c = { }
    c.__index = c
    setmetatable(c, { __call = function(self, ...)
        local o = setmetatable({ }, self)
        if self[name] then self[name](self, ...) end
        return o
    end })
    return c
end
function wipeTable(t) for k in pairs(t) do t[k] = nil end end
function copyTable(t) local o = { } for k, v in pairs(t) do o[k] = v end return o end
function PCall(f, ...) local ok, a, b = pcall(f, ...) if not ok then return true, nil end return false, a, b end
function string:split(sep)
    local t = { }
    if self:sub(1, 1) == sep then t[#t + 1] = "" end
    for s in self:gmatch("([^" .. sep .. "]+)") do t[#t + 1] = s end
    return t
end
bit = { band = function() return 0 end, rshift = function() return 0 end }
launch = { devMode = false }
function string:matchOrPattern(pattern) return self:find(pattern, 1, false) ~= nil end
package.preload["Classes.GemTooltip"] = function() return { } end
I18n = require("Modules.I18n")
''' % (R, R))

T = lua.globals().I18n.SearchVariants
print('=== SearchVariants ===')
for s in ['Fireball', 'The Anvil', 'Fire Damage', '火焰伤害', '(5-10)% increased Fire Damage']:
    out = lua.execute('local t = I18n.SearchVariants(...) return table.concat(t, " / ")', s)
    print(' ', repr(s), '->', out)

# --- GemSelectControl.BuildList ---
def load_class(path, name):
    src = open(path, encoding='utf-8').read()
    src += '\n_G.__TEST_CLASS = %s\n' % name
    lua.execute(src)
    return lua.globals().__TEST_CLASS

GS = load_class(R + '/src/Classes/GemSelectControl.lua', 'GemSelectClass')
print('\n=== 宝石名称中文搜索 ===')
lua.execute('''
GEMS = {
    a = { name = "Fireball", tags = { fire = true, spell = true } },
    b = { name = "Added Fire Damage", tags = { fire = true, support = true } },
    c = { name = "Frostbolt", tags = { cold = true, spell = true } },
}
''')

# call method on plain table with GSC metatable
script = '''
local q = ...
local self = setmetatable({
    controls = { scrollBar = { offset = 0 } },
    list = { }, mode = "", gems = GEMS,
    FilterSupport = function() return true end,
    SortGemList = function(self, l) table.sort(l) end,
}, GSC)
self:BuildList(q)
local names = { }
for _, id in ipairs(self.list) do if self.gems[id] then names[#names+1] = self.gems[id].name end end
return table.concat(names, "|")
'''
lua.globals().GSC = GS
for q in ['火球', '火焰', '附加火焰', 'fire', '冰霜', ':火焰:']:
    out = lua.execute(script, q)
    print(' ', repr(q), '->', out)

# --- PassiveTreeView.DoesNodeMatchSearchParams ---
PTV = load_class(R + '/src/Classes/PassiveTreeView.lua', 'PassiveTreeViewClass')
print('\n=== 天赋节点中文搜索 ===')
lua.globals().PTV = PTV
lua.execute('TESTNODE = { dn = "Fire Damage", sd = { "5% increased Fire Damage" }, mods = { { list = {} } }, type = "Normal" }')
for q in ['火焰伤害', '火焰', 'Fire Damage', 'fire', '处决者', '法师之血', '火伤']:
    out = lua.execute('''
local q = ...
local self = setmetatable({ searchParams = { q:lower() }, searchHasChinese = I18n.HasNonASCII(q) }, PTV)
return self:DoesNodeMatchSearchParams(TESTNODE) and "MATCH" or "NO"
''', q)
    print(' ', repr(q), '->', out)

# --- ItemDBControl.DoesItemMatchFilters ---
IDC = load_class(R + '/src/Classes/ItemDBControl.lua', 'ItemDBClass')
print('\n=== 物品库中文搜索 ===')
lua.globals().IDC = IDC
lua.execute('''
TESTITEM = {
    name = "The Anvil", type = "Amulet", rarity = "UNIQUE", source = false, league = false,
    base = { }, requirements = { }, explicitModLines = { }, implicitModLines = { },
    enchantModLines = { }, baseModList = { },
}
BELTITEM = {
    name = "Mageblood, Heavy Belt", type = "Belt", rarity = "UNIQUE", source = false, league = false,
    base = { }, requirements = { }, explicitModLines = { }, implicitModLines = { },
    enchantModLines = { }, baseModList = { },
}
-- 真实数据：Mageblood 的 source 是 "No longer obtainable"，默认 Obtainable(selIndex=1) 会挡掉它
UNOBTAINABLE_BELT = {
    name = "Mageblood, Heavy Belt", type = "Belt", rarity = "UNIQUE", source = "No longer obtainable", league = false,
    base = { }, requirements = { }, explicitModLines = { }, implicitModLines = { },
    enchantModLines = { }, baseModList = { },
}
BATTLEMAGE_ITEM = {
    name = "Cadigan's Crown, Runic Crown", type = "Helmet", rarity = "UNIQUE", source = false, league = false,
    base = { }, requirements = { }, explicitModLines = { { line = "Battlemage" } }, implicitModLines = { },
    enchantModLines = { }, baseModList = { },
}
''')
for q in ['信念之砧', '信念', 'Anvil', '琥珀']:
    out = lua.execute('''
local q = ...
local sel = { selIndex = 1 }
local self = setmetatable({
    dbType = "UNIQUE",
    controls = { slot = sel, type = sel, league = sel, obtainable = sel, requirement = sel,
                 search = { buf = q }, searchMode = sel },
    slotList = {"Any slot"}, typeList = {"Any type"},
    itemsTab = { build = { characterLevel = 100, calcsTab = { mainOutput = { Str=100, Dex=100, Int=100 } },
                           data = { weaponTypeInfo = {} } } },
}, IDC)
    local r = self:DoesItemMatchFilters(TESTITEM)
    return r and "MATCH" or "NO"
''', q)
    print(' ', repr(q), '->', out)

print('\n=== 法师之血,重革腰带 中文搜索 ===')
for q in ['法师之血,重革腰带', '法师之血，重革腰带', '法师之血 重革腰带', '法师之血', '重革腰带',
          '法师', '血', '重革', '腰带', '法师血', '血,腰带', 'Mage', 'Heavy', 'mage heavy', '之血']:
    out = lua.execute('''
local q = ...
local sel = { selIndex = 1 }
local self = setmetatable({
    dbType = "UNIQUE",
    controls = { slot = sel, type = sel, league = sel, obtainable = sel, requirement = sel,
                 search = { buf = q }, searchMode = sel },
    slotList = {"Any slot"}, typeList = {"Any type"},
    itemsTab = { build = { characterLevel = 100, calcsTab = { mainOutput = { Str=100, Dex=100, Int=100 } },
                           data = { weaponTypeInfo = {} } } },
}, IDC)
    local r = self:DoesItemMatchFilters(BELTITEM)
    return r and "MATCH" or "NO"
''', q)
    print(' ', repr(q), '->', out)

print('\n=== 中文部分名称：名称命中优先，避免被词缀淹没 ===')
for item_name, mode_index in [('BELTITEM', 1), ('BATTLEMAGE_ITEM', 1), ('BATTLEMAGE_ITEM', 3)]:
    out = lua.execute('''
local itemName, modeIndex = ...
local sel = { selIndex = 1 }
local self = setmetatable({
    dbType = "UNIQUE",
    controls = { slot = sel, type = sel, league = sel, obtainable = sel, requirement = sel,
                 search = { buf = "法师" }, searchMode = { selIndex = modeIndex } },
    slotList = {"Any slot"}, typeList = {"Any type"},
    itemsTab = { build = { characterLevel = 100, calcsTab = { mainOutput = { Str=100, Dex=100, Int=100 } },
                           data = { weaponTypeInfo = {} } } },
}, IDC)
    local r = self:DoesItemMatchFilters(_G[itemName])
    return r and "MATCH" or "NO"
''', item_name, mode_index)
    print(' ', item_name, 'mode=' + str(mode_index), '->', out)

print('\n=== 列表级名称优先：搜「法师」只保留名称命中的法师之血 ===')
lua.execute('''
TESTDB = { list = { a = BELTITEM, b = BATTLEMAGE_ITEM } }
''')
out = lua.execute('''
local sel = { selIndex = 1 }
local self = setmetatable({
    dbType = "UNIQUE", db = TESTDB, sortOrder = { { key = "name", dir = "ASCEND" } },
    controls = { slot = sel, type = sel, league = sel, obtainable = sel, requirement = sel,
                 search = { buf = "法师" }, searchMode = sel },
    slotList = {"Any slot"}, typeList = {"Any type"},
    itemsTab = { build = { characterLevel = 100, outputRevision = 0,
                           calcsTab = { mainOutput = { Str=100, Dex=100, Int=100 } },
                           data = { weaponTypeInfo = {} } } },
}, IDC)
self:ListBuilder()
local names = { }
for _, item in ipairs(self.list) do names[#names+1] = item.name end
return table.concat(names, "|")
''')
print(' ', out)

print('\n=== 真实场景：默认 Obtainable 过滤下搜「法师」仍能找到不可获得的法师之血 ===')
lua.execute('TESTDB2 = { list = { a = UNOBTAINABLE_BELT, b = BATTLEMAGE_ITEM } }')
out = lua.execute('''
local sel = { selIndex = 1 }
local self = setmetatable({
    dbType = "UNIQUE", db = TESTDB2, sortOrder = { { key = "name", dir = "ASCEND" } },
    controls = { slot = sel, type = sel, league = sel, obtainable = sel, requirement = sel,
                 search = { buf = "法师" }, searchMode = sel },
    slotList = {"Any slot"}, typeList = {"Any type"},
    itemsTab = { build = { characterLevel = 100, outputRevision = 0,
                           calcsTab = { mainOutput = { Str=100, Dex=100, Int=100 } },
                           data = { weaponTypeInfo = {} } } },
}, IDC)
self:ListBuilder()
local names = { }
for _, item in ipairs(self.list) do names[#names+1] = item.name end
return table.concat(names, "|")
''')
print(' ', out)

print('\n=== 名称模式(Names)下同样能找到不可获得的法师之血 ===')
out = lua.execute('''
local sel = { selIndex = 1 }
local self = setmetatable({
    dbType = "UNIQUE", db = TESTDB2, sortOrder = { { key = "name", dir = "ASCEND" } },
    controls = { slot = sel, type = sel, league = sel, obtainable = sel, requirement = sel,
                 search = { buf = "法师" }, searchMode = { selIndex = 2 } },
    slotList = {"Any slot"}, typeList = {"Any type"},
    itemsTab = { build = { characterLevel = 100, outputRevision = 0,
                           calcsTab = { mainOutput = { Str=100, Dex=100, Int=100 } },
                           data = { weaponTypeInfo = {} } } },
}, IDC)
self:ListBuilder()
local names = { }
for _, item in ipairs(self.list) do names[#names+1] = item.name end
return table.concat(names, "|")
''')
print(' ', out)

print('\n=== 无名称命中时仍搜词缀：搜「战斗法师」保留词缀命中项 ===')
out = lua.execute('''
local sel = { selIndex = 1 }
local self = setmetatable({
    dbType = "UNIQUE", db = TESTDB, sortOrder = { { key = "name", dir = "ASCEND" } },
    controls = { slot = sel, type = sel, league = sel, obtainable = sel, requirement = sel,
                 search = { buf = "战斗法师" }, searchMode = sel },
    slotList = {"Any slot"}, typeList = {"Any type"},
    itemsTab = { build = { characterLevel = 100, outputRevision = 0,
                           calcsTab = { mainOutput = { Str=100, Dex=100, Int=100 } },
                           data = { weaponTypeInfo = {} } } },
}, IDC)
self:ListBuilder()
local names = { }
for _, item in ipairs(self.list) do names[#names+1] = item.name end
return table.concat(names, "|")
''')
print(' ', out)

print('\n=== 中文名称反查命中后，其他下拉框仍需生效 ===')
lua.execute('''
function ZH_LIST_TEST(slotIdx, typeIdx, obtainIdx, reqIdx, charLevel, reqLevel)
    local item = UNOBTAINABLE_BELT
    item.GetPrimarySlot = function() return "Belt" end
    item.requirements = { level = reqLevel, strMod = 0, dexMod = 0, intMod = 0 }
    local function sel(i) return { selIndex = i } end
    local self = setmetatable({
        dbType = "UNIQUE", db = { list = { a = item } }, sortOrder = { { key = "name", dir = "ASCEND" } },
        controls = { slot = sel(slotIdx), type = sel(typeIdx), league = sel(1),
                     obtainable = sel(obtainIdx), requirement = sel(reqIdx),
                     search = { buf = "法师" }, searchMode = sel(1) },
        slotList = { "Any slot", "Weapon 1" }, typeList = { "Any type", "Amulet", "Belt" },
        itemsTab = { build = { characterLevel = charLevel, outputRevision = 0,
                               calcsTab = { mainOutput = { Str=100, Dex=100, Int=100 } },
                               data = { weaponTypeInfo = {} } } },
    }, IDC)
    self:ListBuilder()
    local names = { }
    for _, it in ipairs(self.list) do names[#names+1] = it.name end
    return table.concat(names, "|")
end
''')
# 参数: 名称, 槽位, 类型, 获取来源, 需求, 角色等级, 物品需求等级, 期望
dropdown_cases = [
    ('默认全部', 1, 1, 1, 1, 100, 0, 'Mageblood, Heavy Belt'),
    ('槽位不匹配(Weapon 1)', 2, 1, 1, 1, 100, 0, ''),
    ('类型不匹配(Amulet)', 1, 2, 1, 1, 100, 0, ''),
    ('类型匹配(Belt)', 1, 3, 1, 1, 100, 0, 'Mageblood, Heavy Belt'),
    ('获取来源=Unobtainable', 1, 1, 3, 1, 100, 0, 'Mageblood, Heavy Belt'),
    ('获取来源=Core Drop Pool', 1, 1, 8, 1, 100, 0, ''),
    ('需求等级高于角色', 1, 1, 1, 2, 10, 100, ''),
]
for label, slot_i, type_i, obt_i, req_i, char_lv, req_lv, expected in dropdown_cases:
    out = lua.execute('return ZH_LIST_TEST(...)', slot_i, type_i, obt_i, req_i, char_lv, req_lv) or ''
    ok = 'OK' if out == expected else 'FAIL'
    print('  [%s] %s -> %r (期望 %r)' % (ok, label, out, expected))
