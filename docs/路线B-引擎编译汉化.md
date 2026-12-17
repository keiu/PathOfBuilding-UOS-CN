# 路线 B：改引擎源码 + GitHub Actions 编译，让 PoB 显示中文

## 原理

官方引擎 `r_font.cpp` 把字形表写死成 128 个 ASCII 槽。我们改引擎源码，
改成**按 Unicode 码位索引字形**，并识别 tgf 注释里的 `[U+XXXX]`。
改完用引擎自带的 GitHub Actions 编译出 DLL，替换本项目的 `SimpleGraphic.dll`。

**全部改动已在本仓库准备好，你只需要：fork 引擎 → 上传一个文件 → 等编译 → 下载 DLL。**

## 本仓库已准备好的文件

| 文件 | 用途 |
|---|---|
| `tools/engine-patch/r_font.cpp` | 打好补丁的引擎字体源码（**要上传到引擎仓库的就是这一个文件**） |
| `tools/engine-patch/r_font.cpp.orig` | 原始版本，用于对比/回退 |
| `tools/engine-patch/ui_main.cpp.zh.patch` | 中文输入源码补丁建议（基于 keiu fork，重编译 DLL 时用） |
| `tools/patch_dll_utf8_input.py` | 当前 DLL 的等价二进制补丁（无法重编译时使用） |
| `runtime/SimpleGraphic/Fonts_CN_compact/` | 精简中文图集（7 字族 × 8 字号，tgf 带 `[U+XXXX]` 注释），编译好 DLL 后安装它 |
| `runtime/SimpleGraphic/install_cn_fonts.py` | 字体安装脚本（需小改一处指向 compact 目录） |
| `src/Modules/I18n.lua` | 翻译 hook（编译好 DLL 后把 `I18n.enabled` 改成 `true`） |
| `tools/fontgen/gen_font.py` | 字体生成器，已加 `--compact` 参数 |

补丁的具体改动（已写入 `r_font.cpp`）：
1. `f_glyph_s glyphs[128]` → `std::unordered_map<char32_t, f_glyph_s> glyphs`
2. `Glyph(char)` → `Glyph(char32_t)`，按码位查表
3. 解析 tgf 时优先读 `[U+XXXX]` 注释当码位，无注释时回退行号（**兼容原版英文 tgf**）
4. 删除 `numGlyph >= 128` 上限和所有 `ch >= numGlyph` 判断，改用 `HasGlyph(ch)`；
   没收录的字符仍显示 `[U+XXXX]`，方便排查漏字

## 操作步骤

### 第 1 步：fork 引擎仓库

打开 https://github.com/PathOfBuildingCommunity/PathOfBuilding-SimpleGraphic
点右上角 **Fork**（Fork 到你自己的账号，保持公开，这样 Actions 免费且能下载产物）。

### 第 2 步：替换字体源码

在**你 fork 的仓库**里：

1. 进入 `engine/render/` 目录，点 `r_font.cpp`
2. 点铅笔图标（Edit），把本地 `tools/engine-patch/r_font.cpp` 的**全部内容**粘贴覆盖
   - 如果你装了 Git，也可以 clone 后直接 `cp`：
     ```bash
     cp "I:/Workspaces/PathOfBuilding-dev/tools/engine-patch/r_font.cpp" <你的引擎仓库>/engine/render/r_font.cpp
     git add engine/render/r_font.cpp && git commit -m "Support CJK glyphs by codepoint" && git push
     ```

### 第 3 步：等 GitHub Actions 编译

1. 在你 fork 的仓库点 **Actions** 标签
2. 左侧选 **Build DLL**，应看到刚才 push 触发的运行记录
3. 等它变绿（约 5–15 分钟，首次会缓存 vcpkg 依赖，慢一些）
4. 点进那次运行，页面底部 **Artifacts** 里下载：
   - `SimpleGraphic-x64-windows.dll`（主 DLL）
   - `SimpleGraphic-x64-windows-deps.dll`（依赖 DLL 压缩包）
   - 如需要也下 `*-pdb`（符号文件，可选）

> 若 Actions 没自动跑：进 **Settings → Actions → General**，确认允许 Actions；
> 或手动点 **Run workflow**。

### 第 4 步：替换本项目的 DLL（先备份！）

```bash
# 备份原 DLL
cd "I:/Workspaces/PathOfBuilding-dev/runtime"
mkdir -p dll_backup
cp SimpleGraphic.dll dll_backup/
# 把第 3 步下载的 SimpleGraphic-x64-windows.dll 解压后复制过来，覆盖 SimpleGraphic.dll
# 依赖 DLL 若比本项目现有的新，也一并解压到 runtime/ 覆盖
```

> **只替换 DLL，不动 exe**。exe 只是个 410KB 的加载器，Lua API 由 DLL 提供，
> 补丁没有改任何导出接口，所以现有 `src/` 的 Lua 代码照常工作。

### 第 5 步：安装精简中文图集

直接指定 compact 目录安装（脚本已支持第二个参数，无需改代码）：

```bash
cd "I:/Workspaces/PathOfBuilding-dev/runtime/SimpleGraphic"
python install_cn_fonts.py install Fonts_CN_compact
```

脚本会先备份当前 `Fonts/`，再装入中文图集。以后还原仍是
`python install_cn_fonts.py uninstall`。

### 第 6 步：开启翻译

把 `I:/Workspaces/PathOfBuilding-dev/src/Modules/I18n.lua` 第 26 行改为：

```lua
I18n.enabled = true
```

### 第 7 步：运行验证

双击 `runtime/Path{space}of{space}Building.exe`：
- 界面应显示中文页签（天赋/技能/物品/计算/配置）
- 若某处显示 `[U+XXXX]`，说明那个字没收录进图集——记下码位，往 `gen_font.py` 的字符集里加，重新生成图集
- 若整个程序崩溃：把 `dll_backup/SimpleGraphic.dll` 还原，检查 DLL 架构是否为 x64

## 回滚

```bash
cd "I:/Workspaces/PathOfBuilding-dev/runtime"
cp dll_backup/SimpleGraphic.dll ./SimpleGraphic.dll
cd SimpleGraphic && python install_cn_fonts.py uninstall
# 并把 I18n.lua 的 I18n.enabled 改回 false
```

## 已知边界与风险

0. **全角标点（已修复 2026-11-19）**：早期图集漏收全角标点，界面出现 `[U+FF1A]`（：）、
   `[U+FF01]`（！）等。现已在 `gen_font.py` 的 `build_codepoints()` 加入
   `range(0xFF01, 0xFF65)`（全角标点区），并重新生成了 `Fonts_CN_compact/` 与 `Fonts/`。
   字典用到的 `！（） ，： ；` 均已覆盖。若以后新增译文用了别的全角符号，同样先补字符集再重生成。

1. **需要 GitHub 账号**来 fork 和跑 Actions（免费额度足够）。
2. **DLL 版本漂移**：你 fork 的是当前 master，和本项目的 2.9MB DLL 可能不是同一版本。
   补丁只动了字体模块，理论上兼容，但**务必先备份原 DLL**；若出现运行时错误，
   优先怀疑 DLL 版本差异，可尝试 fork 与本项目同 tag 的引擎版本再编译。
3. **微软雅黑授权**：图集由本机 `msyh.ttc` 生成，仅限个人使用。要分发请用 OFL 字体：
   ```bash
   python gen_font.py --font "NotoSansCJKsc-Regular.otf" --index 0 --out <目录> \
       --families "Liberation Sans,..." --sizes 10,12,14,16,18,20,22,24 --compact
   ```
4. **上游更新**：以后 PoB 或引擎升级，需要把补丁 rebase 到新版本 r_font.cpp（改动集中，容易迁移）。
5. **词条翻译量**：字体只解决"能显示"，界面文案仍需往 `I18n.lua` 的 `dict` 里逐步加词条。

## 中文输入（UTF-8）的源码修改建议

参考仓库：https://github.com/keiu/PathOfBuilding-SimpleGraphic （fork 自上游，2026-11-19 的 `627903a`）。
该 fork 相对上游**只改了 `engine/render/r_font.cpp`**：把 128 槽字形表换成 `unordered_map<char32_t, f_glyph_s>`，
按 `[U+XXXX]` 注释读码位。这与本仓库 `tools/engine-patch/r_font.cpp` 的做法一致，**字体部分无需再改**。

但它**没有修复输入**：`ui_main.cpp` 的 `CallKeyHandler()` 仍是

```cpp
if (key < 128) lua_pushfstring(L, "%c", key);
else           lua_pushstring(L, NameForKey(key));  // 未命名字符 -> "?"
```

所以中文 IME 的 codepoint 在 C++ 层就变成 `?`，Lua 侧无法恢复。若以后重新编译 DLL，
建议在该 fork 基础上再应用 `tools/engine-patch/ui_main.cpp.zh.patch`：

- 保留 `NameForKey()` 对功能键（F1/方向键等）的命名；
- 其余 `key >= 128` 按 1~4 字节 UTF-8 编码后 `lua_pushlstring()`；
- 与已改好的 `r_font.cpp`（Unicode 字形表）及引擎内部 UTF-8 解码正好闭环。

当前实际部署的 DLL 是用 `tools/patch_dll_utf8_input.py` 做的**等价二进制补丁**，因为本机没有 VS/CMake 工具链。
该脚本有三个关键点（源码重编译后就不再需要）：

1. 2.69.0 编译器把 `NameForKey` 的查表循环**内联进 `CallKeyHandler`**，独立函数没有调用点；必须补两处 fallback。
2. 内联处 key 存在 `ebx` 而非 `edx`，补丁指令为 `mov edx, ebx; call <cave>`。
3. 代码洞里访问缓冲区必须用 `lea rax, [rip+...]`，不能用绝对 VA——DLL 会被 ASLR 重定位。
4. 内联点补完 `mov edx, ebx; call` 后，紧跟着的指令直接把 `rdx` 当字符串指针传给
   `lua_pushstring`；因此代码洞返回时必须 `mov rdx, rax`，否则会把按键码当指针导致访问违例。

## 验证状态（本仓库内已完成）

- 补丁 diff 已逐行核对，覆盖全部 6 个关键点（include / 结构 / 解析 / 3 处 tofu / 3 处 Glyph 调用）
- `r_font.h` 已确认：`f_fontHeight_s` 仅 cpp 内部使用，改结构不破坏对外接口
- compact 字体生成器已实测：229 行 vs 原 4 万行，`[U+XXXX]` 注释正确，无空占位
- 完整精简图集已生成：`Fonts_CN_compact/`（105MB，7 字族 × 8 字号）
- **未经真实编译验证**：本机无 VS/CMake 工具链，需靠你的 GitHub Actions 编译确认
