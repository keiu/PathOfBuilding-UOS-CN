"""回归测试：共享物品列表的「删除全部」按钮。
在 tools/ 目录下运行：python _test_shared_item_delete_all.py
"""
from pathlib import Path

from lupa import LuaRuntime

ROOT = str(Path(__file__).resolve().parent.parent).replace("\\", "/")
failures = []


def check(cond, msg):
    print(("OK   " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute("""
package.path = "%s/src/?.lua;" .. package.path
function ConPrintf(...) end
function LoadModule(n) return assert(loadfile("%s/src/" .. n .. ".lua"))() end
colorCodes = setmetatable({}, { __index = function() return "^7" end })
launch = { devMode = false }
function wipeTable(t) for k in pairs(t) do t[k] = nil end end
ListControl = {}
function ListControl:ListControl(...) return self end
function newClass(name, base)
  local c = setmetatable({}, { __index = _G[base] })
  _G[name] = c
  return c
end
function new(className)
  local o = {}
  if className == "ButtonControl" then
    o.ButtonControl = function(self, anchor, rect, label, onClick)
      self.anchor, self.rect, self.label, self.onClick = anchor, rect, label, onClick
      return self
    end
  end
  return setmetatable(o, { __index = function(t) return t end, __call = function(t) return t end })
end
main = { sharedItemList = {} }
function main:OpenConfirmPopup(title, message, label, fn)
  confirm = { title = title, message = message, label = label, fn = fn }
end
""" % (ROOT, ROOT))

lua.execute('dofile("%s/src/Classes/SharedItemListControl.lua")' % ROOT)
lua.execute("""
main.sharedItemList = { { name = "Item A" }, { name = "Item B" } }
control = setmetatable({ controls = {}, list = main.sharedItemList }, { __index = SharedItemListControl })
control:SharedItemListControl(nil, nil, {})
""")

del_all = lua.eval("control.controls.deleteAll")
check(del_all is not None, "共享物品列表新增 deleteAll 按钮")
check(lua.eval("control.controls.deleteAll.label") == "Delete All", "按钮标签为 Delete All")
check(lua.eval("control.controls.deleteAll.enabled()") is True, "列表非空时按钮可用")
check(lua.eval("type(control.controls.deleteAll.onClick)") == "function",
      "按钮绑定了点击回调")

lua.execute("control.controls.deleteAll.onClick()")
confirm = lua.eval("confirm")
check(confirm["title"] == "Delete All", "确认弹窗标题正确")
check(confirm["message"] == "Are you sure you want to delete all items from the shared item list?",
      "确认提示文本正确")
check(confirm["label"] == "Delete", "确认按钮标签为 Delete")
lua.execute("confirm.fn()")
check(lua.eval("#main.sharedItemList") == 0, "确认后共享物品列表被清空")
check(lua.eval("control.selIndex == nil and control.selValue == nil") is True,
      "清空后选中状态重置")
check(lua.eval("control.controls.deleteAll.enabled()") is False, "列表清空后按钮禁用")

src = Path(ROOT + "/src/Classes/SharedItemListControl.lua").read_text(encoding="utf-8")
check('new("ButtonControl"):ButtonControl({"RIGHT",self.controls.delete,"LEFT"}, {-4, 0, 70, 18}, "Delete All"' in src,
      "删除全部按钮紧邻删除按钮左侧")
check("Are you sure you want to delete all items from the shared item list?" in src,
      "删除全部带二次确认提示")
check("wipeTable(self.list)" in src, "确认后清空整个共享物品列表")
check("self.selIndex = nil" in src and "self.selValue = nil" in src,
      "清空后重置选中状态")

sync = Path(ROOT + "/tools/sync_zh_to_release.py").read_text(encoding="utf-8")
check('"Classes/SharedItemListControl.lua"' in sync,
      "SharedItemListControl.lua 已加入发布版直接复制名单")
check('"Classes/SharedItemListControl.lua",\n            "Modules/Common.lua"' in sync,
      "SharedItemListControl.lua 已加入自动更新保护名单")

common = Path(ROOT + "/src/Modules/I18n/zh_CN/Common.lua").read_text(encoding="utf-8")
check('["Delete All"] = "删除全部"' in common, "按钮中文译名为删除全部")
check('["Are you sure you want to delete all items from the shared item list?"] = "确定要删除共享物品列表中的所有物品吗？"' in common,
      "确认提示已汉化")

if failures:
    print("\n失败 %d 项" % len(failures))
    raise SystemExit(1)
print("\n全部通过")
