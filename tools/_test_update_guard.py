"""验证发布版更新守卫：汉化文件跳过，普通文件照常更新。"""
import importlib.util
import os

from lupa import LuaRuntime

TOOLS = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('sync_zh', os.path.join(TOOLS, 'sync_zh_to_release.py'))
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)

lua = LuaRuntime(unpack_returned_tuples=True)
result = lua.execute('''
%s
updateFiles = {
    { name = "Launch.lua" },
    { name = "UpdateCheck.lua" },
    { name = "Classes/EditControl.lua" },
    { name = "Classes/ItemDBControl.lua" },
    { name = "SimpleGraphic.dll" },
    { name = "SimpleGraphic/Fonts/Fontin.10.tga" },
    { name = "lua51.dll" },
    { name = "Classes/NewUpstreamFeature.lua" },
    { name = "Data/NewUpstreamData.lua" },
}
deleteFiles = {
    { name = "Classes/Tooltip.lua" },
    { name = "Old/Removed.lua" },
}
%s
local keptUpdates, keptDeletes = {}, {}
for _, d in ipairs(updateFiles) do keptUpdates[#keptUpdates + 1] = d.name end
for _, d in ipairs(deleteFiles) do keptDeletes[#keptDeletes + 1] = d.name end
return table.concat(keptUpdates, ",") .. "|" .. table.concat(keptDeletes, ",")
''' % (sync.UPDATE_CHECK_GUARD, sync.UPDATE_CHECK_FILTER))

expected = 'Classes/NewUpstreamFeature.lua,Data/NewUpstreamData.lua|Old/Removed.lua'
print('实际:', result)
print('期望:', expected)
if result != expected:
    raise SystemExit('FAIL: 更新守卫过滤结果不符')
print('OK: 汉化文件被跳过，普通上游文件仍参与更新/删除')
