-- Path of Building - Simplified Chinese I18n module (core)
-- ---------------------------------------------------------------------------
-- 作用：在绘制层拦截 DrawString / DrawStringWidth / DrawStringCursorIndex，
--       把英文 UI 文案替换为简体中文。源码保持英文，便于跟随上游更新。
--
-- 设计要点：
--   1) 默认「整串精确匹配」：去掉开头颜色码后完全相等才替换。
--      绝不做子串全局替换，否则 "Items" 会误伤 "...Damage with Items" 等
--      计算/词缀文本，导致解析或显示错乱。
--   2) 颜色码原样保留：^7 / ^8 / ^xFF7700 等前缀拼回译文。
--      含中间颜色码的复杂串，请把「完整原文」作为 key 放进词典模块。
--   3) 动态文本用 patterns（Lua pattern -> 替换串）处理，需谨慎添加。
--   4) 带缓存，绘制热路径无额外开销。
--   5) 防重复 hook，F5 重载后不会嵌套包裹。
--
-- 词典拆分：全部词条按语言放在 src/Modules/I18n/<语言>/*.lua，每个文件只 return 一张表。
-- 当前语言包为 zh_CN（简体中文）。新增语言时复制 zh_CN 目录为新语言目录，
-- 再改下面的 LOCALE（或在载入本模块前设置 _G.I18N_LOCALE），核心逻辑无需改动。
-- 本文件只保留核心逻辑与装载顺序，避免单个文件过大。新增词条请编辑对应的
-- 分类模块（或运行 tools/ 下相应脚本），不要再把词条写回本文件。
-- ---------------------------------------------------------------------------

local I18n = { }
I18n.enabled = true
I18n.stats = { hit = 0, miss = 0 }

-- 跨行 implicit 续句：PoB 把一条完整 implicit 存成两行 modLine，
-- 第一行词典里已译成完整中文（含数值），第二行只是上半句的续句。
-- 绘制时第二行单独跳过，避免视觉上被拆成两行。
local MERGE_CONTINUATIONS = {
	"a Stunning Hit in the past 2 seconds",
	"your maximum number of Power Charges",
	"have 100% reduced Life Regeneration Rate",
	"Shield Recharge Rate at (10-15)% of their value",
	"their Maximum Life as Physical Damage",
}
function I18n.IsMergeContinuation(s)
	if not I18n.enabled or type(s) ~= "string" then return false end
	for _, body in ipairs(MERGE_CONTINUATIONS) do
		if s:find(body, 1, true) then return true end
	end
	return false
end

-- 所有分类词典按顺序写入同一张表；顺序与拆分前的单文件保持一致，
-- 因此即使有重复 key，后者覆盖前者的行为也不变。
local dict = { }
I18n.dict = dict

-- 风味文本（flavour text）中文行集合：国服复制会带上这些行，它们不是词缀，
-- 物品文本反查时要丢弃，否则会被 ParseRaw 当显式词缀显示成「Not supported」。
-- loadDicts 加载 flavour 词典时顺带填充（多行词条按行拆开）。
local flavourZhLines = { }

-- 语言目录（zh_CN / en_US）；缺省简体中文，可由启动前设置的全局变量覆盖。
-- 简中汉化：启动时从 Settings.xml 的 <Misc locale="..."> 读取选项窗口所选语言，
-- 选 en_US 时关闭全部翻译，界面恢复英文原文（重启生效）。
local function readSavedLocale()
	if _G.I18N_LOCALE then return _G.I18N_LOCALE end
	local okScript, scriptPath = pcall(GetScriptPath)
	local okUser, userPath = pcall(GetUserPath)
	local candidates = { }
	if okScript and scriptPath then
		candidates[#candidates + 1] = scriptPath .. "/Settings.xml"
	end
	if okUser and userPath then
		candidates[#candidates + 1] = userPath .. "/Path of Building/Settings.xml"
	end
	for _, path in ipairs(candidates) do
		local f = io.open(path, "r")
		if f then
			local content = f:read("*a")
			f:close()
			local misc = content:match("<Misc[^>]*>")
			local loc = misc and misc:match('locale="([%w_]+)"')
			if loc == "zh_CN" or loc == "en_US" then
				return loc
			end
		end
	end
	return "zh_CN"
end

local LOCALE = readSavedLocale()
-- 词典源固定为简中：en_US 下也需要它来做「自定义修正中文→英文」反查；
-- 界面显示是否翻译由 I18n.enabled 控制，T() 在 en_US 会原样返回。
local DICT_PREFIX = "Modules/I18n/zh_CN/"
I18n.locale = LOCALE
I18n.dictPrefix = "Modules/I18n/" .. LOCALE .. "/"
-- 英文模式：不加载词典，绘制层翻译函数直接返回原文。
if LOCALE == "en_US" then
	I18n.enabled = false
end

local DICT_MODULES = {
	DICT_PREFIX .. "Common",
	DICT_PREFIX .. "DisplayStats", -- 显示属性标签（tooltip 比较数值行）
	DICT_PREFIX .. "Tabs",
	DICT_PREFIX .. "Ascendancy_Class", -- 职业升华
	DICT_PREFIX .. "ConfigOptions",
	DICT_PREFIX .. "TabExtras",
	DICT_PREFIX .. "Gems",
	DICT_PREFIX .. "GemDescriptions", -- 技能宝石 description（整行，来自国服 poedb）
	DICT_PREFIX .. "CalcsLists", -- 计算页动态列表（BuffList/CombatList/CurseList）逐段词条
	DICT_PREFIX .. "CalcTips", -- 计算页 tooltip / 明细提示（计算模式、FormatModValue、Notes 列）
	DICT_PREFIX .. "StatDescriptions", -- skill_stat_descriptions
	DICT_PREFIX .. "ActiveSkillGemStatDescriptions", -- active_skill_gem_stat_descriptions
	DICT_PREFIX .. "AuraSkillStatDescriptions", -- aura_skill_stat_descriptions
	DICT_PREFIX .. "BannerAuraSkillStatDescriptions", -- banner_aura_skill_stat_descriptions
	DICT_PREFIX .. "BeamSkillStatDescriptions", -- beam_skill_stat_descriptions
	DICT_PREFIX .. "BuffSkillStatDescriptions", -- buff_skill_stat_descriptions
	DICT_PREFIX .. "BrandSkillStatDescriptions", -- brand_skill_stat_descriptions
	DICT_PREFIX .. "GemStatDescriptions", -- gem_stat_descriptions
	DICT_PREFIX .. "StatDescriptionsMain", -- stat_descriptions
	DICT_PREFIX .. "CurseSkillStatDescriptions", -- curse_skill_stat_descriptions
	DICT_PREFIX .. "DebuffSkillStatDescriptions", -- debuff_skill_stat_descriptions
	DICT_PREFIX .. "GraftStatDescriptions", -- graft_stat_descriptions
	DICT_PREFIX .. "MinionAttackSkillStatDescriptions", -- minion_attack_skill_stat_descriptions
	DICT_PREFIX .. "MinionSkillStatDescriptions", -- minion_skill_stat_descriptions
	DICT_PREFIX .. "MinionSpellDamageSkillStatDescriptions", -- minion_spell_damage_skill_stat_descriptions
	DICT_PREFIX .. "MinionSpellSkillStatDescriptions", -- minion_spell_skill_stat_descriptions
	DICT_PREFIX .. "MonsterStatDescriptions", -- monster_stat_descriptions
	DICT_PREFIX .. "OfferingSkillStatDescriptions", -- offering_skill_stat_descriptions
	DICT_PREFIX .. "SecondaryDebuffSkillStatDescriptions", -- secondary_debuff_skill_stat_descriptions
	DICT_PREFIX .. "SingleMinionSpellSkillStatDescriptions", -- single_minion_spell_skill_stat_descriptions
	DICT_PREFIX .. "TinctureStatDescriptions", -- tincture_stat_descriptions
	DICT_PREFIX .. "VariableDurationSkillStatDescriptions", -- variable_duration_skill_stat_descriptions
	DICT_PREFIX .. "recipe", -- tree.lua nodes.recipe（涂油配方）
	DICT_PREFIX .. "tree_stats", -- tree.lua nodes.stats（天赋节点属性）
	DICT_PREFIX .. "tree_reminder", -- tree.lua reminderText（天赋提示说明）
	DICT_PREFIX .. "tree_flavour", -- tree.lua nodes.flavourText（天赋节点风味文本）
	DICT_PREFIX .. "tree_names", -- tree.lua nodes.name（天赋节点名称）
	DICT_PREFIX .. "Bases", -- 装备基底
	DICT_PREFIX .. "Uniques", -- 传奇装备
	DICT_PREFIX .. "unique_mods", -- 传奇装备专属词缀（StatDescriptions 未覆盖的）
	DICT_PREFIX .. "flavour", -- 装备风味文本
	DICT_PREFIX .. "TimelessJewels", -- 军团/深渊珠宝节点名与描述（放末尾覆盖 StatDescriptions 的半翻译模板）
}
I18n.dictModules = DICT_MODULES

local function loadDicts()
	for _, name in ipairs(DICT_MODULES) do
		local ok, err = pcall(function()
			local entries = LoadModule(name)
			if type(entries) ~= "table" then
				error(("dictionary module '%s' did not return a table"):format(name))
			end
			for k, v in pairs(entries) do
				dict[k] = v
			end
			-- 装备风味文本：收集中文译文行，供 ReverseItemText 丢弃
			if name:match("flavour$") and not name:match("tree_flavour$") then
				for _, zh in pairs(entries) do
					if type(zh) == "string" then
						for line in zh:gmatch("([^\n]+)") do
							local t = line:gsub("^%s+", ""):gsub("%s+$", "")
							if t ~= "" and t ~= "..." then flavourZhLines[t] = true end
						end
					end
				end
			end
		end)
		if not ok and ConPrintf then
			ConPrintf("I18n dict load failed (%s): %s\n", name, tostring(err))
		end
	end
end
loadDicts()
I18n.loadDicts = loadDicts

-- 大小写回退索引：绘制层有少量文本以全小写出现（计算页 tip、部分标签），
-- 而词典 key 按英文原文大小写收录，整串精确匹配会失手。
-- 只做「完全相等的小写形式」回退，不做子串替换，避免误伤数据文本。
local lowerDict = { }
local function buildLowerDict()
	for k, v in pairs(dict) do
		if type(k) == "string" and type(v) == "string" then
			local lower = k:lower()
			if lowerDict[lower] == nil then
				lowerDict[lower] = k
			end
		end
	end
end
buildLowerDict()
I18n.rebuildLowerDict = buildLowerDict

-- ---------------------------------------------------------------------------
-- 动态文本模式：{ lua_pattern, replacement }
-- 仅在精确匹配失败、且模式命中时才替换。请写得尽量具体，避免误伤数据文本。
-- replacement 里 %1..%n 为捕获组；注意 Lua 里 '%' 需写成 '%%' 表示字面量。
-- ---------------------------------------------------------------------------
local patterns = {
	-- 例：{ "^(%^7)Save build as:", "%1保存BD为：" },
}
I18n.patterns = patterns

-- ---------------------------------------------------------------------------
-- 颜色码处理 ^
--   单字符色：^0..^9 / ^x? 之后的字母；十六进制色：^xRRGGBB（6 位 hex）
-- ---------------------------------------------------------------------------
local function prefixLen(s)
	local n = 0
	while true do
		local hex = s:match("^%^x%x%x%x%x%x%x", n + 1)
		if hex then
			n = n + #hex
		else
			local one = s:match("^%^%w", n + 1)
			if not one then break end
			n = n + #one
		end
	end
	return n
end

local cache = setmetatable({ }, { __mode = "k" })

-- ---------------------------------------------------------------------------
-- 数字归一化匹配（装备明文词缀）
--   Unique/稀有装备的词缀是数据里的明文行，数值可能是已 roll 的单值（"240%"），
--   也可能是未 roll 的范围（"(200-250)%"）。词典模板统一用 {0}/{1}... 表示。
--   关键：范围 "(200-250)" 必须作为「一个」token 映射到 {0}，而不能拆成两个数字
--   （旧逻辑生成 "({0}-{1})"，永远匹配不到 "{0}% increased Physical Damage"）。
-- ---------------------------------------------------------------------------
-- 扫描 s，按出现顺序收集数值 token。
--   token = { sign = "+"/"-"/"", digits = "200" 或 "(200-250)" }
--   同时返回 masked 串：原文片段与 "\1<index>\2" 标记交替拼接。
local function scanNumTokens(s)
	local tokens, parts = { }, { }
	local pos, len, start = 1, #s, 1
	while pos <= len do
		local ch = s:sub(pos, pos)
		local sign, numStart = "", pos
		if ch == "+" or ch == "-" then
			sign, numStart = ch, pos + 1
		end
		local c = s:sub(numStart, numStart)
		local digits, nextPos
		if c == "(" then
			-- 范围 (N-M)：整体作为一个 token 回填，保留括号（支持负数边界如 (-10-10)）
			local lo = s:match("^(%-?%d+%.?%d*)", numStart + 1)
			if lo then
				local dash = numStart + 1 + #lo
				if s:sub(dash, dash) == "-" then
					local hi = s:match("^(%-?%d+%.?%d*)", dash + 1)
					if hi then
						local close = dash + 1 + #hi
						if s:sub(close, close) == ")" then
							digits = "(" .. lo .. "-" .. hi .. ")"
							nextPos = close + 1
						end
					end
				end
			end
		elseif c ~= "" and c:match("%d") then
			local d = s:match("^(%d+%.?%d*)", numStart)
			if d then
				digits, nextPos = d, numStart + #d
			end
		end
		if digits then
			parts[#parts + 1] = s:sub(start, pos - 1)
			tokens[#tokens + 1] = { sign = sign, digits = digits }
			parts[#parts + 1] = "\1" .. (#tokens - 1) .. "\2"
			pos, start = nextPos, nextPos
		else
			pos = pos + 1
		end
	end
	parts[#parts + 1] = s:sub(start)
	return tokens, table.concat(parts)
end

-- 构造归一化 key。literalSet[i]=true 时第 i 个 token 保留原样（用于模板中的固定数字，
-- 如 "per 10 Intelligence" 里的 10）；其余 token -> {n} 占位符。
--   signed=false: 保留 +/- 字面量；signed=true : 带符号 token -> {n:+d}
--   返回 key, phIndex（占位符序号 -> token 下标）, 占位符个数
local function buildNormKey(masked, tokens, signed, literalSet)
	local phIndex, nph = { }, 0
	local key = masked:gsub("\1(%d+)\2", function(idxStr)
		local i = tonumber(idxStr) + 1
		local tok = tokens[i]
		if literalSet and literalSet[i] then
			return tok.sign .. tok.digits
		end
		nph = nph + 1
		phIndex[nph] = i
		if signed and tok.sign ~= "" then
			return "{" .. (nph - 1) .. ":+d}"
		end
		return tok.sign .. "{" .. (nph - 1) .. "}"
	end)
	return key, phIndex, nph
end

local function numericTemplate(s)
	local tokens, masked = scanNumTokens(s)
	local count = #tokens
	if count == 0 then return nil end
	-- 词典模板中部分数字是固定的（如 "per 10 Intelligence"），全部替换为占位符会失配。
	-- 依次尝试：全部占位符 → 保留第 1 个原样 → 保留第 2 个原样 → ...（覆盖单固定数字的情形）
	local variants = { { } }
	for i = 1, count do variants[#variants + 1] = { [i] = true } end
	for _, lit in ipairs(variants) do
		for _, signed in ipairs({ false, true }) do
			local key, phIndex, nph = buildNormKey(masked, tokens, signed, lit)
			local zh = dict[key]
			if zh then
				-- 译文必须为每个占位符保留 {n} 或 {n:...}，否则放弃（避免残留占位符）
				local ok = true
				for j = 0, nph - 1 do
					if not zh:find("{" .. j .. "}", 1, true) and not zh:find("{" .. j .. ":", 1, true) then
						ok = false; break
					end
				end
				if ok then
					-- 回填：{n:+d} -> 带符号数值；{n}/{n:d} -> 数值（范围整体保留括号）
					local out = zh:gsub("{(%d+)([^}]*)}", function(n, fmt)
						local tok = tokens[phIndex[tonumber(n) + 1]]
						if not tok then return "{" .. n .. fmt .. "}" end
						if fmt == ":+d" then
							local sign = tok.sign
							if sign == "" then sign = "+" end
							return sign .. tok.digits
						end
						return tok.digits
					end)
					return out
				end
			end
		end
	end
	return nil
end

-- ---------------------------------------------------------------------------
-- 伤害/计算明细里的灰色注释：^8(base damage from weapon)
--   这类行数值是动态的，整行查词不可能命中；只翻译 ^8(...) 内的固定短语，
--   数字、颜色码和公式结构原样保留。短语也支持 {0} 数字模板。
-- ---------------------------------------------------------------------------
local function translateColorParens(s)
	local out, pos, changed = s, 1, false
	while true do
		local a, b = out:find("%^8%b()", pos)
		if not a then break end
		local inner = out:sub(a + 3, b - 1)
		if inner:match("[A-Za-z]") and inner ~= "Not supported in PoB yet" then
			local zh = dict[inner] or numericTemplate(inner)
			if zh and zh ~= inner then
				local repl = "^8（" .. zh .. "）"
				out = out:sub(1, a - 1) .. repl .. out:sub(b + 1)
				changed = true
				pos = a + #repl + 1
			else
				pos = b + 1
			end
		else
			pos = b + 1
		end
	end
	if changed then return out end
	return nil
end

-- 单段 mod：整串 -> 去颜色码整串 -> 数值模板（由 numericTemplate 回填）
local function translateModTextPiece(s)
	local zh = dict[s]
	if zh and zh ~= s then return zh end
	local plen = prefixLen(s)
	if plen > 0 then
		zh = dict[s:sub(plen + 1)]
		if zh then return s:sub(1, plen) .. zh end
	end
	zh = numericTemplate(s)
	if zh and zh ~= s then return zh end
end

-- PoB 数据用 "/" 把一条前缀/后缀里的多个 mod 拼在一起，例如
--   "+(26-30) to maximum Mana/Regenerate 2 Mana per second"
-- 整串数值模板无法命中，逐段翻译后再拼回；只有每段都命中才采用，避免误伤
-- 普通 UI 文案里的斜杠。
local function translateSlashModText(s)
	if not s or not s:find("/", 1, true) then return nil end
	local parts, pos = { }, 1
	while true do
		local a, b = s:find("/", pos, true)
		if not a then
			parts[#parts + 1] = s:sub(pos)
			break
		end
		parts[#parts + 1] = s:sub(pos, a - 1)
		pos = b + 1
	end
	local out, changed = { }, false
	for i, part in ipairs(parts) do
		local zh = translateModTextPiece(part)
		if not zh then return nil end
		if zh ~= part then changed = true end
		out[i] = zh
	end
	if changed then return table.concat(out, "/") end
end

-- ---------------------------------------------------------------------------
-- 物品页「添加词缀」弹窗里动态拼接的 mod label：
--   a) Crafting Bench / Veiled / Fossil 等来源： "<mod> ^8(Prefix|Suffix)" 或
--      "<mod> (Prefix|Suffix)"。词缀主体带数值范围，需数字归一化；前后缀
--      单独查词。整串查词必失配，故拆开翻译再拼回。
--   b) Essence 来源： "<essence name>   ^8[<mod>] (Prefix|Suffix)"。
--      精华名、方括号内词缀、前后缀分别翻译（方括号 translateColorParens 不处理）。
-- 只有主体确实命中词条才采用，避免误伤其它含 ^8 的普通文本。
-- ---------------------------------------------------------------------------
local function translateCraftModLabel(s)
	-- 只用 prefixLen 剥颜色码：旧正则的 %d* 会把 "100% chance..." 开头的数值
	-- 误当成颜色码前缀，导致词缀主体从 "% chance..." 开始而查不到词条。
	local plen = prefixLen(s)
	local prefix, core = s:sub(1, plen), s:sub(plen + 1)
	local body, suffixType = core:match("^(.-)%s+%^8%((%a+)%)$")
	if not body then
		body, suffixType = core:match("^(.-)%s+%((%a+)%)$")
	end
	if not body or (suffixType ~= "Prefix" and suffixType ~= "Suffix") then return nil end
	-- 含 "/" 的复合词缀必须先逐段整串查词；否则 translateModTextPiece 内部的
	-- numericTemplate 会对整串逐词替换，把已收录的整条词条打成半英半中的乱码。
	local zhBody = (body:find("/", 1, true) and translateSlashModText(body) or nil)
		or translateModTextPiece(body) or translateSlashModText(body)
	if not zhBody or zhBody == body then return nil end
	return prefix .. zhBody .. " ^8（" .. (dict[suffixType] or suffixType) .. "）"
end

local function translateEssenceModLabel(s)
	local essence, body, affixType = s:match("^(.+)%s%s%s%^8%[(.-)%]%s%((%a+)%)$")
	if not essence then return nil end
	if affixType ~= "Prefix" and affixType ~= "Suffix" then return nil end
	local zhEssence = dict[essence]
	local zhBody = (body:find("/", 1, true) and translateSlashModText(body) or nil)
		or translateModTextPiece(body) or translateSlashModText(body)
	if not zhEssence or not zhBody then return nil end
	return zhEssence .. "   ^8[" .. zhBody .. "] (" .. (dict[affixType] or affixType) .. ")"
end

-- ---------------------------------------------------------------------------
-- 最大承受（Maximum Hit Taken）tooltip 的 breakdown 行：
--   CalcDefence.incomingDamageBreakdown 生成 "\t%d "..colorCode..名称.." ^7(%d remaining)"。
--   数值、颜色码和括号后缀都是动态的，整串查词必然失配；这里逐段翻译名称与后缀，
--   只接受「名称确实有词条」的行，避免误伤其它带数字的 tooltip 文本。
-- ---------------------------------------------------------------------------
local function translateIncomingDamageLine(s)
	-- 注意：CalcBreakdownControl 绘制前会调用 formatNumSep，数值可能带千位逗号（如 "1,539"）
	local lead, rest = s:match("^(%s*[%d,]+%s+)(.+)$")
	if not lead then return nil end
	local plen = prefixLen(rest)
	if plen == 0 then return nil end
	local prefix, body = rest:sub(1, plen), rest:sub(plen + 1)

	-- 带 "(N remaining)" 后缀的行
	local name, inner = body:match("^(.-)%s+%^7%(([^)]*)%)$")
	if name and inner and inner:match("^%d+ remaining$") then
		local zhTail = numericTemplate("(" .. inner .. ")")
		if not zhTail then return nil end
		local zhName = dict["Breakdown:" .. name] or dict[name]
		if not zhName then
			local dmg, kind = name:match("^(%a+) (Aegis charge)$")
			if not dmg then dmg, kind = name:match("^(%a+) (Guard charge)$") end
			if dmg then zhName = (dict[dmg] or dmg) .. (dict[kind] or kind) end
		end
		if not zhName then return nil end
		return lead .. prefix .. zhName .. " ^7" .. zhTail
	end

	-- 无后缀的行：Ward / Overkill damage / Life ^7Loss Prevented 等
	local zh = dict["Breakdown:" .. body] or dict[body]
	if not zh then return nil end
	return lead .. prefix .. zh
end

-- 最大命中公式末行："= 36,129 ^8maximum survivable enemy damage (approximate)"
-- 数值带千位逗号，可选 (approximate) 后缀，整串查词无法命中。
local function translateMaxHitFormulaLine(s)
	local lead, phrase, tail = s:match("^(= [%d,]+ %^8)(maximum survivable enemy damage)(.*)$")
	if not lead then return nil end
	local zh = dict[phrase]
	if not zh then return nil end
	tail = tail or ""
	local approx = tail:match("^%s*%((.-)%)$")
	if approx then
		local zhApprox = dict["(" .. approx .. ")"]
		if zhApprox then tail = " " .. zhApprox end
	end
	return lead .. zh .. tail
end

-- 最大击中伤害明细表首列："^7100% as Fire"
local function translateDamageConversionRow(s)
	local plen = prefixLen(s)
	local prefix, body = s:sub(1, plen), s:sub(plen + 1)
	local pct, dtype = body:match("^(%d+)%% as (%a+)$")
	if not pct then return nil end
	local zh = dict[dtype]
	if not zh then return nil end
	return prefix .. pct .. "% 转为" .. zh
end

-- 通用规则：固定标签（词典里以 ":" 结尾的 key）+ 动态后缀。
-- 覆盖 "Current build:  <BD名>"、"^7Item sockets: <孔位串>" 等所有同类行：
-- 只翻译开头的固定标签，动态部分原样保留；词典里其它以冒号结尾的标签自动生效。
local function translateLabelPrefixLine(s)
	-- 多行 Label（如 Usage Tips 完整块）交给后面的长行兜底 + 短标题补翻，
	-- 避免这里提前命中后跳过项目符号行。
	if s:find("\n", 1, true) then return nil end
	-- 允许前导空白与颜色码
	local ws = s:match("^[ \t]*")
	local rest = s:sub(#ws + 1)
	local plen = prefixLen(rest)
	local prefix = rest:sub(1, plen)
	rest = rest:sub(plen + 1)
	local ws2 = rest:match("^[\t ]*")
	rest = rest:sub(#ws2 + 1)
	local colon = rest:find(":", 1, true)
	if not colon then return nil end
	local label = rest:sub(1, colon)
	local zh = dict[label]
	if not zh then return nil end
	-- 冒号后的值若有独立词条（如 Category: Helmet / Use specific base: Faithful Helmet），
	-- 一并翻译；没有则原样保留，避免误伤动态数字/名称。
	local tail = rest:sub(colon + 1)
	-- 仅对已知「标签: 枚举值」翻译值（类别 / 基底），其余动态值原样保留。
	if label == "Category:" or label == "Use specific base:" or label == "^7Category:" or label == "^7Use specific base:" then
		local trimmed = tail:match("^%s*(.-)%s*$")
		local zhVal = trimmed ~= "" and dict[trimmed] or nil
		if zhVal then
			local leadSpace = tail:match("^(%s*)")
			return ws .. prefix .. ws2 .. zh .. leadSpace .. zhVal
		end
	end
	return ws .. prefix .. ws2 .. zh .. tail
end

-- 涂油/附魔赋予天赋节点："Allocates Enigmatic Defence" / "Anoint Enigmatic Defence" /
-- "Remove Enigmatic Defence"（Anoint 弹窗的保存按钮）。这类行由 ItemsTab 动态拼出，
-- 节点名是词典里已有的 key，但整行带固定前缀，精确查词与数字模板都失配；
-- 用 "<Verb> {0}" 模板 + 节点名翻译，只有节点名确实有词条时才替换，避免误伤。
local ALLOCATE_VERBS = {
	{ prefix = "Allocates ", tpl = "Allocates {0}" },
	{ prefix = "Anoint ", tpl = "Anoint {0}" },
	{ prefix = "Remove ", tpl = "Remove {0}" },
}
local function translateAllocatesLine(s)
	local plen = prefixLen(s)
	local prefix, body = s:sub(1, plen), s:sub(plen + 1)
	for _, v in ipairs(ALLOCATE_VERBS) do
		if body:sub(1, #v.prefix) == v.prefix then
			local rest = body:sub(#v.prefix + 1)
			-- 禁断之火/肉：整行是 "Allocates <天赋名> if you have the matching modifier
			-- on Forbidden Flame/Flesh"。天赋名后带固定后缀，精确查词与数字模板都失配；
			-- 拆出天赋名 + 后缀模板，只在两者都有词条时替换。
			local name, suffix = rest:match("^(.-)( if you have the matching modifier on Forbidden [A-Za-z]+)$")
			if name and suffix then
				local zhName = dict[name]
				local zhTpl = dict[v.prefix .. "{0}" .. suffix]
				if zhName and zhTpl then
					return prefix .. (zhTpl:gsub("{0}", zhName))
				end
			end
			local zhName = dict[rest]
			if not zhName then return nil end
			local zhTpl = dict[v.tpl]
			if not zhTpl then return nil end
			return prefix .. (zhTpl:gsub("{0}", zhName))
		end
	end
	return nil
end

-- 侧栏数值后缀：Build.lua 给最大命中类统计拼 "^x808080 (Guard)" / "(Immune)"。
-- 数值本身是动态的，整串查词失配；只翻译括号内的固定后缀。
local function translateStatSuffix(s)
	local head, color, word = s:match("^(.-)(%^x808080)%s+%(([%a]+)%)$")
	if not head then return nil end
	local zh = dict[word]
	if not zh then return nil end
	return head .. color .. " （" .. zh .. "）"
end

-- 计算明细里的「= 数值 per second」行：
--   "= %.2f ^8casts per second"（CastRate）与 "= %.2f per second"（每秒损失/回复）。
--   短语本身已有词条，但前面带动态数值、中间可能夹 ^8 颜色码，整串查词与数字模板都失配。
local function translatePerSecondLine(s)
	local num, rest = s:match("^(= [%d,%.]+%s+)(.+)$")
	if not num then return nil end
	local color = ""
	if rest:sub(1, 1) == "^" then
		local p = prefixLen(rest)
		if p > 0 then color, rest = rest:sub(1, p), rest:sub(p + 1) end
	end
	local phrase, tail = rest:match("^(casts per second)(.*)$")
	if not phrase then phrase, tail = rest:match("^(per second)(.*)$") end
	if not phrase then return nil end
	local zh = dict[phrase]
	if not zh then return nil end
	return num .. color .. zh .. tail
end

-- ---------------------------------------------------------------------------
-- 装备 tooltip 基础属性行：灰色 label + 颜色码 + 数值
--   例：^x7F7F7FQuality: ^x8888FF+20%、^x7F7F7FArmour: ^7 1423、
--       ^x7F7F7FRequires ^x7F7F7FLevel ^x8888FF62, ... ^x7F7F7FStr
--   这类行的 label 是固定英文，数值/颜色动态。逐段翻译灰色 label，其余原样保留。
-- ---------------------------------------------------------------------------
local BASE_LABELS = {
	["Quality:"] = "品质：", ["Quality"] = "品质",
	["Chance to Block:"] = "格挡几率：",
	["Armour:"] = "护甲：", ["Armour"] = "护甲",
	["Evasion Rating:"] = "闪避值：", ["Evasion Rating"] = "闪避值",
	["Energy Shield:"] = "能量护盾：", ["Energy Shield"] = "能量护盾",
	["Ward:"] = "结界：", ["Ward"] = "结界",
	["Sockets:"] = "插槽：",
	["Physical Damage:"] = "物理伤害：",
	["Elemental Damage:"] = "元素伤害：",
	["Chaos Damage:"] = "混沌伤害：",
	["Total DPS:"] = "总每秒伤害：",
	["Elemental DPS:"] = "元素每秒伤害：",
	["Critical Strike Chance:"] = "暴击率：",
	["Attacks per Second:"] = "每秒攻击次数：",
	["Weapon Range:"] = "武器范围：",
	["Requires"] = "需要",
	["Requires Class"] = "职业需求",
	["Limited to:"] = "仅限：",
	["Level"] = "等级",
	["Str"] = "力量", ["Str,"] = "力量,",
	["Dex"] = "敏捷", ["Dex,"] = "敏捷,",
	["Int"] = "智慧", ["Int,"] = "智慧,",
	["Omni"] = "全知", ["Omni,"] = "全知,",
}
local function translateBaseLine(s)
	-- 仅处理以标准灰色前缀开头的 tooltip 基础属性行，避免误伤词缀文本
	if s:sub(1, 8) ~= "^x7F7F7F" then return nil end
	local changed = false
	local out = s:gsub("(%^x7F7F7F)([^%^]+)", function(prefix, text)
		local key = text:gsub("%s+$", "")
		local zh = BASE_LABELS[key]
		if zh then
			changed = true
			-- 若原文 label 后带空格，译文补回一个空格
			if text:match("%s$") then zh = zh .. " " end
			return prefix .. zh
		end
		-- Sockets: 这类 label 后跟空格+普通文本（无颜色码），需拆分首段 label
		local first, rest = text:match("^(%S+:%s+)(.+)$")
		if first then
			local labelKey = first:gsub("%s+$", "")
			local labelZh = BASE_LABELS[labelKey]
			if labelZh then
				changed = true
				-- 保留 label 与内容之间的空格
				return prefix .. labelZh .. " " .. rest
			end
		end
		return prefix .. text
	end)
	-- "Requires Class <colored name>"：灰色 label 已翻，后面带颜色的职业名也要翻。
	if s:find("Requires Class ", 1, true) then
		out = out:gsub("(%^x%x%x%x%x%x%x)(%a+)", function(prefix, name)
			local zh = dict[name]
			if zh then return prefix .. zh end
		end)
	end
	if changed then return out end
	return nil
end

-- ---------------------------------------------------------------------------
-- tooltip 比较数值行：颜色码 + 带符号数值 + 空格 + 属性标签 + 可选 (百分比)
--   例：^x33FF77+86 Effective Hit Pool (+4.2%)、^xDD0022-48 Intelligence Required
--       由 Build:CompareStatList 生成（valStr.." "..statData.label.." (pc%)"）。
--       只翻译中间的 label，数值/颜色/百分比原样保留。
-- ---------------------------------------------------------------------------
local function translateCompareLine(s)
	-- 去前缀颜色码
	local plen = prefixLen(s)
	local prefix, body = s:sub(1, plen), s:sub(plen + 1)
	-- 匹配：[+/-]数字 标签 [ (百分比)]
	-- 数值允许千位逗号（如 -134,102.5），否则装备比较行的标签无法命中词典。
	local val, label, pct = body:match("^([%+%-]?[%d,]+%.?%d*%%?)%s+(.-)%s+(%([%+%-]?[%d,]+%.?%d*%%%))$")
	if not (val and label) then
		-- 无百分比后缀的形式
		val, label = body:match("^([%+%-]?[%d,]+%.?%d*%%?)%s+(.+)$")
	end
	if not (val and label) then return nil end
	local zh = dict[label]
	if not zh then return nil end
	return prefix .. val .. " " .. zh .. (pct and (" " .. pct) or "")
end

-- ---------------------------------------------------------------------------
-- Gem tooltip 标签行：GemTooltip.addCommonGemInfo 把 label 与数值拼在同一条
-- DrawString 里（灰色前缀 + "Attack Speed: " + 颜色码 + 数值），整串查词必然
-- 失配。这里只汉化已知 label 和单位/资源词，数值与颜色码原样保留。术语按
-- poedb 国服技能页统一：消耗/攻击速度/攻击伤害/伤害效用/等级 等。
-- ---------------------------------------------------------------------------
local GEM_TOOLTIP_LABELS = {
	["Level"] = "等级",
	["Cost & Reservation Multiplier"] = "消耗与保留倍率",
	["Reservation Override"] = "保留覆盖",
	["Cooldown Time"] = "冷却时间",
	["Reservation"] = "保留",
	["Cost"] = "消耗",
	["Attack Speed"] = "攻击速度",
	["Attack Time"] = "攻击间隔",
	["Attack Damage"] = "攻击伤害",
	["Cast Time"] = "施法时间",
	["Critical Strike Chance"] = "暴击率",
	["Effectiveness of Added Damage"] = "伤害效用",
	["Quality"] = "品质",
	["Soul Gain Prevention"] = "灵魂获取阻止",
}

-- 按字面量替换（不用 Lua pattern），避免 % 被当成模式字符。
local function replacePlain(s, from, to)
	if not from or from == "" then return s end
	local pos = 1
	while true do
		local a, b = s:find(from, pos, true)
		if not a then break end
		s = s:sub(1, a - 1) .. to .. s:sub(b + 1)
		pos = a + #to
	end
	return s
end

-- 单位/资源/来源词按长度优先排列，避免 " Mana" 先把 "% Mana" 改坏。
local GEM_TOOLTIP_TAIL_RULES = {
	{ "% Unreserved Mana", "% 未保留魔力" },
	{ " Unreserved Mana", " 未保留魔力" },
	{ " Mana per second", " 点魔力每秒" },
	{ " Life per second", " 点生命每秒" },
	{ " Energy Shield per second", " 点能量护盾每秒" },
	{ " Souls Per Use", " 次使用灵魂" },
	{ "% Energy Shield", "% 能量护盾" },
	{ "% Mana", "% 魔力" },
	{ "% Life", "% 生命" },
	{ " Energy Shield", " 点能量护盾" },
	{ " Global Modifiers", " 全局修正" },
	{ " Socket Colour", " 插槽颜色" },
	{ "Global Modifiers", "全局修正" },
	{ "Socket Colour", "插槽颜色" },
	{ " Mana", " 点魔力" },
	{ " Life", " 点生命" },
	{ " Rage", " 点狂怒" },
	{ " of base", " 基础" },
	{ " (Max)", "（满级）" },
	{ " sec", " 秒" },
	{ " uses", " 次使用" },
	{ " Use", " 次使用" },
	{ " Souls", " 灵魂" },
	{ " Supports", " 辅助" },
	{ " Gem", " 宝石" },
	{ " Item", " 物品" },
	{ "Supports", "辅助" },
	{ "Gem", "宝石" },
	{ "Item", "物品" },
	{ "Instant", "瞬发" },
}

local function translateGemTooltipTail(rest)
	for _, rule in ipairs(GEM_TOOLTIP_TAIL_RULES) do
		rest = replacePlain(rest, rule[1], rule[2])
	end
	return rest
end

local function translateGemTooltipLine(s)
	local plen = prefixLen(s)
	local prefix, body = s:sub(1, plen), s:sub(plen + 1)

	-- label: value（value 可含中间颜色码，原样保留）
	local label, rest = body:match("^([^:]+):%s*(.+)$")
	if label and rest then
		local zh = GEM_TOOLTIP_LABELS[label]
		if zh then
			if label == "Attack Damage" then
				rest = replacePlain(rest, " of base", " 基础伤害")
			end
			return prefix .. zh .. "：" .. translateGemTooltipTail(rest)
		end
	end

	local n = body:match("^Limited to Level (%d+)$")
	if n then
		return prefix .. "限制为等级 " .. n
	end

	local level, gemTail = body:match("^(%d+) Levels from Gem(.*)$")
	if level then
		return prefix .. "来自宝石 " .. level .. " 级" .. translateGemTooltipTail(gemTail)
	end

	local sign, levels, source = body:match("^([%+%-])(%d+) Levels from (.+)$")
	if sign and levels then
		return prefix .. "来自" .. translateGemTooltipTail(source) .. " " .. sign .. levels .. " 级"
	end

	local quality, qSource = body:match("^([%+%-]?%d+%%) Quality from (.+)$")
	if quality then
		return prefix .. "来自" .. translateGemTooltipTail(qSource) .. " " .. quality .. " 品质"
	end

	-- ^x7F7F7FCan Store ^7%d ^x7F7F7FUse (%d Souls)：数字前夹了颜色码，不能按连续字面匹配。
	local storeUses = body:match("^Can Store %^%w(%d+)%s")
		or body:match("^Can Store %^x%x%x%x%x%x%x(%d+)%s")
	local storeSouls = body:match("(%d+) Souls")
	if storeUses and storeSouls then
		return prefix .. "可储存 " .. storeUses .. " 次使用（" .. storeSouls .. " 灵魂）"
	end

	return nil
end

-- ---------------------------------------------------------------------------
-- 计算页 tooltip / 明细表 Notes 列：
--   "Total from Item:"、"Skill type: Attack"、"When in slot #1" 这类行是
--   固定英文前缀 + 动态来源/变量名，整串查词永远失配。这里按前缀翻译，
--   动态部分逐词查词典（命中才替换），保留未收录的专有名词。
-- ---------------------------------------------------------------------------
local CALC_TIP_PREFIXES = {
	{ "Skill type: ", "技能类型：" },
	{ "Base flag: ", "基础标记：" },
	{ "Monster Tag: ", "怪物标签：" },
	{ "Skill: ", "技能：" },
	{ "Condition: ", "条件：" },
	{ "Limited to ", "限制为 " },
	{ "Override: ", "覆盖：" },
	{ "Modifier: ", "修正：" },
	{ "When in slot #", "位于槽位 #" },
}

local function translateCalcWord(w)
	if dict[w] then return dict[w], true end
	local lower = w:lower()
	if dict[lower] then return dict[lower], true end
	return w, false
end

local function translateCalcTail(tail)
	local zh = dict[tail] or numericTemplate(tail)
	-- 注意：调用方 translateCalcTags 会取第二个返回值判断是否翻译成功，
	-- 这里必须始终返回两个值，否则 hit 为 nil 会触发"比较 number 与 nil"错误。
	if zh then return zh, 1 end
	local hits = 0
	local out = tail:gsub("[%w_]+", function(w)
		local t, hit = translateCalcWord(w)
		if hit then hits = hits + 1 end
		return t
	end)
	return out, hits
end

local function translateCalcTipLine(s)
	local plen = prefixLen(s)
	local prefix, body = s:sub(1, plen), s:sub(plen + 1)
	if body:find("Not supported in PoB", 1, true) or body:find("level from", 1, true) then
		return nil
	end

	local src = body:match("^Total from (.+):$")
	if src then
		return prefix .. "来自 " .. translateCalcWord(src) .. "："
	end

	-- Full DPS 明细：技能名后拼 " (Mirage)"，整串查词失配，剥离后缀翻译主体
	local mirageBase = body:match("^(.-) %(Mirage%)$")
	if mirageBase then
		local zh = dict[mirageBase] or numericTemplate(mirageBase)
		if zh then return prefix .. zh .. "（幻象）" end
	end

	-- CompareCalcsHelpers: "^x808080  Common:" / "<label> only:"
	local indent = body:match("^(%s*)Common:$")
	if indent then return prefix .. indent .. "共同：" end
	local i2, label = body:match("^(%s*)(.+) only:$")
	if i2 and label then
		return prefix .. i2 .. translateCalcTail(label) .. " 仅："
	end

	for _, rule in ipairs(CALC_TIP_PREFIXES) do
		if body:sub(1, #rule[1]) == rule[1] then
			return prefix .. rule[2] .. translateCalcTail(body:sub(#rule[1] + 1))
		end
	end
	return nil
end

-- Notes 列：多条 tag 用 ", " 拼接；只在出现明确的计算页 tag 标记时逐段翻译。
local CALC_TAG_MARKERS = {
	"Condition", "Skill type:", "Base flag:", "Monster Tag:", "When in slot #",
	"Limited to ", "Skill: ", " per ", "% of ", "If ", "Not ",
}
local function translateCalcTags(s)
	if not s:find(", ", 1, true) or s:find("Not supported in PoB", 1, true) then return nil end
	local marked = false
	for _, marker in ipairs(CALC_TAG_MARKERS) do
		if s:find(marker, 1, true) then marked = true; break end
	end
	if not marked then return nil end

	local parts, pos = { }, 1
	while true do
		local a, b = s:find(", ", pos, true)
		if not a then
			parts[#parts + 1] = s:sub(pos)
			break
		end
		parts[#parts + 1] = s:sub(pos, a - 1)
		pos = b + 1
	end
	local out, hits = { }, 0
	for _, part in ipairs(parts) do
		local zh = translateCalcTipLine(part)
		if not zh then
			local perA, perB = part:match("^(.+) per (.+)$")
			if perA and perB then
				zh = "每 " .. translateCalcTail(perB) .. " " .. translateCalcTail(perA)
			else
				local pct, base = part:match("^(%d+)%% of (.+)$")
				if pct and base then
					zh = translateCalcTail(base) .. " 的 " .. pct .. "%"
				else
					local n, hit = translateCalcTail(part)
					if hit > 0 then zh = n end
				end
			end
		end
		if zh then
			out[#out + 1] = zh
			hits = hits + 1
		else
			out[#out + 1] = part
		end
	end
	if hits > 0 then return table.concat(out, ", ") end
	return nil
end

-- ---------------------------------------------------------------------------
-- DevMode Alt 的「词缀调试信息」兜底：
--   PassiveTreeView.addModInfoToTooltip 在 devModeAlt 下会把
--   "  ^2-40 = DamageTaken|MORE|1|-|" 这类内部公式追加到词缀行，
--   再拼 " ^8(Not supported in PoB yet)"；多条词缀有时还会被合成一行。
--   整串查词与模板匹配都因此失效。这里对纯 ASCII 长行按词典 key 长度
--   降序逐段替换，至少命中 2 段才采用，避免误伤普通英文。
-- ---------------------------------------------------------------------------
local longDictKeys
local function buildLongDictKeys()
	longDictKeys = { }
	for k in pairs(dict) do
		if #k >= 20 and not k:find("{", 1, true) and not k:find("\n", 1, true)
			and not k:find("%^") and not k:find("[^%g%s]") then
			longDictKeys[#longDictKeys + 1] = k
		end
	end
	table.sort(longDictKeys, function(a, b) return #a > #b end)
end

local function translateConcatenatedLine(s)
	if #s < 60 or s:find("[\128-\255]") then return nil end
	if not longDictKeys then buildLongDictKeys() end
	local out, hits = s, 0
	for _, k in ipairs(longDictKeys) do
		local i, j = out:find(k, 1, true)
		if i then
			out = out:sub(1, i - 1) .. dict[k] .. out:sub(j + 1)
			hits = hits + 1
			if hits >= 12 then break end
		end
	end
	if hits >= 2 then return out end
	return nil
end

function I18n.T(s)
	if not I18n.enabled or type(s) ~= "string" or s == "" then return s end
	local cached = cache[s]
	if cached ~= nil then return cached end

	local out
	-- 1.8) devModeAlt 物品词缀调试段：ItemTools.formatModLine 在 Alt 下会在行尾拼
	--      "   ^1'原始词缀'"。它接在 " ^8(Not supported in PoB yet)" 之后，
	--      使 2.6 的尾部匹配失配。先剥离调试段翻译主体，再单独翻译调试段并拼回。
	local dbgCore, dbgExtra = s:match("^(.-)%s+%^1'(.*)'$")
	if dbgCore and dbgExtra and #dbgExtra < 400 then
		local zhCore = I18n.T(dbgCore)
		local zhExtra = I18n.T(dbgExtra)
		if zhCore ~= dbgCore or zhExtra ~= dbgExtra then
			out = zhCore .. "   ^1'" .. zhExtra .. "'"
		end
	end
	-- 1) 整串精确匹配（含颜色码的完整原文也走这里）
	if not out then out = dict[s] end
	-- 1.3) 物品页「添加词缀」弹窗的动态 mod label 含 (Prefix|Suffix) 后缀，
	--      必须在任何逐词/逐段兜底之前拆开翻译，否则长英文串会被 translateConcatenatedLine
	--      等逐段替换成半英半中的乱码（例如解密来源的双匕首/双法杖词缀）。
	if not out and (s:match("%s%^8%((%a+)%)$") or s:match("%s%((%a+)%)$")) then
		out = translateEssenceModLabel(s) or translateCraftModLabel(s)
	end
	-- 1.5) 交易查询词缀（QueryMods/TradeSiteStats）带查询分隔符 "+"，实际显示为
	--      "+#%" 或 "++ to ..."（第二个 + 对应 #）。词典只收录 # 形式，这里
	--      仅在能明确映射到已有词条时归一化，避免误伤普通英文文案。
	if not out and not s:find("[\128-\255]") then
		local variant
		if s:sub(1, 3) == "+#%" then
			variant = "#" .. s:sub(3)
		elseif s:sub(1, 2) == "++" then
			variant = "+#" .. s:sub(3)
		end
		if variant and dict[variant] then
			out = dict[variant]
			-- "+#%" 的词典译文以 "#" 起头，补回查询分隔符 "+"，避免丢失加号含义
			if s:sub(1, 3) == "+#%" then out = "+" .. out end
		end
	end
	-- 2) 去掉开头颜色码后精确匹配，再拼回前缀
	if not out then
		local plen = prefixLen(s)
		if plen > 0 then
			local body = s:sub(plen + 1)
			local zh = dict[body]
			if zh then out = s:sub(1, plen) .. zh end
		end
	end
	-- 2.5) 列表行/下拉框：译文主体 + 尾部 ^9 状态后缀
	--      例：^xFF7700Bloodsoaked Medallion, Amber Amulet  ^9(Used in 'Default')
	--      主体命中词典即可翻译，后缀原样保留，避免动态套装名导致整串失配。
	if not out then
		local plen = prefixLen(s)
		local prefix = s:sub(1, plen)
		local body = s:sub(plen + 1)
		local head, tail = body:match("^(.-)(%s+%^9.-)$")
		if head and tail then
			local zh = dict[head]
			if zh then out = prefix .. zh .. tail end
		end
	end
	-- 2.6) PoB 不支持计算的 mod：绘制时会在行尾拼 " ^8(Not supported in PoB yet)"
	--      （Main.notSupportedTooltipText）。整串查词必然失配，故剥离该后缀查主体，
	--      命中后原样拼回。支持主体带颜色码（如 ^xF05050）或为^9后缀列表行。
	if not out then
		local head, tail = s:match("^(.-)(%s+%^8%(Not supported in PoB yet%))$")
		if head and tail then
			local zhTail = tail:gsub("Not supported in PoB yet", dict["Not supported in PoB yet"] or "Not supported in PoB yet")
			local zh = dict[head]
			if zh then
				out = zh .. zhTail
			else
				local plen = prefixLen(head)
				local body = head:sub(plen + 1)
				zh = dict[body]
				if zh then
					out = head:sub(1, plen) .. zh .. zhTail
				else
					-- 主体含范围数值（如 Blight has (20-30)% increased Hinder Duration）
					-- 精确查词仍失配，走数字归一化模板
					local tzh = numericTemplate(body)
					if tzh then out = head:sub(1, plen) .. tzh .. zhTail end
				end
			end
		end
	end
	-- 2.61) DevMode Alt 词缀调试后缀：
	--       PassiveTreeView.addModInfoToTooltip 会在有 node.mods[i].list 时把
	--       "  ^2-40 = DamageTaken|MORE|1|-|" 追加到词缀行，之后再拼
	--       " ^8(Not supported in PoB yet)"。调试串夹在中间使 2.6 失配。
	--       这里同时剥离尾部 ^8 后缀与 ^2 调试串，翻译主体后原样拼回。
	if not out then
		local plen = prefixLen(s)
		local prefix, body = s:sub(1, plen), s:sub(plen + 1)
		local core, nsTail = body:match("^(.-)(%s+%^8%(Not supported in PoB yet%))$")
		if not core then core, nsTail = body, "" end
		local base, dbg = core:match("^(.-)(%s+%^2.+)$")
		-- 调试串应很短且含 mod 参数分隔符 "|"；长串说明后面还拼了别的词缀，
		-- 交给 2.8 逐段翻译，否则会把后续词缀误当成调试信息原样留下。
		if base and dbg and #dbg < 180 and dbg:find("|", 1, true) then
			local zh = dict[base] or numericTemplate(base)
			if zh then
				local zhTail = nsTail:gsub("Not supported in PoB yet", dict["Not supported in PoB yet"] or "Not supported in PoB yet")
				out = prefix .. zh .. dbg .. zhTail
			end
		end
	end
	-- 2.65) 装备 tooltip 基础属性行（灰前缀 + label + 颜色码 + 数值）
	if not out then
		out = translateBaseLine(s)
	end
	-- 2.651) tooltip 比较数值行（颜色码 + 数值 + 属性标签 + 可选百分比）
	if not out then
		out = translateCompareLine(s)
	end
	-- 2.66) 传奇 tooltip 变体行：^xFFFF30Variant: Current (2 variants)
	--       动态数量后缀导致整串查词失败；剥离后缀查主体，并汉化后缀。
	if not out then
		local plen = prefixLen(s)
		local prefix, body = s:sub(1, plen), s:sub(plen + 1)
		local head, cnt = body:match("^(.-)%s+%((%d+)%s+variants?%)$")
		if head and cnt then
			local zh = dict[head]
			if zh then out = prefix .. zh .. " (" .. cnt .. " 个版本)" end
		end
	end
	-- 2.661) 传奇 tooltip 多选变体行：^xFFFF30Variants: A, B
	if not out and s:sub(1, 19) == "^xFFFF30Variants: " then
		out = "^xFFFF30变体：" .. s:sub(20)
	end
	-- 2.67) 传奇 tooltip 联盟独占行：^xFF5555Exclusive to: Heist
	if not out then
		local plen = prefixLen(s)
		local prefix, body = s:sub(1, plen), s:sub(plen + 1)
		local league = body:match("^Exclusive to: (.+)$")
		if league then
			out = prefix .. "专属：" .. (dict[league] or league)
		end
	end
	-- 2.68) 传奇 tooltip 来源行：^x88FFFFSource: ...（正文含动态颜色码）
	--       只汉化标签，正文原样保留，避免整串失配。
	if not out then
		local prefix, body = s:match("^(%^x88FFFF)(Source: .+)$")
		if prefix and body then
			out = prefix .. "来源：" .. body:sub(9)
		end
	end
	-- 2.681) 装备比较标题：^7Equipping this item in <slot> will give you: ...
	--       以及 ^7Removing this item from <slot> will give you: ...
	if not out then
		local prefix, slot, rest = s:match("^(%^7)Equipping this item in (.+) will give you:(.*)$")
		if slot then
			out = prefix .. "在" .. (dict[slot] or slot) .. "装备此物品将带来：" .. rest
		else
			local p2, slot2, rest2 = s:match("^(%^7)Removing this item from (.+) will give you:(.*)$")
			if slot2 then
				out = p2 .. "从" .. (dict[slot2] or slot2) .. "移除此物品将带来：" .. rest2
			end
		end
	end
	-- 2.6811) 装备比较标题第二行：(replacing <rarity color><item name>^7)
	--         CompareTab/ItemsTab 用 string.format 拼出，物品名本身要查词典，
	--         颜色码与结尾 ^7 原样保留。
	if not out then
		local inner = s:match("^%(replacing (.+)%)$")
		if inner then
			local hasReset = inner:sub(-2) == "^7"
			if hasReset then inner = inner:sub(1, -3) end
			local plen = prefixLen(inner)
			local prefix, name = inner:sub(1, plen), inner:sub(plen + 1)
			local zh = dict[name] or numericTemplate(name)
			if not zh then
				-- "Item, Crimson Jewel" 这类被替换物品名：逐段命中词典后拼回。
				local head, tail = name:match("^(.-),%s*(.+)$")
				if head and tail and dict[head] and dict[tail] then
					zh = dict[head] .. "，" .. dict[tail]
				end
			end
			out = "（替换 " .. prefix .. (zh or name) .. (hasReset and "^7" or "") .. "）"
		end
	end
	-- 2.6812) 星团珠宝词缀下拉 tooltip（ItemsTab.displayItemVariant/tooltipFunc）：
	--        这些都是 "固定英文标签..动态值" 拼接，整串查词必然失配；按标签拆分翻译，
	--        动态值（notable 名、size、tag 列表）优先查词典，查不到时原样保留。
	--        a) ^7Affix: <affix> / ^7Affix: Tier N (<affix>)
	if not out then
		local prefix, affix = s:match("^(%^7)Affix: Tier %d+ %((.+)%)$")
		if not affix then
			prefix, affix = s:match("^(%^7)Affix: (.+)$")
		end
		if affix then
			out = prefix .. "词缀：" .. (dict[affix] or affix)
		end
	end
	--        b) Tags: <tag, tag, ...> / Level: N / Level: N to N / N Tiers
	if not out then
		local tags = s:match("^Tags: (.+)$")
		if tags then
			local parts = { }
			for tag in tags:gmatch("[^,]+") do
				local t = tag:match("^%s*(.-)%s*$")
				parts[#parts + 1] = dict[t] or t
			end
			out = "标签：" .. table.concat(parts, ", ")
		end
	end
	if not out then
		local lo, hi = s:match("^Level: (%d+) to (%d+)$")
		if lo then
			out = "等级：" .. lo .. " 至 " .. hi
		else
			local lv = s:match("^Level: (%d+)$")
			if lv then out = "等级：" .. lv end
		end
	end
	--        c) ^7Allocating <name> changes nothing. / ^7<name> can appear on:
	if not out then
		local prefix, name = s:match("^(%^7)Allocating (.+) changes nothing%.$")
		if name then
			out = prefix .. "分配 " .. (dict[name] or name) .. " 不会带来任何变化。"
		end
	end
	if not out then
		local prefix, name = s:match("^(%^7)(.+) can appear on:$")
		if name then
			out = prefix .. (dict[name] or name) .. " 可出现于："
		end
	end
	--        d) 缩进的星团珠宝技能名（"^7    Reservation Efficiency"）：
	--           带前导空格导致整串失配，去掉空白查词后拼回。
	if not out then
		local prefix, spaces, name = s:match("^(%^7)(%s+)(.+)$")
		if name and spaces and dict[name] then
			out = prefix .. spaces .. dict[name]
		end
	end
	--        e) 星团珠宝切换类型后保留的词缀："^8[Retained] <label>"
	--           剥掉 [Retained] 前缀翻译主体，再拼回前缀与颜色码。
	if not out then
		local prefix, body = s:match("^(%^8)%[Retained%] (.+)$")
		if body then
			local zh = dict[body] or numericTemplate(body)
			out = prefix .. "[已保留] " .. (zh or body)
		end
	end
	-- 2.682) Gem tooltip 标签行：等级/消耗/攻击速度/品质来源等，数值与颜色码保留。
	if not out then
		out = translateGemTooltipLine(s)
	end
	-- 2.69) 侧边栏（计算/比较页）统计标签行：颜色码 + 英文标签 + ":"
	--       Build.lua 把 labelColor..statData.label..":" 作为独立 DrawString，
	--       数值是另一条字符串。DisplayStats.lua 的 key 不含颜色码/冒号，
	--       直接精确查词必然失配（旧 TabExtras 只有少量带冒号的 key）。
	--       这里按去掉颜色码和尾部冒号的标签查词，命中后拼回颜色码与中文冒号。
	if not out then
		local plen = prefixLen(s)
		local prefix, body = s:sub(1, plen), s:sub(plen + 1)
		local label = body:match("^(.+):$")
		if label then
			local zh = dict[label]
			if zh then out = prefix .. zh .. "：" end
		end
	end
	-- 2.691) 警告计数行：^xDD0022%d Warnings（Build.controls.warnings.Draw）
	if not out then
		local plen = prefixLen(s)
		local prefix, body = s:sub(1, plen), s:sub(plen + 1)
		local cnt = body:match("^(%d+)%s+Warnings?$")
		if cnt then out = prefix .. cnt .. " 个警告" end
	end
	-- 2.692) 侧边栏警告行：动态尾部（技能/物品名）原样保留，只翻译固定句式
	if not out then
		local plen = prefixLen(s)
		local prefix, body = s:sub(1, plen), s:sub(plen + 1)
		local attr, tail = body:match("^You do not meet the (%a+) requirement of (.+)$")
		if attr and tail then
			out = prefix .. "你未满足 " .. (dict[tail] or tail) .. " 的" .. (dict[attr] or attr) .. "需求"
		else
			local pool, skills = body:match("^You do not have enough (%a+) to use: (.+)$")
			if pool and skills then
				local names = skills:gsub("[^,]+", function(n)
					local trimmed = n:match("^%s*(.-)%s*$")
					return dict[trimmed] or trimmed
				end)
				out = prefix .. "你没有足够的" .. (dict[pool] or pool) .. "来使用：" .. names
			elseif prefix == "^xFF9922" then
				local src = body:match("^from (.+)$")
				if src then out = prefix .. "来自 " .. (dict[src] or src) end
				local slots = body:match("^You have eligible items missing an anoint: (.+)$")
				if slots then out = prefix .. "以下符合条件的物品缺少涂油：" .. slots end
			end
		end
	end
	-- 2.6921) 最大承受 tooltip breakdown 行：数值 + 颜色码 + 名称 + ^7(N remaining)
	if not out then
		out = translateIncomingDamageLine(s)
	end
	-- 2.6922) 最大命中公式末行：= 36,129 ^8maximum survivable enemy damage (approximate)
	if not out then
		out = translateMaxHitFormulaLine(s)
	end
	-- 2.6923) 最大击中伤害明细表首列：^7100% as Fire
	if not out then
		out = translateDamageConversionRow(s)
	end
	-- 2.6924) 计算明细「= 数值 per second」行（含 ^8casts per second）
	if not out then
		out = translatePerSecondLine(s)
	end
	-- 2.6924a) 涂油/附魔赋予天赋节点：Allocates <nodeName>
	if not out then
		out = translateAllocatesLine(s)
	end
	-- 2.6925) 固定标签 + 动态后缀：^7Item sockets: / Current build: 及词典里其它以冒号结尾的标签
	if not out then
		out = translateLabelPrefixLine(s)
	end
	-- 2.6926) 侧栏数值后缀：^x808080 (Guard) / (Immune)
	if not out then
		out = translateStatSuffix(s)
	end
	-- 2.693) 复合标签行：A / B / C（天赋专精选择弹窗用 " / " 拼接多条 stat）
	--       TreeTab.OpenMasteryPopup: t_concat(effect.stats, " / ")
	--       整串不在词典里，逐段查词；只有每段都命中才替换，避免误伤普通文本。
	if not out and s:find(" / ", 1, true) then
		local parts, pos = { }, 1
		while true do
			local a, b = s:find(" / ", pos, true)
			if not a then
				parts[#parts + 1] = s:sub(pos)
				break
			end
			parts[#parts + 1] = s:sub(pos, a - 1)
			pos = b + 1
		end
		local translated, allOk = { }, true
		for _, part in ipairs(parts) do
			local zh = dict[part]
			if not zh then
				local plen = prefixLen(part)
				if plen > 0 then
					zh = dict[part:sub(plen + 1)]
					if zh then
						zh = part:sub(1, plen) .. zh
					else
						local nzh = numericTemplate(part:sub(plen + 1))
						if nzh then zh = part:sub(1, plen) .. nzh end
					end
				else
					zh = numericTemplate(part)
				end
			end
			if zh then
				translated[#translated + 1] = zh
			else
				allOk = false
				break
			end
		end
		if allOk and #translated > 1 then
			out = table.concat(translated, " / ")
		end
	end
	-- 2.694) DevMode Alt 节点名后缀：PassiveTreeView.AddNodeName 拼 " ["..node.id.."]"
	--        去掉 [数字] 后按节点名查词，命中再拼回，避免整串失配。
	if not out then
		local base, id = s:match("^(.-)%s+%[(%d+)%]$")
		if base and id then
			local plen = prefixLen(base)
			local zh = dict[base:sub(plen + 1)]
			if zh then out = base:sub(1, plen) .. zh .. " [" .. id .. "]" end
		end
	end
	-- 2.695) 天赋节点 tooltip：No changes from allocating/unallocating this node[ or the nodes leading to it].
	if not out then
		local plen = prefixLen(s)
		local prefix, body = s:sub(1, plen), s:sub(plen + 1)
		local extra = body:match("^No changes from allocating this node(.*)%.$")
		if extra then
			out = prefix .. "分配此节点" .. ((extra ~= "") and "或通往该节点的节点" or "") .. "不会带来任何变化。"
		else
			extra = body:match("^No changes from unallocating this node(.*)%.$")
			if extra then
				out = prefix .. "取消分配此节点" .. ((extra ~= "") and "或通往该节点的节点" or "") .. "不会带来任何变化。"
			end
		end
	end
	-- 2.7) 数字归一化：装备词缀的具体数值 -> 模板 {0}/{0:+d} 查词
	--      先剥离颜色码前缀，翻译后原样拼回。
	if not out then
		local plen = prefixLen(s)
		if plen > 0 then
			local zh = numericTemplate(s:sub(plen + 1))
			if zh then out = s:sub(1, plen) .. zh end
		else
			out = numericTemplate(s)
		end
	end
	-- 2.702) 数据里的复合 mod（"A/B"）：每段都命中词条时才逐段翻译，避免误伤普通斜杠文案。
	--        末尾带 (Prefix|Suffix) 的是物品页下拉 label，须留给 2.707 拆掉后缀后
	--        逐段整串查词；否则此处的 numericTemplate 会把整条词条逐词打散成乱码。
	if not out and not s:match("%(%a+%)$") then
		local plen = prefixLen(s)
		if plen > 0 then
			local zh = translateSlashModText(s:sub(plen + 1))
			if zh then out = s:sub(1, plen) .. zh end
		else
			out = translateSlashModText(s)
		end
	end
	-- 2.705) 计算页动态 tip / Notes 列：固定前缀 + 动态来源/变量名
	if not out then
		out = translateCalcTipLine(s)
	end
	if not out then
		out = translateCalcTags(s)
	end
	-- 2.707) 物品页「添加词缀」弹窗的动态 mod label（须在 translateColorParens
	--        之前，否则 ^8(Prefix) 会先被改成中文导致正则失配）。
	if not out then
		out = translateEssenceModLabel(s)
	end
	if not out then
		out = translateCraftModLabel(s)
	end
	-- 2.71) 计算/伤害明细里的灰色注释 ^8(english)：数值动态，整行模板难覆盖，
	--       只翻译括号内的固定短语，保留数值、公式和颜色码。
	if not out then
		out = translateColorParens(s)
	end
	-- 2.75) 逗号拼接列表：计算页 BuffList / CombatList / CurseList 把多个名称
	--       用 ", " 拼成一行，整串查词必然失配。逐段查词，未知段原样保留，
	--       至少 2 段命中才采用，避免误伤普通含逗号的英文句子。
	if not out and s:find(", ", 1, true) and not s:find("[\128-\255]") then
		local parts, pos = { }, 1
		while true do
			local a, b = s:find(", ", pos, true)
			if not a then
				parts[#parts + 1] = s:sub(pos)
				break
			end
			parts[#parts + 1] = s:sub(pos, a - 1)
			pos = b + 1
		end
		local translated, hit = { }, 0
		for _, part in ipairs(parts) do
			local zh = dict[part]
			if not zh then
				local plen = prefixLen(part)
				if plen > 0 then
					zh = dict[part:sub(plen + 1)]
					if zh then zh = part:sub(1, plen) .. zh end
				end
			end
		-- 关键：逗号拼接的第一段会带整行颜色码前缀（如 ^73 Power Charges），
		-- numericTemplate 必须先剥离前缀再查模板，否则整行全部显示英文。
		if not zh then
			local pplen = prefixLen(part)
			if pplen > 0 then
				local nzh = numericTemplate(part:sub(pplen + 1))
				if nzh then zh = part:sub(1, pplen) .. nzh end
			else
				zh = numericTemplate(part)
			end
		end
		if not zh then
			local name, cnt = part:match("^(.-) %((%d+) stacks?%)$")
			if name then
					local nzh = dict[name] or numericTemplate(name)
					if nzh then zh = nzh .. "（" .. cnt .. " 层）" end
				end
			end
			if zh then
				translated[#translated + 1] = zh
				hit = hit + 1
			else
				translated[#translated + 1] = part
			end
		end
		if hit >= 2 then out = table.concat(translated, ", ") end
	end
	-- 2.8) DevMode Alt 合成长行兜底：多条词缀被拼成一行且中间夹 ^2 调试串时，
	--      按词典逐段替换（至少命中 2 段才采用）。
	if not out then
		out = translateConcatenatedLine(s)
	end
	-- 2.81) 多行 Label 的短标题（如 "Usage Tips:"）长度不足 20，长行兜底不会替换；
	--       在长行兜底之后再按词典精确替换，既补标题又不影响其余行已翻好的内容。
	if out and out:find("Usage Tips:", 1, true) then
		local zh = dict["Usage Tips:"]
		if zh then out = out:gsub("Usage Tips:", zh) end
	elseif not out and s:find("Usage Tips:", 1, true) then
		local zh = dict["Usage Tips:"]
		if zh then out = s:gsub("Usage Tips:", zh) end
	end
	-- 2.78) 大小写回退：tooltip 里有少量文本以全小写绘制（CalcTips / 标签），
	--       词典 key 按原文大小写收录，精确匹配失败时用小写索引兜底。
	--       仅整串匹配，不做子串替换，安全。
	if not out then
		local plen = prefixLen(s)
		local key = lowerDict[(s:sub(plen + 1)):lower()]
		if key then out = s:sub(1, plen) .. dict[key] end
	end
	-- 3) 动态模式
	if not out then
		for _, p in ipairs(patterns) do
			local repl, cnt = s:gsub(p[1], p[2])
			if cnt > 0 then
				out = repl
				break
			end
		end
	end

	if out then
		-- 统一冒号样式：原文（去颜色码）以 ":" 结尾时，译文一律用中文全角冒号。
		-- 旧 TabExtras 词条译文多不带冒号，新 2.69 处理器带冒号，显示不一致。
		local origBody = s:sub(prefixLen(s) + 1)
		if origBody:sub(-1) == ":" then
			local oplen = prefixLen(out)
			local body, colorTail = out:sub(oplen + 1), ""
			-- 只剥离末尾的颜色码，避免误把中间颜色码后的正文当成颜色码
			while true do
				local b, c = body:match("^(.-)(%^x%x%x%x%x%x%x)$")
				if not b then b, c = body:match("^(.-)(%^%w)$") end
				if not b then break end
				body, colorTail = b, c .. colorTail
			end
			-- UTF-8 标点占多字节，不能用 sub(-1) 取最后一个字符，需按字节长度比较后缀
			local function endsWith(str, suffix)
				return #str >= #suffix and str:sub(-#suffix) == suffix
			end
			if endsWith(body, ":") then
				body = body:sub(1, -2) .. "："
			elseif not (endsWith(body, "：") or endsWith(body, "。") or endsWith(body, "！")
				or endsWith(body, "？") or endsWith(body, "!") or endsWith(body, "?")) then
				body = body .. "："
			end
			out = out:sub(1, oplen) .. body .. colorTail
		end
		I18n.stats.hit = I18n.stats.hit + 1
	else
		out = s
		I18n.stats.miss = I18n.stats.miss + 1
	end
	cache[s] = out
	return out
end

-- ---------------------------------------------------------------------------
-- 中文搜索支持：
--   界面文本由 I18n 在绘制层翻译，但天赋/宝石/物品下拉的过滤逻辑拿的是
--   英文源数据，因此直接输入中文永远匹配不到。这里把「原文 + 译文」都作为
--   匹配目标，调用方只需在查询含非 ASCII 字符时启用，英文路径零开销。
-- ---------------------------------------------------------------------------
function I18n.HasNonASCII(s)
	return type(s) == "string" and s:find("[\128-\255]") ~= nil
end

local searchVariantsCache = { }
function I18n.SearchVariants(s)
	if type(s) ~= "string" or s == "" then return { } end
	local cached = searchVariantsCache[s]
	if cached then return cached end
	local list, seen = { }, { }
	local function add(v)
		if type(v) ~= "string" or v == "" then return end
		v = v:lower()
		if seen[v] then return end
		seen[v] = true
		list[#list + 1] = v
		-- 中文查询常不带空格，补一个去空格版本（如「火焰伤害」对「火焰 伤害」）
		local compact = v:gsub("%s+", "")
		if compact ~= v and not seen[compact] then
			seen[compact] = true
			list[#list + 1] = compact
		end
	end
	add(s)
	add(I18n.T(s))
	searchVariantsCache[s] = list
	return list
end

-- 中文查询归一化：全角标点统一为半角，再忽略空白与常见分隔符。
-- 例："法师之血,重革腰带" / "法师之血，重革腰带" / "法师之血 重革腰带"
-- 都归一成同样的比较串，避免因为界面译文用全角逗号而搜不到。
-- 仅用于过滤比较，绝不改写显示文本；英文查询不走这条路径。
local searchNormCache = { }
function I18n.NormalizeSearchText(s)
	if type(s) ~= "string" then return "" end
	local cached = searchNormCache[s]
	if cached then return cached end
	local out = s:lower()
	-- Lua 模式里多字节字面量按普通字节串处理，逐条 gsub 不会误伤其它汉字
	out = out:gsub("，", ","):gsub("、", ","):gsub("；", ";"):gsub("：", ":")
	out = out:gsub("（", "("):gsub("）", ")"):gsub("。", "."):gsub("％", "%")
	out = out:gsub("%s+", "")
	out = out:gsub("[,:;%.]", "")
	searchNormCache[s] = out
	return out
end

local searchTermsCache = { }
local searchSeparators = { ",", "，", "、", ";", "；" }
function I18n.ChineseSearchTerms(query)
	if type(query) ~= "string" then return { } end
	local cached = searchTermsCache[query]
	if cached then return cached end
	local terms = { }
	-- 不能用 Lua 字符类 [^,，、;；]：多字节分隔符的单个字节会被误当成分隔符，
	-- 把「血」(E8 A1 80) 截成 E8 A1。这里按字面量逐步找分隔符。
	local start = 1
	while start <= #query do
		local nextPos, nextSep = #query + 1, nil
		for _, sep in ipairs(searchSeparators) do
			local p = query:find(sep, start, true)
			if p and p < nextPos then
				nextPos, nextSep = p, sep
			end
		end
		local norm = I18n.NormalizeSearchText(query:sub(start, nextPos - 1))
		if norm ~= "" then
			terms[#terms + 1] = norm
		end
		if nextPos > #query then break end
		start = nextPos + #nextSep
	end
	searchTermsCache[query] = terms
	return terms
end

-- 部分名称匹配：允许「法师血」这类省略中间字的写法（按字符顺序子序列匹配）。
-- 按 UTF-8 首字节切出完整字符，不依赖 lua-utf8；单字/ASCII 仍走子串匹配。
local function charUnits(s)
	local list = { }
	local i = 1
	while i <= #s do
		local b = s:byte(i)
		local len = 1
		if b >= 0xF0 then len = 4 elseif b >= 0xE0 then len = 3 elseif b >= 0xC0 then len = 2 end
		list[#list + 1] = s:sub(i, i + len - 1)
		i = i + len
	end
	return list
end
local function isSubsequence(needle, haystack)
	local n = charUnits(needle)
	if #n < 2 then return false end
	local h = charUnits(haystack)
	local pos = 1
	for i = 1, #h do
		if h[i] == n[pos] then
			pos = pos + 1
			if pos > #n then return true end
		end
	end
	return false
end

-- 多段中文查询是「且」关系：每段都要能在原文或译文的某个变体中找到。
function I18n.MatchChineseSearch(haystack, query)
	if type(haystack) ~= "string" then return false end
	local terms = I18n.ChineseSearchTerms(query)
	if #terms == 0 then return false end
	local variants = I18n.SearchVariants(haystack)
	local norm = { }
	for i = 1, #variants do
		norm[i] = I18n.NormalizeSearchText(variants[i])
	end
	for i = 1, #terms do
		local found = false
		for j = 1, #norm do
			if norm[j]:find(terms[i], 1, true) or isSubsequence(terms[i], norm[j]) then
				found = true
				break
			end
		end
		if not found then return false end
	end
	return true
end

-- 中文查询反查英文名称：遍历词典，找出「译文」命中查询词的英文 key。
-- 物品库用它把「法师」直接换成英文原名集合（如 Mageblood），再用英文原名
-- 过滤 item.name。相比逐条 I18n.T(item.name) 的好处：不依赖显示名格式，
-- Foulborn 前缀、大小写、逗号差异都不会漏；且反查到的词缀类 key（如
-- Battlemage=战斗法师）不会出现在任何 item.name 里，不会误命中。
-- 仅中文查询走这条路径，结果按查询串缓存。
local reverseNameCache = { }
function I18n.ReverseLookupEnglishNames(query)
	local terms = I18n.ChineseSearchTerms(query)
	if #terms == 0 then return { } end
	local cached = reverseNameCache[query]
	if cached then return cached end
	local out, seen = { }, { }
	for en, zh in pairs(dict) do
		if type(en) == "string" and type(zh) == "string" and #en <= 160 then
			local normZh = I18n.NormalizeSearchText(zh)
			local all = true
			for i = 1, #terms do
				if not (normZh:find(terms[i], 1, true) or isSubsequence(terms[i], normZh)) then
					all = false
					break
				end
			end
			if all then
				local normEn = I18n.NormalizeSearchText(en)
				if normEn ~= "" and not seen[normEn] then
					seen[normEn] = true
					out[#out + 1] = normEn
				end
			end
		end
	end
	reverseNameCache[query] = out
	return out
end

-- ---------------------------------------------------------------------------
-- 中文词缀反查回英文原文：配置页「自定义修正」框允许玩家粘贴词缀文本，但
--   modLib.parseMod() 只认英文原文，粘贴中文译文会解析失败、加成不生效。
--   界面上看到的中文是 I18n.T() 的产物，这里做逆运算，把译文还原成英文原文
--   再交给 parseMod。仅当输入含非 ASCII（中文）时才走这条路径，英文原文原样返回。
--
--   索引来源与 I18n.T 完全同源（同一张 dict），因此只要界面能显示的词缀，
--   这里就能反查回去。两类词条都支持：
--     1) 精确词条（无占位符）："物理攻击伤害上限总增 10%" -> "10% more ..."
--     2) 数值模板（{0}/{1}）："(10-12)% 物理持续伤害加成" 之类，按占位符回填。
--   比较用 NormalizeSearchText 忽略空白/标点差异（玩家常手动去掉空格）。
-- ---------------------------------------------------------------------------
local reverseBuilt = false
local revExact = { }        -- norm(zh) -> 英文原文（首个/最短）
local revTemplates = { }    -- { en, zhPat 分段, fields }
-- 简中汉化：少数官方英文词缀虽然词典有译文，但 modLib.parseMod 无法完整解析
-- （会把 "against Rare monsters" 当未识别尾巴），自定义修正框会显示无效。
-- 这里只改「反查回英文」的输出，改成 PoB 解析器认识的同义写法；显示层译文不动。
local reverseParseOverrides = {
	["{0}% increased Damage with Hits against Rare monsters"] = "{0}% increased Damage with Hits against rare and unique enemies",
}
-- 同一个未识别尾巴会出现在其他稀有怪物伤害模板里，统一在反查出口规整。
local function reverseEnglishForParse(en)
	local out = reverseParseOverrides[en] or en
	out = out:gsub("against [Rr]are [Mm]onsters", "against rare and unique enemies")
	return out
end
-- 玩家从游戏/poedb 复制的中文可能与词典译法不同；这些别名只用于输入反查，
-- 不写进 dict，因此不会改变界面显示。
local reverseAliases = {
	["已装备的头盔、胸甲、手套和鞋子的护甲提高 {0}%"] = "{0}% increased Armour from Equipped Helmet, Body Armour, Gloves, and Boots",
	["受到的混沌伤害无法穿透能量护盾的 {0}%"] = "{0}% of Chaos Damage taken does not bypass Energy Shield",
	-- 解析器同义写法也要能显示回原中文
	["击中伤害对稀有怪物提高 {0}%"] = "{0}% increased Damage with Hits against rare and unique enemies",
	-- 其余 Viscera 内脏词缀：玩家从游戏/poedb 复制的措辞与词典不同，但英文原文可解析
	["击中时有 {0}% 的几率使敌人中毒"] = "{0}% chance to Poison on Hit",
	["图腾放置速度加快 {0}%"] = "{0}% increased Totem Placement speed",
	["护甲提高 {0}%"] = "{0}% increased Armour",
	["持续火焰伤害加成 +{0}%"] = "+{0}% to Fire Damage over Time Multiplier",
	["将物理伤害的 {0}% 转化为火焰伤害"] = "{0}% of Physical Damage Converted to Fire Damage",
	["将物理伤害的 {0}% 转化为冰霜伤害"] = "{0}% of Physical Damage Converted to Cold Damage",
	["战吼速度加快 {0}%"] = "{0}% increased Warcry Speed",
	["混沌抗性上限 +{0}%"] = "+{0}% to maximum Chaos Resistance",
	["来自身体护甲的闪避值提高 {0}%"] = "{0}% increased Evasion Rating from Equipped Body Armour",
	["物理伤害的 {0}% 转化为冰霜伤害"] = "{0}% of Physical Damage Converted to Cold Damage",
	["战吼施法速度加快 {0}%"] = "{0}% increased Warcry Speed",
	["该装备的护甲提高 {0}%"] = "{0}% increased Armour",
}
-- 同一份别名也作为显示译文写回词典：英文存储后，中文界面按玩家熟悉的措辞显示。
for zh, en in pairs(reverseAliases) do
	dict[en] = zh
	lowerDict[en:lower()] = en
end
local function addReverseTemplate(en, zh)
	local enFields, zhFields, segs, last = { }, { }, { }, 1
	for n in en:gmatch("{(%d+)") do enFields[tonumber(n)] = true end
	local ok = true
	for pos, fld in zh:gmatch("(){(%d+)") do
		if pos > last then segs[#segs + 1] = zh:sub(last, pos - 1) end
		segs[#segs + 1] = { field = tonumber(fld) }
		zhFields[tonumber(fld)] = true
		last = zh:find("}", pos) + 1
	end
	segs[#segs + 1] = zh:sub(last)
	for n in pairs(zhFields) do
		if not enFields[n] then ok = false end
	end
	for n in pairs(enFields) do
		if not zhFields[n] then ok = false end
	end
	if ok and #segs > 0 then
		revTemplates[#revTemplates + 1] = { en = en, segs = segs }
	end
end
local function buildReverseIndex()
	if reverseBuilt then return end
	reverseBuilt = true
	for en, zh in pairs(dict) do
		if type(en) == "string" and type(zh) == "string" and en:find("[A-Za-z]") then
			local nzh = I18n.NormalizeSearchText(zh)
			if nzh ~= "" then
				if not en:find("{") and not zh:find("{") then
					if revExact[nzh] == nil or #en < #revExact[nzh] then
						revExact[nzh] = en
					end
			elseif zh:find("{") then
				addReverseTemplate(en, zh)
			end
		end
	end
	for zh, en in pairs(reverseAliases) do
		addReverseTemplate(en, zh)
	end
	end
	-- 字面量更长的模板优先，避免短模板抢先命中
	table.sort(revTemplates, function(a, b)
		local la, lb = 0, 0
		for _, s in ipairs(a.segs) do if type(s) == "string" then la = la + #s end end
		for _, s in ipairs(b.segs) do if type(s) == "string" then lb = lb + #s end end
		return la > lb
	end)
end

local reverseCache = { }
function I18n.ReverseToEnglish(s)
	if type(s) ~= "string" or s == "" then return nil end
	if not I18n.HasNonASCII(s) then return s end
	local cached = reverseCache[s]
	if cached ~= nil then return cached end
	buildReverseIndex()
	local key = I18n.NormalizeSearchText(s)
	local out = revExact[key]
	if out then
		out = reverseEnglishForParse(out)
	end
	if not out then
		-- 模板匹配：按 zh 分段抓出数值，回填到 en 模板
		for _, t in ipairs(revTemplates) do
			local pos, vals, matched = 1, { }, true
			for i = 1, #t.segs do
				local seg = t.segs[i]
				if type(seg) == "string" then
					local lit = I18n.NormalizeSearchText(seg)
					if i == 1 then
						if key:sub(1, #lit) ~= lit then matched = false; break end
					else
						local p = key:find(lit, pos, true)
						if not p then matched = false; break end
						pos = p
					end
					pos = pos + #lit
				else
					-- 字段：值 = pos 到下一个字面量起点之间的文本
					local nextSeg = t.segs[i + 1]
					if type(nextSeg) ~= "string" then matched = false; break end
					local lit = I18n.NormalizeSearchText(nextSeg)
					local p = key:find(lit, pos, true)
					if not p then matched = false; break end
					vals[seg.field] = key:sub(pos, p - 1)
				end
			end
		if matched and pos == #key + 1 then
			local outEn = reverseEnglishForParse(t.en)
			local filled, nfill = outEn:gsub("{(%d+)([^}]*)}", function(n, fmt)
					local v = vals[tonumber(n)]
					if v == nil or v == "" then return "{" .. n .. fmt .. "}" end
					if fmt == ":+d" and not v:match("^[+-]") then v = "+" .. v end
					return v
				end)
				if nfill > 0 and not filled:find("{", 1, true) and filled:find("[A-Za-z]") then
					out = filled
					break
				end
			end
		end
	end
	reverseCache[s] = out or false
	return out
end

-- ---------------------------------------------------------------------------
-- 国服官网复制的物品文本 → PoB 可解析的英文物品文本。
-- 编辑框里保留中文显示，解析/校验/tooltip 时再走这里反查，避免把中文硬塞给
-- 只认英文模板的 ItemClass:ParseRaw。未知行（如稀有物品名、风味文本）原样保留。
-- ---------------------------------------------------------------------------
local ITEM_TEXT_LABELS = {
	["物品类别"] = "Item Class",
	["稀有度"] = "Rarity",
	["物品等级"] = "Item Level",
	["需求等级"] = "Requires Level",
	["等级"] = "Level",
	["需求"] = "Requirements",
	["已腐化"] = "Corrupted",
}
-- 国服稀有度用词和 I18n 词典里的普通译文不完全一致（如「传奇」反查到 Uniques），
-- 这里单独固定为 PoB 认识的 Rarity 值。
local ITEM_TEXT_RARITY_VALUES = {
	["普通"] = "Normal",
	["魔法"] = "Magic",
	["稀有"] = "Rare",
	["传奇"] = "Unique",
	["独特"] = "Unique",
	["遗物"] = "Relic",
}
local ITEM_TEXT_DROP_PREFIXES = {
	"出售获得通货",
	"Sells for",
	"仅限", -- 国服复制格式的「仅限: 1」，PoB 不需要也不可能解析
}

-- Lua 模式的字符类按字节工作，不能把全角冒号的多字节序列放进 [^...]，
-- 否则会误命中汉字里的某个字节。先按半角冒号匹配，再对全角冒号做纯字节查找。
local function splitItemTextLabelValue(core)
	local label, value = core:match("^([^:]+):%s*(.-)$")
	if label then return label:gsub("%s+$", ""), value end
	local p = core:find("：", 1, true)
	if p then
		return core:sub(1, p - 1):gsub("%s+$", ""), core:sub(p + 1):gsub("^%s+", "")
	end
end

local function cleanReverseValue(s)
	-- 少量词典值带转义制表符前缀，物品文本里不能带进解析器。
	return (s:gsub("^\\+t", ""):gsub("\\+t$", ""))
end

local function reverseItemTextLine(line)
	local body = line:gsub("\r$", "")
	local core = body:match("^%s*(.-)%s*$") or body
	if core == "" then return body end

	-- 风味文本不是词缀，直接丢弃（英文 PoB 格式本来就不含这段）。
	-- 否则会被当成显式词缀显示成「(Not supported in PoB yet)」，
	-- 还会被误算成词缀段而改变 true/implicit 的判定。
	if flavourZhLines[core] then return "" end

	local label, value = splitItemTextLabelValue(core)
	if label then
		local plainLabel = label:gsub("%s+", "")
		local enLabel = ITEM_TEXT_LABELS[plainLabel]
		if enLabel then
			local enValue = value
			if enLabel == "Rarity" then
				local plainValue = value:gsub("%s+", "")
				enValue = ITEM_TEXT_RARITY_VALUES[plainValue] or I18n.ReverseToEnglish(value) or value
			else
				enValue = I18n.ReverseToEnglish(value) or value
			end
			enValue = cleanReverseValue(enValue)
			if enValue == "" then return enLabel .. ":" end
			return enLabel .. ": " .. enValue
		end
		for _, prefix in ipairs(ITEM_TEXT_DROP_PREFIXES) do
			if plainLabel:find(prefix, 1, true) == 1 then return "" end
		end
	end

	local plain = core:gsub("%s+", "")
	if ITEM_TEXT_LABELS[plain] == "Corrupted" then return "Corrupted" end
	if not I18n.HasNonASCII(core) then return body end
	local en = I18n.ReverseToEnglish(core)
	if en and en ~= core then return cleanReverseValue(en) end
	return body
end

local SPECIAL_ITEM_LINES = {
	["Corrupted"] = true,
	["Split"] = true,
	["Mirrored"] = true,
	["Fractured Item"] = true,
	["Synthesised Item"] = true,
}
local function isSpecialConvertedLine(text)
	return SPECIAL_ITEM_LINES[text] or text:match("^Item Class:") or text:match("^Rarity:")
		or text:match("^Item Level:") or text:match("^Requirements:") or text:match("^Requires Level:")
		or text:match("^Level:") or text:match("^Sells for")
end

function I18n.ReverseItemText(raw)
	if type(raw) ~= "string" or raw == "" or not I18n.HasNonASCII(raw) then return raw end
	local entries = { }
	local trailingNL = raw:match("\n$") ~= nil
	for line in raw:gmatch("([^\n]*\n?)") do
		local hasNL = line:match("\n$") ~= nil
		local body = hasNL and line:sub(1, -2) or line
		local converted = reverseItemTextLine(body)
		if converted ~= "" then
			entries[#entries + 1] = { text = converted, translated = converted ~= body }
		end
	end

	-- Item Class 必须在 Rarity 之前，否则 ParseRaw 会把 Item Class 行当成物品名。
	local classIdx
	for i, entry in ipairs(entries) do
		if entry.text:match("^Item Class:") then classIdx = i break end
	end
	if classIdx and classIdx > 1 then
		table.insert(entries, 1, table.remove(entries, classIdx))
	end
	local rarityIdx
	for i, entry in ipairs(entries) do
		if entry.text:match("^Rarity:") then rarityIdx = i break end
	end
	if rarityIdx then
		for i = #entries, 1, -1 do
			if i ~= rarityIdx and entries[i].text:match("^Rarity:") then
				table.remove(entries, i)
			end
		end
		for i, entry in ipairs(entries) do
			if entry.text:match("^Rarity:") then rarityIdx = i break end
		end
		local wantIdx = classIdx and 2 or 1
		if rarityIdx > wantIdx then
			table.insert(entries, wantIdx, table.remove(entries, rarityIdx))
		end
	end

	-- 「需求:」下的「等级: N」要写成 PoB 的 Requires Level: N。
	for i = 1, #entries - 1 do
		if entries[i].text == "Requirements:" then
			local level = entries[i + 1].text:match("^Level:%s*(%S+)")
			if level then entries[i + 1].text = "Requires Level: " .. level end
		end
	end

	-- 国服复制格式里，物品等级后的第一个词缀段是基底词缀，第二个才是显式词缀。
	-- 给这些行加 {implicit} 标记，ParseRaw 会据此归类并在 BuildRaw 时生成正确的
	-- Implicits: N（多次反查也幂等，标记不会重复添加）。
	local itemLevelIdx
	for i, entry in ipairs(entries) do
		if entry.text:match("^Item Level:") then itemLevelIdx = i break end
	end
	if itemLevelIdx then
		local sectionStart
		for i = itemLevelIdx + 1, #entries do
			if entries[i].text == "--------" then sectionStart = i + 1 break end
		end
		if sectionStart then
			local sections, cur = { }, { }
			local function flushSection()
				if #cur > 0 then
					sections[#sections + 1] = { start = cur[1], lines = cur }
					cur = { }
				end
			end
			for i = sectionStart, #entries do
				if entries[i].text == "--------" then
					flushSection()
				else
					cur[#cur + 1] = i
				end
			end
			flushSection()
			local modSections = { }
			for _, section in ipairs(sections) do
				local count = 0
				for _, idx in ipairs(section.lines or { }) do
					local entry = entries[idx]
					if entry.translated and not isSpecialConvertedLine(entry.text) then
						count = count + 1
					end
				end
				if count > 0 then
					modSections[#modSections + 1] = { start = section.start, count = count, lines = section.lines }
				end
			end
			if #modSections >= 2 then
				-- 只有确实检测到国服中文基底词缀段、要用 {implicit} 重新归类时，
				-- 才移除已有的 Implicits: N。已保存的英文 PoB 文本即使物品名是中文，
				-- 也不应丢失用户手动修正的计数（否则改 1 保存又被算成 0）。
				for i = #entries, 1, -1 do
					if entries[i].text:match("^Implicits:") then
						table.remove(entries, i)
					end
				end
				local first = modSections[1]
				for _, idx in ipairs(first.lines or { }) do
					local entry = entries[idx]
					if entry and not entry.text:match("^{implicit}") then
						entry.text = "{implicit}" .. entry.text
					end
				end
			end
		end
	end

	local out = { }
	for i, entry in ipairs(entries) do out[i] = entry.text end
	local result = table.concat(out, "\n")
	if trailingNL then result = result .. "\n" end
	return result
end

local T = I18n.T

-- ---------------------------------------------------------------------------
-- Hook 引擎全局绘制函数（三处必须一致 hook，否则控件宽度/光标会错位）
-- ---------------------------------------------------------------------------
-- 注意：PoB Dev Mode 按 F5 重载时可能「保留 Lua 状态，但引擎重新绑定
-- DrawString 等全局函数」。旧版用全局布尔标记 __PoB_I18nHooked 防重复，
-- 重载后标记仍在却已没有 hook，导致所有页面退回英文。
-- 改进：
--   1) 用「函数级标记」判断，绘制函数被重置时能重新安装 hook；
--   2) hook 内部经全局引用调用翻译函数，始终使用最新词典（新词条 F5 即生效）。
_G.__PoB_I18nT = T   -- 每次加载刷新；hook 经此调用，避免捕获旧版 T/dict

local function translate(s)
	local fn = _G.__PoB_I18nT
	return (fn or T)(s)
end

local HOOKED = _G.__PoB_I18nHookedFns
if type(HOOKED) ~= "table" then
	HOOKED = { }
	_G.__PoB_I18nHookedFns = HOOKED
end

local function wrap(name)
	if _G[name] == HOOKED[name] then return end   -- 仍是我们装的 hook，不重复包裹
	local raw = _G[name]
	if type(raw) ~= "function" then return end
	local hooked
	if name == "DrawString" then
		-- DrawString(left, top, align, height, font, text, ...)
		hooked = function(left, top, align, height, font, text, ...)
			return raw(left, top, align, height, font, translate(text), ...)
		end
	else
		-- DrawStringWidth / DrawStringCursorIndex(height, font, text, ...)
		hooked = function(height, font, text, ...)
			return raw(height, font, translate(text), ...)
		end
	end
	HOOKED[name] = hooked
	_G[name] = hooked
end

wrap("DrawString")
wrap("DrawStringWidth")
wrap("DrawStringCursorIndex")

-- ---------------------------------------------------------------------------
-- 运行时操作：
--   I18n.enabled = false                 临时切回英文
--   I18n.dict["Foo"] = "叉"              运行时加词条（重开程序后失效，持久词条请编辑分类模块）
--   I18n.loadDicts()                     重新装载所有分类词条（开发调试用）
--   print(I18n.stats.hit, I18n.stats.miss)  查看已命中/未命中次数
-- ---------------------------------------------------------------------------
_G.I18n = I18n

return I18n
