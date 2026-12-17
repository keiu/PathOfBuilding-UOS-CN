-- Path of Building
--
-- 简中汉化：巫会女王之冠（Coven Queen's Crown）基底词缀选择弹窗。
-- 该内脏与其他内脏不同，可选择 1-4 条基底词缀；带数值范围的词缀配可拖动滑块。
--
local t_insert = table.insert
local s_format = string.format

local CovenQueenMods = require("Modules.CovenQueenMods")
local M = { }

local MAX_MODS = 4

---@param itemsTab ItemsTab
---@param displayItem Item
function M.OpenCovenQueenPopup(itemsTab, displayItem)
	if not displayItem or not CovenQueenMods.isCovenQueen(displayItem) then return end

	local controls = { }
	local pool = CovenQueenMods.getPool()
	local current = CovenQueenMods.getCurrentLines(displayItem)
	-- 下拉框选项：None + 全部内脏基底词缀
	local modList = { { label = "None" } }
	for _, entry in ipairs(pool) do
		t_insert(modList, { label = entry.line, entry = entry })
	end

	-- 用当前物品词缀预填选择；同一模板不重复选第二次
	local selected = { }
	local used = { }
	for i = 1, MAX_MODS do
		local cur = current[i]
		if cur and cur.template then
			local idx
			for j, option in ipairs(modList) do
				if option.entry and option.entry.template == cur.template then
					idx = j
					break
				end
			end
			if idx and not used[idx] then
				used[idx] = true
				selected[i] = { index = idx, range = cur.range }
			end
		end
	end

	local function getLine(i)
		local sel = selected[i]
		if not sel then return nil, nil end
		local option = modList[sel.index]
		if not option or not option.entry then return nil, nil end
		return option.entry.line, sel.index
	end

	local function formatLine(i)
		local line = getLine(i)
		if not line then return "^7None" end
		local sel = selected[i]
		return itemLib.applyRange(line, sel and sel.range or 0.5)
	end

	local function buildItem()
		local item = new("Item"):Item(displayItem:BuildRaw())
		item.id = displayItem.id
		item.implicitModLines = { }
		for i = 1, MAX_MODS do
			local line = getLine(i)
			if line then
				local sel = selected[i]
				t_insert(item.implicitModLines, {
					line = line,
					range = sel and CovenQueenMods.hasRange(line) and sel.range or nil,
				})
			end
		end
		item:BuildAndParseRaw()
		return item
	end

	controls.titleLabel = new("LabelControl"):LabelControl({ "TOPLEFT", nil, "TOPLEFT" }, { 10, 8, 0, 16 },
		"^7Choose 1-4 base modifiers for the Coven Queen's Crown:")

	for i = 1, MAX_MODS do
		local y = 34 + (i - 1) * 76
		controls["modLabel" .. i] = new("LabelControl"):LabelControl({ "TOPLEFT", nil, "TOPLEFT" }, { 10, y, 0, 16 },
			s_format("^7Modifier %d:", i))
		controls["mod" .. i] = new("DropDownControl"):DropDownControl({ "TOPLEFT", nil, "TOPLEFT" }, { 100, y - 2, 560, 18 }, modList, function(index, value)
			-- 同一词缀不可重复选
			for j = 1, MAX_MODS do
				if j ~= i and selected[j] and selected[j].index == index and value.entry then
					selected[j] = nil
				end
			end
			selected[i] = value.entry and { index = index, range = selected[i] and selected[i].range or 0.5 } or nil
			controls["modValue" .. i].label = formatLine(i)
			local slider = controls["modSlider" .. i]
			slider.shown = function()
				local line = getLine(i)
				return line ~= nil and CovenQueenMods.hasRange(line)
			end
			for j = 1, MAX_MODS do
				if j ~= i then
					controls["modValue" .. j].label = formatLine(j)
				end
			end
		end)
		controls["modValue" .. i] = new("LabelControl"):LabelControl({ "TOPLEFT", nil, "TOPLEFT" }, { 100, y + 18, 560, 16 }, "^7None")
		controls["modSlider" .. i] = new("SliderControl"):SliderControl({ "TOPLEFT", nil, "TOPLEFT" }, { 100, y + 38, 400, 18 }, function(val)
			if not selected[i] then return end
			selected[i].range = val
			controls["modValue" .. i].label = formatLine(i)
		end)
		if selected[i] then
			controls["mod" .. i].selIndex = selected[i].index
			controls["modSlider" .. i].val = selected[i].range
		end
		controls["modSlider" .. i].shown = function()
			local line = getLine(i)
			return line ~= nil and CovenQueenMods.hasRange(line)
		end
		controls["modValue" .. i].label = formatLine(i)
	end

	controls.save = new("ButtonControl"):ButtonControl({ "BOTTOMRIGHT", nil, "BOTTOM" }, { -4, -8, 80, 20 }, "Apply", function()
		itemsTab:SetDisplayItem(buildItem())
		main:ClosePopup()
	end)
	controls.save.tooltipFunc = function(tooltip)
		tooltip:Clear()
		itemsTab:AddItemTooltip(tooltip, buildItem())
	end
	controls.close = new("ButtonControl"):ButtonControl({ "BOTTOMLEFT", nil, "BOTTOM" }, { 4, -8, 80, 20 }, "Cancel", function()
		main:ClosePopup()
	end)

	main:OpenPopup(690, 370, "Coven Queen's Crown - Base Modifiers", controls, "save")
end

return M
