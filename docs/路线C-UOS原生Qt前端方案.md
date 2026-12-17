# 路线 C：让汉化版 PoB 原生运行在 UOS（x86_64）上的 Qt 前端方案

> 目标：不用 Wine / 兼容层，在统信 UOS（x86_64）上原生运行当前汉化版 Path of Building。
> 取舍：界面中文即可，复用现有 `src/` 全部 Lua 翻译；不要求保留 Windows 版那套 TGA 中文字体图集。
> 本文只做技术论证与方案对比，不改动代码。调研日期：2026-12-16。

---

## 0. 结论先行

**能做，但它是一个"移植开发项目"，不是一次配置。**

- Windows 发布版（`.exe` + `SimpleGraphic.dll`）是 PE 二进制，依赖 D3D/ANGLE/GLFW + MSVC 运行库，**不可能**在 UOS 上原生运行。
- PoB 的全部业务逻辑（计算、数据库、UI 布局、翻译）都在 `src/` 的纯 Lua 里，**可以 100% 复用**。缺的只是一个"原生渲染外壳"。
- 这个外壳就是**用 Qt 重新实现 SimpleGraphic 暴露给 Lua 的那套 API**。上游社区已有可参考实现（`pobfrontend`，Qt6 分支 + LuaJIT），但直接拿来用会踩三个坑：**中文打不出来、新版 API 缺失、字体观感变化**。

三条路线里，推荐 **路线 C2：拿 `pobfrontend` 二次开发**（而不是从零自研，也不是移植 SimpleGraphic 到 Linux）。理由见第 3、4 节。

**能力边界**：本工作区是 Windows，无法编译/运行 Linux 原生程序。我能交付 C++ 源码补丁、构建与打包脚本、逐项适配清单；**编译与迭代验证必须在你的 UOS 机器上完成**。

---

## 1. 为什么"换前端"可行：架构分工

```
┌─────────────────────────────────────────┐
│  src/  Lua 业务层（可跨平台，无需改动）      │
│  计算引擎 / 物品库 / 天赋树 / I18n 42 词典   │
│  Common.lua / ItemDBControl / 中文搜索      │
└──────────────────┬──────────────────────┘
                   │  60+ 个全局 API（契约见 src/_SimpleGraphic.def.lua）
┌──────────────────▼──────────────────────┐
│  渲染外壳（平台相关，需要原生实现）           │
│  Windows: SimpleGraphic.dll (C++/D3D)     │
│  Linux/UOS: 待实现的 Qt6 前端 (C++/OpenGL) │
└─────────────────────────────────────────┘
```

`src/_SimpleGraphic.def.lua` 是引擎对 Lua 暴露的**完整 API 契约**（60+ 函数），涵盖：

| 类别 | 主要 API |
|---|---|
| 回调 | `SetCallback` / `GetCallback` / `SetMainObject` |
| 图像 | `NewImageHandle` / `Load` / `LoadArtRectangle` / `LoadArtArcBand` / `NewArtHandle` / `ImageSize` |
| 纹理（2.5 版新增） | `Texture.new` / `Allocate` / `Load` / `Save` / `Info` / `StackTextures` |
| 绘制 | `DrawImage` / `DrawImageQuad` / `DrawString` / `DrawStringWidth` / `DrawStringCursorIndex` / `SetViewport` / `SetDrawColor` / `SetBlendMode` / `SetDrawLayer` |
| 屏幕/DPI（2.5 版新增） | `GetScreenSize` / `GetScreenScale` / `GetDPIScaleOverridePercent` / `SetDPIScaleOverridePercent` |
| 输入 | `IsKeyDown` / `GetCursorPos` / `SetCursorPos` / `Copy` / `Paste` |
| 系统 | `GetScriptPath` / `GetRuntimePath` / `GetUserPath` / `MakeDir` / `NewFileSearch` / `Deflate` / `Inflate` / `LaunchSubScript` / `OpenURL` / `SpawnProcess` / `GetTime` |
| 控制台/进程 | `ConPrintf` / `ConExecute` / `Exit` / `Restart` / `TakeScreenshot` |

只要这套 API 在 Linux 上被实现，`src/` 一行都不用改就能跑。这就是"换前端"的全部原理。

---

## 2. 关键发现：Qt 路线的三个真问题

我逐行核对了 `pobfrontend`（qt6 分支）源码和本仓库的实际调用，得出三条硬事实。这三点决定了方案不能"照搬现成前端"。

### 2.1 中文显示：反而变简单了（好消息）

`pobfrontend` 的文本渲染是 **Qt `QFont`/`QPainter` 即时栅格化**：`DrawString(text)` → `QImage` → `QOpenGLTexture` → 贴图绘制。它**不读** `.tgf`/`.tga` 字体图集。

- 含义 1：你为重编译 DLL 准备的 TGA 中文字体包（`Fonts_CN_compact/`、`r_font.cpp` 的 Unicode 字形表补丁）在 Qt 路线上**全部用不到**。
- 含义 2：中文显示依赖 **UOS 系统字体 + Qt 字体回退**。UOS 自带文泉驿/Noto CJK，显示中文没问题；但 `pobfrontend` 把字体写死为 7 个映射（`FIXED`/`VAR`/`FONTIN`…，对应 Bitstream Vera / Liberation / Fontin），需要在前端里给 CJK 配一个回退字体，否则可能出方块。
- 含义 3：界面观感会和 Windows 版不同（Fontin 字体在 UOS 上通常没有）。属可接受取舍。

### 2.2 中文输入：现成前端完全不支持（最大坑）

`pobwindow.cpp` 的 `keyPressEvent()` 只处理 `event->key()` 在 **ASCII 32–126** 的字符；其他按键落到 `"ASDF"` 占位分支；**没有 `inputMethodEvent()`、没有 `QInputMethod`、没有任何 IME 提交逻辑**。

这意味着：**用现成 `pobfrontend`，界面能显示中文，但中文输入法打一个字都进不去**——而"粘贴国服物品文本 → 反查英文 → 解析"和"中文搜索"正是你这版汉化的核心玩法，输入坏了等于废了一半。

这正是你在 `ui_main.cpp.zh.patch` 里解决的问题（把 IME 的 Unicode 码位转 UTF-8 推给 Lua）。在 Qt 路线上，这段要用 Qt 的事件体系重写——**必须自己实现**，现成前端没有可抄的。

### 2.3 API 版本漂移：现成前端太老

`pobfrontend` 是 2020 年前后的项目（依赖 Qt5 起家，qt6 分支仍在维护但落后）。本仓库 `src/` 实际调用了 2.5 版引擎新增的 API，现成前端很可能没实现：

| API | 本仓库调用次数 | 风险 |
|---|---|---|
| `GetScreenScale` | 5 | AUR 包已有用户报告 `getscreenscale nil value` 错误 |
| `SetDPIScaleOverridePercent` / `GetDPIScaleOverridePercent` | 7 / 3 | 高 DPI 缩放直接报错 |
| `Texture.new` / `Allocate` / `StackTextures` | 1 / 240* / 1 | 天赋树/图片合成路径 |
| `NewArtHandle` / `LoadArtArcBand` | 1 / 1 | 弧形图集加载 |
| `LaunchSubScript` | 7 | 导出/计算子进程 |
| `Deflate` / `Inflate` | 5 / 11 | 分享码压缩、网络数据 |
| `Copy` / `Paste` | 69 / 5 | 剪贴板（与中文导入强相关） |
| `NewFileSearch` / `OpenURL` / `SpawnProcess` | 21 / 12 / 3 | 文件浏览、开浏览器 |
| `ConPrintf` / `StripEscapes` | 大量 / 14 | 控制台与文本转义 |

\* `Allocate` 含 Lua 表方法同名调用，需实际甄别，但引擎级 `Texture:Allocate` 确实在用。

**结论**：直接拿现成 `pobfrontend` 跑本仓库 `src/`，会在启动或首次交互时立刻 Lua 报错。补齐 API 是必要工作量。

---

## 3. 三条路线对比与推荐

| 维度 | C1 从零自研 Qt 前端 | C2 改造 `pobfrontend`（推荐） | B 移植 SimpleGraphic 到 Linux |
|---|---|---|---|
| 起点 | 空白 | 已有窗口/OpenGL/贴图/约 80% 渲染 API | 已有全部 C++ 引擎源码 |
| 中文显示 | 自己接系统字体 | 改字体回退即可 | **复用你的 TGA 中文图集** |
| 中文输入 | 自己实现 IME | **自己实现 IME** | 复用你的 `ui_main.cpp.zh.patch` |
| API 覆盖 | 全部自己写 | 补约 20 个新 API | 天然全覆盖 |
| 编译复杂度 | Qt6 + LuaJIT | Qt6 + LuaJIT + lcurl + lzip | CMake + GLFW/GL/X11 + vcpkg 依赖 |
| 观感一致性 | 差 | 中 | 高（与 Windows 版一致） |
| 总体工作量 | 很大 | **中** | 大～很大 |
| 主要风险 | 重复造轮子、遗漏 API | IME、API 补齐、字体回退 | 引擎 Linux 移植无官方支持，依赖地狱 |

**推荐 C2**，理由：
1. 窗口管理、OpenGL 绘制、图片异步加载、Lua 桥接这些"脏活"现成前端已经写好且经过社区验证（Arch AUR 包在用）。
2. 你的核心资产是 `src/` 的 Lua 翻译，C2 能原样复用；引擎级 TGA 补丁本就不是必须保留的目标（你已选"界面中文即可"）。
3. 唯一必须自研的是 IME 输入——这部分无论哪条 Qt 路线都躲不掉，且工作量可控（见 5.2）。

**不推荐 B**：SimpleGraphic 上游是 Windows 优先，没有官方 Linux 构建；要自己处理 GLFW/X11/ANGLE→OpenGL 的依赖替换，还要把你的 DLL 二进制补丁还原成可移植源码改动，性价比低。它只在"必须像素级复刻 Windows 版观感 + 必须用原 TGA 字体"时才值得。

**关于 PoB Redux（pobredux.com）**：它提供原生 Linux 的 `.deb`/AppImage，可作为"先验证 UOS 能跑原生 PoB"的冒烟参照；但它明确声明物品/技能/天赋名保持英文，不满足汉化目标，不能作为交付方案。

---

## 4. 推荐方案技术拆解（C2）

### 4.1 现成可用的部分

`pobfrontend`（qt6 分支）已实现：`SetCallback`/回调派发、`OnFrame` 绘制循环、`DrawImage`/`DrawImageQuad`、`DrawString` 系列、`SetDrawColor`/`SetBlendMode`/`SetDrawLayer`/`SetViewport`、`GetScreenSize`、`GetCursorPos`/鼠标事件、`IsKeyDown`、`NewFileSearch`、`Paste` 基础等。构建用 Meson + Ninja，AUR 的 `PKGBUILD` 是可直接参考的打包模板。

### 4.2 必须补的部分（按优先级）

1. **IME 中文输入（P0）**：见 5.2，这是交付能否成立的关键。
2. **缺失的新版 API（P0）**：`GetScreenScale`、`Get/SetDPIScaleOverridePercent`、`Texture` 系列、`NewArtHandle`/`LoadArtArcBand`、`LaunchSubScript`、`Deflate`/`Inflate`、`Copy`/`Paste` 等。逐个对照 `_SimpleGraphic.def.lua` 实现，先用"最小可用桩函数 + ConPrintf 打日志"跑通，再补真实实现。
3. **CJK 字体回退（P1）**：给 `fontMap` 的 7 个字体各配 CJK fallback，或在 `DrawString` 里对含非 ASCII 的文本改用系统 CJK 字体。
4. **剪贴板（P0）**：`Copy`/`Paste` 要走 Qt `QClipboard`，且与 IME 一起决定"国服文本导入"能否工作。
5. **路径与 UTF-8（P1）**：`GetScriptPath`/`GetRuntimePath`/`GetUserPath` 用 Linux 路径；确保 `I18n.lua` 的词典目录 `Modules/I18n/zh_CN/` 被正确加载。

### 4.3 运行依赖（x86_64 UOS）

| 依赖 | 用途 | UOS 获取方式 |
|---|---|---|
| Qt6 Base（含 OpenGL Widgets） | 窗口/字体/剪贴板 | `apt install qt6-base-dev libqt6opengl6-dev` |
| LuaJIT | Lua 5.1 兼容运行时 | `apt install libluajit-5.1-dev` |
| luautf8 | 中文字符串处理（`utf8.len`/`utf8.sub`） | 需源码编译（`lua51-utf8`），**LuaJIT 版要单独编** |
| libcurl + Lua-cURLv3 | 网络/API | 源码编译 `lcurl.so` |
| zlib + lzip | 压缩（`Deflate`/`Inflate`） | 源码编译 `lzip.so` |
| libGL | OpenGL | `apt install libgl1-mesa-dev` |
| 中文字体 | CJK 显示 | UOS 自带 Noto/文泉驿，或 `apt install fonts-noto-cjk` |

> UOS 软件源可能版本较旧或需开发者模式/授权；编译工具链（`build-essential meson ninja-build pkg-config`）要提前确认可用。

---

## 5. 关键实现要点

### 5.1 中文显示：系统字体回退

不需要移植 TGA 图集。在 `DrawString` 构造文本纹理时：

- 检测 `text` 是否含 CJK 码位（U+4E00–U+9FFF 等）；
- 若含，选用系统 CJK 字体（如 `Noto Sans CJK SC`）作为 `QFont` family，或设置 `font.insertSubstitution()`；
- 继续用现有 `QFontMetrics` → `QImage` → `QOpenGLTexture` 流程；
- 注意 `DrawStringCursorIndex` 按 `QString` 的 UTF-16 单元推进，CJK（BMP 内）一个汉字算一个单元，与 Lua 侧 UTF-8 字节偏移不同——需在 Lua 桥接处做"UTF-8 字节 ↔ 字符索引"转换，否则中文输入框光标会错位。

### 5.2 中文输入：必须自研的 IME 路径（核心）

在 `POBWindow` 增加 `inputMethodEvent(QInputMethodEvent *event)`，把提交文本按 UTF-8 逐字符推给 Lua 的 `OnChar` 回调（PoB 的 `EditControl` 就是靠 `OnChar(key, dblclk)` 接收字符的）。示意：

```cpp
void POBWindow::inputMethodEvent(QInputMethodEvent *event) {
    // 1. 先处理预编辑串（可选：更新候选框显示）
    //    event->preeditString()
    // 2. 提交文本：逐 Unicode 码位转 UTF-8，走 OnChar
    QString commit = event->commitString();
    for (QChar ch : commit) {
        uint cp = ch.unicode();
        char utf8[5]; int n = 0;
        if (cp < 0x80)        { utf8[n++] = char(cp); }
        else if (cp < 0x800)  { utf8[n++] = char(0xC0 | (cp >> 6));
                               utf8[n++] = char(0x80 | (cp & 0x3F)); }
        else                  { utf8[n++] = char(0xE0 | (cp >> 12));
                               utf8[n++] = char(0x80 | ((cp >> 6) & 0x3F));
                               utf8[n++] = char(0x80 | (cp & 0x3F)); }
        lua_pop(L, 2);                 // 仿 keyPressEvent：移除已压入的 OnKeyDown/占位
        pushCallback("OnChar");
        lua_pushlstring(L, utf8, n);
        lua_pushboolean(L, false);
        lua_pcall(L, 3, 0, 0);
    }
    update();
}
```

同时把窗口属性设为可接受输入法：`setAttribute(Qt::WA_InputMethodEnabled, true)`，并在 `keyPressEvent` 里对 `event->text()` 非空的可打印字符（包括未走 IME 的直接输入）也走 UTF-8 `OnChar`，而不是只认 ASCII 32–126。这段逻辑与你 `ui_main.cpp.zh.patch` 的思路一致，只是换到 Qt 事件层。

**验证方法**：编译后依次测——① 中文输入法往"新建Build名称"输入框打汉字；② 复制国服物品文本到剪贴板并 `Paste`；③ 在物品/词缀搜索框输中文看是否能搜到（依赖 `I18n.MatchChineseSearch`）。三项都过才算中文输入打通。

### 5.3 Lua 层：无需改动的部分

`src/` 下所有 Lua（含 `Modules/I18n/zh_CN/` 42 个词典、`Common.lua` 的 `sanitiseText`/`ReverseItemText`、`ItemDBControl` 等中文搜索改动）原样复制即可。保留 I18n 默认 `LOCALE = zh_CN`。注意 `manifest.cfg` 的打包排除项（词典目录不能被排除）。

---

## 6. 工作量清单（相对规模）

| 工作项 | 规模 | 说明 |
|---|---|---|
| 搭环境：Qt6/LuaJIT/lcurl/lzip 编译链 | 小 | 一次性与依赖版本搏斗 |
| 补齐 20+ 个新版 API | 中 | 契约明确，逐个对照实现 |
| IME 中文输入 | 中 | 核心自研项，需真机反复验证 |
| CJK 字体回退 + 光标索引转换 | 中 | 显示正确性与编辑体验 |
| 剪贴板 `Copy`/`Paste` | 小～中 | 与中文导入强相关 |
| 路径/UTF-8/词典加载适配 | 小 | Linux 路径差异 |
| `.deb` 打包 + 桌面图标 + 启动脚本 | 小 | 参考 AUR `PKGBUILD` 改造 |
| 真机回归（显示/输入/导入/搜索/计算） | 中 | 只能在 UOS 上做 |

**总体评估**：中等规模的移植项目。难度不在"写多少行"，而在 ① IME 与 Qt 事件体系的正确对接、② 新版 API 的逐项补齐、③ UOS 软件源/依赖版本的现实约束。

---

## 7. MVP 分阶段落地

- **阶段 1 · 冒烟**：在 UOS 上编译原版 `pobfrontend` + 英文 `src/`，确认 Qt/OpenGL/LuaJIT 环境能跑起 PoB。先排除环境问题。
- **阶段 2 · 汉化显示**：换成汉化版 `src/`（含词典），补 CJK 字体回退。目标：界面全是中文、无方块。此时中文还打不进去。
- **阶段 3 · 中文输入**：实现 `inputMethodEvent` + UTF-8 `OnChar` + 剪贴板。目标：5.2 的三项验证全过。
- **阶段 4 · API 补齐**：对照 `_SimpleGraphic.def.lua` 清掉所有 `nil value` 报错，覆盖天赋树、图片合成、分享码、导出等路径。
- **阶段 5 · 打包**：做 `.deb`、桌面图标、启动脚本，固化依赖安装脚本。

每阶段都应能在 UOS 上独立验证，避免一次性集成后难以定位问题。

---

## 8. 风险清单

1. **能力边界**：本工作区（Windows）无法编译/验证 Linux 原生程序；交付物是源码与脚本，真机编译迭代由你完成。
2. **IME 无现成参考**：`pobfrontend` 的输入实现是 ASCII-only，中文 IME 需从零设计；Qt 版本/输入法框架（ibus/fcitx）差异可能导致行为不同。
3. **API 契约漂移**：`_SimpleGraphic.def.lua` 是文档而非强制检查，可能漏实现某个函数导致运行时崩溃；建议加一个"启动时遍历契约、对缺失函数 ConPrintf 告警"的自检。
4. **字体观感与排版**：系统字体与 Fontin 字形宽度不同，可能导致界面文字溢出/截断（AUR 用户已反馈类似问题），需实测调 `fontFudge`/行高。
5. **LuaJIT + luautf8**：luautf8 需针对 LuaJIT 单独编译，版本不匹配会导致中文字符串函数失效。
6. **UOS 环境约束**：软件源版本旧、需开发者授权、Wayland 下 Qt OpenGL 黑屏（AUR 有 `QT_QPA_PLATFORM=xcb` 的 workaround）——需在第一阶段就摸清。
7. **自动更新**：PoB 的 `Update.exe` 是 Windows 组件，Linux 版需改为手动/git 更新，或自建更新逻辑。

---

## 9. 我能交付 / 需要你配合

**我可以交付（在 Windows 工作区完成）**：
- 基于 `pobfrontend` 的 IME 中文输入补丁（C++ 源码 patch）
- CJK 字体回退与光标索引转换补丁
- 缺失 API 的实现清单与桩代码骨架（对照 `_SimpleGraphic.def.lua`）
- UOS 编译构建脚本、依赖安装脚本、`.deb` 打包脚本（参考 AUR `PKGBUILD`）
- API 自检脚本与真机回归测试用例清单

**需要你配合**：
- 提供 UOS 机器的系统版本、Qt/LuaJIT 可用版本、`uname -m` 与 `apt` 可用性
- 在 UOS 上按阶段编译、运行、反馈报错（尤其 IME 部分需要真人输入法环境）
- 若 UOS 无法联网装依赖，需提供离线包或允许配置内网源

---

## 10. 事实依据（本次调研核对过）

- `src/_SimpleGraphic.def.lua`：引擎 API 完整契约，60+ 函数，含 2.5 版新增的 `Texture`/`StackTextures`/`GetScreenScale`/DPI 系列。
- `tools/engine-patch/`：现有汉化是引擎级改造（`r_font.cpp` Unicode 字形表 + `ui_main.cpp.zh.patch` UTF-8 输入 + TGA 中文字体包），详见 `docs/路线B-引擎编译汉化.md`。
- `pobfrontend`（github.com/ernstp/pobfrontend，qt6 分支）`src/lua_cb_gfx.cpp`：Qt `QFont`/`QPainter` 栅格化字体，固定 7 字体映射，不读 tgf/tga。
- `pobfrontend` `src/pobwindow.cpp`：`keyPressEvent` 仅处理 ASCII 32–126，无 `inputMethodEvent`。
- Arch AUR `path-of-building-community-git` 的 `PKGBUILD` 与评论：依赖 `qt6-base`/`luajit`/`lua51-utf8` 等，用 `pobfrontend` + LuaJIT 原生构建；已知 `getscreenscale nil value` 与 Wayland 黑屏问题。
- 上游 `PathOfBuildingCommunity` 使用 SimpleGraphic v2.5.x（Windows DLL 发布）。
