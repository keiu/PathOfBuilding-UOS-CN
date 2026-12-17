# 路线 C · UOS 落地操作手册（x86_64）

> 配套方案：`docs/路线C-UOS原生Qt前端方案.md`
> 配套脚本：`tools/uos/`（拷到 UOS 上运行）
> 目标：不用 Wine，在 UOS 上原生跑汉化版 PoB。界面中文，复用 `src/` 全部 Lua。
> 前提：x86_64、能开开发者模式、能联网（或用内网源）。

---

## 实测环境结论（2026-12-16，UOS Desktop 20 Professional / eagle）

`00_env_check.sh` 已在真机跑过，结论如下，后续步骤按此校准：

| 探测项 | 实测结果 | 对方案的影响 |
|---|---|---|
| 架构 | `x86_64`，内核 `4.19.0-amd64-desktop` | ✅ 符合预期 |
| 系统 | UOS Desktop 20 Professional（VERSION_ID=20, codename=eagle，Debian 系） | 软件源里**没有 Qt6 包** |
| Qt | Qt6 不可用、Qt5 未装 | **改走 Qt5 的 `master` 分支**，补丁已重写为 `patch_frontend_qt5.py` |
| 编译工具 | gcc/g++/make/pkg-config/git/unzip/rsync/python3/curl 齐全；cmake/meson/ninja 缺 | `01_install_deps.sh` 会补装 meson/ninja |
| LuaJIT | 未装 | `01_install_deps.sh` 会装 `libluajit-5.1-dev` |
| OpenGL/zlib | gl 19.2.6、zlib 1.2.11 有；**libcurl 开发库缺** | `01_install_deps.sh` 会装 `libcurl4-openssl-dev` |
| 中文字体 | 有 `Noto Sans CJK SC`（NotoSansCJK-Regular.ttc）+ 方正系列 | ✅ CJK 回退可直接用，无需额外装字体 |
| 磁盘 | `/home` 剩余 193G | ✅ 充足 |
| deb-src | 存在 | ✅ 可编译源码包 |
| sudo | 需要密码 | 装依赖时手动输入，正常 |

> ⚠️ **当前唯一阻塞**：探测显示 `/home/unis/PathOfBuilding-dev/src` 不存在——
> 仓库还没拷到 UOS。先做第 0 步的拷贝，再继续 01 之后的脚本。

---

## 先看懂全局：你要做的 7 步

```
① 开开发者模式 ── ② 装依赖 ── ③ 下源码 ── ④ 编译3个.so ── ⑤ 打补丁+编译Qt前端 ── ⑥ 组装运行 ── ⑦ 打包.deb
   (图形界面)      01脚本      02脚本       03脚本          04脚本            05脚本       06脚本(可选)
```

本仓库的 `src/`（游戏逻辑 + 42 个中文词典）**原样复制**，不用改一行。你真正的工作只有两件：
- **编译**一个原生 Qt 外壳（`pobfrontend`）并给它打中文补丁；
- 把 `src/`、纯 Lua 模块、`.so` 模块、前端二进制**拼到一个目录**里跑起来。

---

## 第 0 步：准备（本机 Windows 侧 + UOS 侧）

**本机侧**：把整个仓库 `I:/Workspaces/PathOfBuilding-dev/` 拷到 UOS，例如 `/home/unis/PathOfBuilding-dev/`
（探测显示你的用户名是 `unis`，这也是 `config.sh` 的默认路径，不用改）。
整个仓库较大（`src/` 约 816MB，多为图片资源），U 盘/共享目录拷贝需要一些时间。
`tools/uos/` 已在仓库内，一并带上。

**精简拷贝**（省掉 687MB 的 `PathOfBuildingCommunityCN.zip` 等无关文件）。在本机 Git Bash 里：

```bash
cd /i/Workspaces/PathOfBuilding-dev
mkdir -p /e/pob-transfer                      # 换成你的 U 盘挂载点
cp -a src runtime/lua tools/uos changelog.txt manifest.xml /e/pob-transfer/
tar -czf /e/pob-transfer.tar.gz -C /e/pob-transfer src runtime tools changelog.txt manifest.xml
```

UOS 侧解压到目标路径（注意 `config.sh` 默认期望 `/home/unis/PathOfBuilding-dev/src`）：

```bash
mkdir -p ~/PathOfBuilding-dev
tar -xzf /media/.../pob-transfer.tar.gz -C ~/PathOfBuilding-dev
ls ~/PathOfBuilding-dev/src/Launch.lua      # 确认拷贝成功
```

**UOS 侧**：先开开发者模式（否则 apt 装不了编译包）：
- 控制中心 → 系统安全 → 开发者模式 → 开启（或 设置 → 通用 → 开发者模式），按提示重启。

拷贝完成后，把终端打开到 `tools/uos/` 目录，按顺序执行下面步骤。

> 所有路径变量集中在 `tools/uos/config.sh`。如果你的仓库不在默认路径，
> 先编辑它：`POB_SRC_ROOT=/你的实际路径/PathOfBuilding-dev`。

---

## 第 1 步：环境探测（只读，先看结果）

```bash
chmod +x *.sh
./00_env_check.sh
```

**你要关注的输出**：
- 架构必须是 `x86_64`；
- `Qt6Core` / `Qt5Core` 哪个可用 → 决定用哪个分支；
- `luajit`、`gl`、`zlib`、`libcurl` 是否可用；
- 中文字体 `fc-list :lang=zh` 是否有输出；
- 最后一项能否找到 `src/`（**你上次这项是 WARN，仓库还没拷**）。

**把这份输出贴回对话**，我据此确认后面命令是否需要调整。

### 决策点：Qt6 还是 Qt5？（已按实测结论定案）

| 探测结果 | 做法 |
|---|---|
| 只有 Qt5 / Qt6 装不上（**你的情况**） | ✅ 默认走 `master` 分支 + `patch_frontend_qt5.py`，本手册按此写 |
| Qt6Core 可用 | 可选覆盖：`POBFRONTEND_BRANCH=qt6 ./02_fetch_sources.sh`，用 `patch_frontend.py` |

两个分支的补丁脚本都已就绪，`04_build_frontend.sh` 会按源码结构自动选择，不用手动改。

---

## 第 2 步：装依赖

```bash
sudo ./01_install_deps.sh
```

它安装：`build-essential`、`meson`、`ninja`、`pkg-config`、`git`、`unzip`、
`libluajit-5.1-dev`、`libgl1-mesa-dev`、`zlib1g-dev`、`libcurl4-openssl-dev`、
**`qtbase5-dev` + `qtbase5-dev-tools` + `libqt5opengl5-dev` + `qttools5-dev-tools`**、
`fonts-noto-cjk` 等。脚本末尾校验 `Qt5Core`/`Qt5Gui` 的 pkg-config，缺一个就报错停下。

**卡住怎么办**：
- apt 报"无法定位软件包 meson/ninja-build" → UOS V20 老源缺包，试 `apt-cache search meson` 找替代名，或换内网源；
- apt 报 Qt5 相关包定位不到 → 确认开发者模式已开、`deb-src` 源有效；
- sudo 要密码 → 正常，输入即可；
- 网络不通 → 用手机 USB 共享网络，或配置内网源。

---

## 第 3 步：下载第三方源码

```bash
./02_fetch_sources.sh
```

下载到 `~/pob-uos-build/`：
- `pobfrontend`（**master 分支 = Qt5**，原生 Qt 外壳；源码在根目录单文件 `main.cpp`）
- `Lua-cURLv3`（`lcurl.so` 源码）
- `luautf8`（`lua-utf8.so` 源码）
- `PathOfBuilding-runtime-src.zip`（`lzip.cpp` 源码，含 Linux 补丁所需）

如果有下载失败（GitHub 偶发被墙/超时），脚本会提示；手工下载对应文件放到
`~/pob-uos-build/` 再重跑即可。

---

## 第 4 步：编译三个 Lua 模块

```bash
./03_build_modules.sh
```

编译产物在 `~/pob-uos-build/modules/`：

| 模块 | 作用 | 缺失后果 |
|---|---|---|
| `lua-utf8.so` | 中文字符串处理（`EditControl.lua`/`Common.lua` 需要） | 输入框直接报错 |
| `lcurl.so` | 网络、交易 API、更新检查（`lcurl.safe` 由 `luaopen_lcurl_safe` 导出，无需单独 `lcurl/` 目录） | 联网功能失效 |
| `lzip.so`（可选） | 自动更新时解压 zip 包 | 仅影响自动更新；**分享码不受影响** |

脚本末尾会用 luajit 冒烟测试加载。**若某项 FAIL**，把报错贴回。

> **关于 `lzip.so`（你遇到的下载失败已彻底解决）**：
> 原 GitHub `/files/` 附件链接在国内常返回 0 字节损坏文件。**工具包已自带
> `vendor/PathOfBuilding-runtime-src.zip`**（内含从官方 `PathOfBuildingCommunity/PathOfBuilding-SimpleGraphic`
> 仓库取出的 `LZip/lzip.cpp`，天然跨平台），`02` 脚本会**优先用本地副本**，无需联网下载。
> 这份源码自带 `LZIP_EXPORT` 宏和 `#include "zlib.h"`，不需要打 AUR 旧补丁，`03` 会自动识别并跳过。
> 补充：`lzip.so` 只用于**自动更新解压 zip 包**（`UpdateCheck.lua`，首次运行 `first.run` 时加载）；
> **分享码的 Deflate/Inflate 是 Qt 前端原生 API，与 lzip.so 无关**，分享码照常可用。
> 即使 lzip 缺失也不影响启动/分享码/中文。继续 `./04_build_frontend.sh` 即可。

---

## 第 5 步：打补丁 + 编译 Qt 前端（核心）

```bash
./04_build_frontend.sh
```

这一步做四件事。`04_build_frontend.sh` 会**自动识别源码结构**选择补丁脚本：
master（Qt5，根目录 `main.cpp`）用 `patch_frontend_qt5.py`；
qt6（`src/` 子目录）用 `patch_frontend.py`。补丁用**文本锚点**定位、不依赖行号，
每处改动前备份 `.orig`。master 补丁已在下载的真实源码上试跑，9 处替换全部命中：

1. **字体表扩展（master 专属硬伤）**：master 的 `fontMap` 只认 `FIXED/VAR/VAR BOLD` 三种，
   而 `src/` 里 `GemTooltip.lua` 等**大量使用 `FONTIN SC`**——不扩展的话
   `luaL_checkoption` 会直接抛 Lua 错误。补丁把它扩到 7 种（含 FONTIN 全系列）。
2. **中文输入（关键）**：给 `pobwindow` 增加 `inputMethodEvent`，把拼音/五笔输入法提交的
   文字按 UTF-8 推给 `OnChar` 回调；`keyPressEvent` 对非 ASCII 直输也做同样处理。
   Lua 栈严格平衡（`pushCallback` 压 2 → 字符串+false 压 2 → `pcall(3,0,0)` 消耗 4）。
   ——这解决"界面是中文但打不出中文"的问题。
3. **中文字体回退**：3 处 `QFont` 构造在文本含非 ASCII 时改用系统 CJK 字体
   （默认 `Noto Sans CJK SC`，可用环境变量 `POB_CJK_FONT` 覆盖；你的 UOS 已自带）。
4. **补齐缺失 API**：加 `GetScreenScale`、DPI 系列、`GetDrawColor`、`GetCloudProvider`、
   `TakeScreenshot`、`SetForeground` 等 8 个桩函数——避免老前端缺函数导致的 `nil value` 崩溃。

**好消息（实测核对过）**：`Texture.new`/`StackTextures`/`NewArtHandle`/`LoadArtArcBand`
这些高级 API 在 `src/` 里**没有任何实际调用**，只是契约文件里的声明，所以不需要实现。
master 的 `DrawImage`（9 参数）和 `DrawImageQuad`（17 参数）已支持天赋树用的纹理坐标，
不需要补。`GetScreenScale`/DPI 在 Lua 侧本来就有 `and ... or 默认值` 保护。

**如果补丁报 FAIL**：说明上游 `pobfrontend` 代码变了。脚本会打印"哪个补丁、哪个锚点找不到"，
把那段贴回，我更新补丁脚本；不要手改。

**如果 ninja 编译报错**：通常是 Qt 模块没装全，把报错贴回。

### 就地修复脚本 `fix_patched_source.py`（重要）

我多次修正了 Qt5 补丁脚本（`patch_frontend_qt5.py`）：删除错误的 `setAttribute`、
修复 `PCall` 错误吞噬、补 `package.path`。**如果你 UOS 上的补丁脚本还是旧版**，
重跑 `04` 会再次插入错误代码。两种处理方式：

- **推荐**：确保 UOS 上的 `tools/uos/patches/patch_frontend_qt5.py` 是最新版，
  然后还原源码再重跑 `04`：
  ```bash
  cd ~/pob-uos-build/pobfrontend && for f in *.orig; do mv "$f" "${f%.orig}"; done
  cd ~/PathOfBuilding-dev/tools/uos && ./04_build_frontend.sh
  ```
- **省事（不用还原、不用重拷脚本）**：对已打过补丁的源码直接跑增量修复脚本，
  它幂等可重复运行，自动修好上述三项，然后只需重新编译：
  ```bash
  cd ~/pob-uos-build/pobfrontend
  python3 ~/PathOfBuilding-dev/tools/uos/fix_patched_source.py
  ninja -C build
  ```
  该脚本会打印每项的 `FIX`/`SKIP` 状态；重复跑会全部 `SKIP`，不会重复修改。

  > 注意：`fix_patched_source.py` 必须也是最新版（本次已更新第 2 项）。若 UOS 上
  > 是旧版脚本，可直接把本机 `tools/uos/fix_patched_source.py` 传过去覆盖后再跑。
  > 本次第 2 项改动的关键：Qt5 前端从未把 `traceback` 注册到 Lua registry，
  > `l_PCall` 却把它当错误处理器（`lua_pcall` 的 errfunc=1），一旦 `OnFrame` 抛
  > 真实错误，Lua 调用 nil 处理器 → `LUA_ERRERR` "error in error handling"，
  > 把真实错误完全掩盖。修法是 errfunc 改 0，直接返回真实错误对象。

---

## 第 6 步：组装并运行

> **前端已编译好、只想重组目录时**：可直接粘贴下面整段（完全自包含，不依赖脚本同步）。
> 它会把 `~/PathOfBuilding-UOS/` 重组成标准布局并立即启动。路径按默认环境变量，
> 若你的仓库不在 `~/PathOfBuilding-dev` 请先改前 3 行变量。
>
> ```bash
> SRC=/home/$(id -un)/PathOfBuilding-dev
> BUILD=$HOME/pob-uos-build
> RUN=$HOME/PathOfBuilding-UOS
> [ -f "$SRC/src/Launch.lua" ] || { echo "缺 $SRC/src/Launch.lua"; exit 1; }
> FE="$BUILD/pobfrontend/build/pobfrontend"
> [ -f "$FE" ] || { echo "缺编译产物 $FE，先跑 04"; exit 1; }
> rm -rf "$RUN" && mkdir -p "$RUN/runtime" "$RUN/src"
> cp -a "$SRC/src/." "$RUN/src/"
> cp "$FE" "$RUN/runtime/pobfrontend" && chmod +x "$RUN/runtime/pobfrontend"
> for f in "$BUILD"/modules/*.so; do [ -e "$f" ] && cp "$f" "$RUN/runtime/"; done
> [ -d "$BUILD/modules/lcurl" ] && cp -a "$BUILD/modules/lcurl" "$RUN/runtime/lcurl"
> for f in base64.lua dkjson.lua sha2.lua socket.lua xml.lua lua-profiler.lua; do
>   [ -f "$SRC/runtime/lua/$f" ] && cp "$SRC/runtime/lua/$f" "$RUN/runtime/"; done
> [ -d "$SRC/runtime/lua/sha1" ] && cp -a "$SRC/runtime/lua/sha1" "$RUN/runtime/sha1"
> for f in VeraMono.ttf LiberationSans-Regular.ttf LiberationSans-Bold.ttf; do
>   p=$(find "$SRC" -iname "$f" 2>/dev/null | head -1); [ -n "$p" ] && cp "$p" "$RUN/runtime/"; done
> [ -f "$SRC/changelog.txt" ] && cp "$SRC/changelog.txt" "$RUN/runtime/"
> [ -d "$RUN/runtime/sha1" ] && ln -sfn ../runtime/sha1 "$RUN/src/sha1"
> cat > "$RUN/src/sha1.lua" <<'EOF'
> package.path = "./?.lua;./?/init.lua;" .. package.path
> return require("sha1.init")
> EOF
> for f in base64.lua dkjson.lua sha2.lua socket.lua xml.lua lua-profiler.lua; do
>   [ -e "$RUN/runtime/$f" ] && ln -sfn "../runtime/$f" "$RUN/src/$f"; done
> for f in "$RUN"/runtime/*.so; do [ -e "$f" ] && ln -sfn "../runtime/$(basename "$f")" "$RUN/src/$(basename "$f")"; done
> [ -d "$RUN/runtime/lcurl" ] && ln -sfn ../runtime/lcurl "$RUN/src/lcurl"
> for f in VeraMono.ttf LiberationSans-Regular.ttf LiberationSans-Bold.ttf; do
>   [ -e "$RUN/runtime/$f" ] && ln -sfn "../runtime/$f" "$RUN/src/$f"; done
> cat > "$RUN/run.sh" <<'EOF'
> #!/usr/bin/env bash
> HERE="$(cd "$(dirname "$0")" && pwd)"
> cd "$HERE/src"
> export POB_CJK_FONT="${POB_CJK_FONT:-Noto Sans CJK SC}"
> export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"
> exec "$HERE/runtime/pobfrontend" "$@"
> EOF
> chmod +x "$RUN/run.sh"
> echo "组装完成，启动中: $RUN/run.sh"
> "$RUN/run.sh"
> ```

正常流程用脚本：

```bash
./05_assemble_run.sh
```

它会在 `~/PathOfBuilding-UOS/` 组装成 **PoB 官方标准布局**（`runtime/` + `src/` 平级）：

```
PathOfBuilding-UOS/
├─ run.sh                    ← 启动器（先 cd 到 src/，再从 runtime/ 拉起前端）
├─ runtime/                  ← 前端 + 引擎资源
│  ├─ pobfrontend            ← 原生 ELF 可执行文件
│  ├─ lua-utf8.so lcurl.so lzip.so
│  ├─ VeraMono.ttf LiberationSans-*.ttf
│  └─ changelog.txt
└─ src/                      ← 汉化版 Lua 脚本（原样，不平铺）
   ├─ Launch.lua  Main.lua  Classes/  Modules/  Data/  TreeData/  Assets/  Builds/
   │                        ← 含 42 个 I18n 词典(Modules/I18n/zh_CN/)
   ├─ base64.lua dkjson.lua sha2.lua xml.lua sha1.lua(垫片)
   ├─ *.so → ../runtime/*.so        ← 软链接，实体文件只在 runtime/
   └─ VeraMono.ttf 等 → ../runtime/ ← 软链接
```

> **为什么这样布局**：`pobfrontend` 用相对路径 `luaL_dofile("Launch.lua")` 启动，
> `LoadModule()` 也从启动工作目录（`scriptPath`）加载脚本，字体用相对路径
> `VeraMono.ttf`。因此**启动工作目录必须是 `src/`**（脚本所在处），而前端二进制
> 和引擎资源放在 `runtime/`。`run.sh` 就是干这件事：`cd src/ && ../runtime/pobfrontend`。
> `src/` 里指向 `runtime/` 的软链接让相对路径的依赖（字体、`.so`、纯 Lua 模块）
> 在 `src/` 工作目录下也能被找到，实体文件仍只在 `runtime/` 一份。
>
> 这是 PoB Windows 官方的目录结构，便于把 `src/`（汉化脚本）与 `runtime/`（引擎）
> 分开管理、分别更新。

脚本最后问"现在启动吗"，输入 `y` 就启动。也可手动：

```bash
cd ~/PathOfBuilding-UOS
./run.sh
# 等价于：cd src && POB_CJK_FONT=... QT_QPA_PLATFORM=xcb ../runtime/pobfrontend
```

#### 双击启动 / 分享给他人（可移动启动器）

目录内已提供 `Path Of Building CN.desktop`（已 `chmod +x` 并标记受信任），可在文件管理器里**双击直接启动**，无需打开终端。它位置无关：把整个 `PathOfBuilding-UOS` 文件夹拷到任意路径或分享给他人后，双击新位置的该文件仍能运行。

原理：桌面入口的 `Exec` 用字段码 `%k`（= 该 `.desktop` 自身的绝对路径）定位同目录的 `src/`、`runtime/`，因此不依赖固定安装路径。注意：

- 分享时请**打包整个文件夹**（`src/` + `runtime/` + 该 `.desktop`），不要只拷 `.desktop`。
- 首次在新机器双击，DDE 可能提示"是否信任此应用"，选"信任/允许运行"即可（系统安全机制）。
- 不要在 `Exec` 里写 `printf "%s"` 这类字面 `%`——桌面入口会把 `%` 当字段码解析。
- 若需自制同类启动器，模板如下（文件名可改，`%k` 与 `bash -c` 结构保持不变）：

```ini
[Desktop Entry]
Type=Application
Version=1.0
Name=Path Of Building CN
Exec=/bin/bash -c 'D="$(dirname "$(readlink -f "$0")")"; cd "$D/src" || exit 1; export POB_CJK_FONT="${POB_CJK_FONT:-Noto Sans CJK SC}"; export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"; exec "$D/runtime/pobfrontend"' %k
Icon=applications-games
Terminal=false
Categories=Game;
```
写完需 `chmod +x 文件.desktop && gio set 文件.desktop metadata::trusted true`。

### 验收清单（按顺序测）

1. **启动**：能进主界面、页签是中文（天赋/技能/物品/计算/配置）。
2. **中文显示**：没有方块 `□`、没有 `[U+XXXX]`。若有方块 → 换 `POB_CJK_FONT`。
3. **中文输入**：新建一个 Build，在名字框用输入法打中文，能正常上屏、光标不乱跳。
   ——这是本方案成败的关键，不过就说明 IME 补丁要调。
4. **国服文本导入**：复制国服物品文本到剪贴板，`Ctrl+V` 进物品框，能解析出物品。
5. **中文搜索**：在词缀/物品搜索框输中文，能搜到结果。
6. **计算**：随便配一个技能，DPS 有数值。
7. **分享码**：导入/导出一个分享码（不依赖 lzip.so，前端原生支持，应始终可用）。

任一项失败，记下**具体界面 + 终端报错**贴回。终端里 `ConPrintf` 的输出很有诊断价值。

---

## 第 7 步：打包 .deb（可选）

验收通过后：

```bash
sudo ./06_make_deb.sh
# 生成 ~/pob-uos-build/pathofbuilding-cn-uos_2.69.1_amd64.deb
sudo dpkg -i ~/pob-uos-build/pathofbuilding-cn-uos_2.69.1_amd64.deb
sudo apt -f install          # 依赖缺失时补装
```

安装后：`/usr/bin/pathofbuilding-cn`，应用菜单里有"流放之路构筑规划器"图标。

---

## 常见问题速查

| 现象 | 原因 | 处理 |
|---|---|---|
| 启动黑屏 | Wayland 会话 | `export QT_QPA_PLATFORM=xcb` |
| 界面方块字 / `[U+XXXX]` | 没找到中文字体 | `fc-list :lang=zh` 查字体名，设 `POB_CJK_FONT` |
| 中文打不进去 | IME 补丁未生效 | 确认第 5 步补丁全 APPLY；输入法用 ibus/fcitx 且窗口获焦 |
| `attempt to call a nil value: GetScreenScale` | API 桩没注册上 | 确认补丁"API: 注册桩函数"已 APPLY |
| `cannot open Launch.lua: 没有那个文件或目录` | 启动工作目录不是 `src/`（前端用相对路径找 `Launch.lua`）。当前布局是官方标准：`runtime/` 放前端、`src/` 放脚本 | 用启动器：`cd ~/PathOfBuilding-UOS && ./run.sh`（它会 `cd src/` 后启动 `runtime/pobfrontend`）。不要直接 `./runtime/pobfrontend`。若软链接缺失，重跑 `05` |
| `module 'sha1.init' not found: no file './sha1/init.lua'`（标准布局下，`runtime/sha1/` 有文件但 `src/sha1/` 缺失） | `sha1/init.lua` 内部用 `require "sha1.common"` 等点号路径，要求 `src/` 工作目录下能看到整个 `sha1/` 目录；只放 `sha1.lua` 垫片不够，还缺 `src/sha1/` 目录软链 | 就地修（免重编译）：`ln -sfn ../runtime/sha1 ~/PathOfBuilding-UOS/src/sha1` 后重新启动。已修复：`05` 会同时建 `src/sha1/` 目录软链 + `sha1.lua` 垫片；重跑 `05` 也可 |
| `module 'sha1' not found: no field package.preload['sha1']`（报错里只有 `./sha1.lua`、没有 `./sha1/init.lua`） | 前端默认 `package.path` 缺 `./?/init.lua`，`sha1` 是目录模块（`sha1/init.lua`）加载不到 | 已修复：补丁写入正确 `package.path` + `05` 放 `sha1.lua` 垫片和 `sha1/` 软链。就地修（免重编译）：在 `src/` 建 `sha1.lua`，内容 `package.path="./?.lua;./?/init.lua;"..package.path; return require("sha1.init")`，并建 `sha1` 目录软链指向 `runtime/sha1` |
| 打开 BD / 任意帧报：`Error: In 'OnFrame': error in error handling` | Qt5 前端从未把 `traceback` 注册进 Lua registry，`l_PCall` 却拿它当错误处理器（`lua_pcall` 的 errfunc=1，值为 nil）。`OnFrame` 一抛真实错误，Lua 调用 nil 处理器 → `LUA_ERRERR`，把真实错误掩盖成 "error in error handling" | 已修复：`l_PCall` 改用 errfunc=0，直接返回真实错误对象。重编译：在源码目录跑最新版 `fix_patched_source.py` → `ninja -C build` → `./05_assemble_run.sh`。修好后框里会显示**真实**错误，把框内文字贴回再针对性修 |
| `error loading module 'Classes.CompareBuySimilar' ... unexpected symbol near '?'`（或 `'+'`/`'..'`） | PoB 2.69.x 上游使用 Windows 版 LuaJIT 扩展语法（`?.:lower()`、`x ..= y`、`x += 1`），系统 LuaJIT 不支持 | 已修复：`05_assemble_run.sh` 复制 `src/` 后自动调用 `tools/uos/fix_lua_syntax.py`。就地修（免重编译）：`python3 tools/uos/fix_lua_syntax.py ~/PathOfBuilding-UOS/src` 后重启 |
| 保存设置（改 UI 缩放等）报 `In 'OnFrame': Modules/Main.lua:1375: attempt to index local 'localManXML' (a nil value)` | 点「保存」会调 `main:SetManifestBranch()`，它读 `manifest.xml` 写回分支名；UOS 独立运行版没有这个文件（也不需要自动更新），`localManXML` 为 nil 时无条件 `xml.SaveXMLFile(localManXML[1], ...)` 崩溃 | 已修复：`SetManifestBranch()` 在读不到 manifest 时直接 `return`，不影响设置保存。就地修（免重编译）：在 `Modules/Main.lua` 的 `if localManXML and localManXML[1].elem == "PoBVersion" then` 前插入 `if not localManXML or not localManXML[1] then return end` 后重启 |
| 中文文字超框、上下行重叠、与数字错位（英文正常） | CJK 字体（Noto Sans CJK SC）行高比基础字体大（16px 时 24 vs 19），而 Lua 按 `Size` 行高布局；旧补丁把整串字体换成 CJK，导致文本纹理高 24px 却按 19px 排布 | 已修复：`DrawStringCmd` 按基础拉丁字体的高度建纹理，CJK 字形按基线差上移避免裁剪。重编译：在前端源码目录跑最新版 `fix_patched_source.py` → `ninja -C build` → 复制新二进制到 `runtime/pobfrontend`。也可设 `POB_CJK_FONT="WenQuanYi Micro Hei"`（其度量与 Liberation Sans 一致）缓解 |
| `module 'lcurl.safe' not found` | `lcurl.so` 缺失/ABI 不匹配；实际无需 `lcurl/` 目录（`luaopen_lcurl_safe` 直接导出子模块） | 确认 `runtime/lcurl.so` 存在，且与 LuaJIT 同 ABI；可用 `nm -D lcurl.so \| grep luaopen_lcurl_safe` 核验 |
| `attempt to index nil 'utf8'` | `lua-utf8.so` 没加载 | 确认运行根目录有 `lua-utf8.so` |
| 补丁 FAIL "找不到锚点" | 上游代码变动 | 贴回 FAIL 信息，我更新补丁脚本 |
| 编译报 `'class POBWindow' has no member named 'setAttribute'` | UOS 上的 `patch_frontend_qt5.py` 还是旧版，给 `QOpenGLWindow`（Qt5 `QWindow`）加了 `QWidget` 专属的 `WA_InputMethodEnabled` | **先确认脚本已同步到 UOS**（见下方"就地修复脚本"）。最省事：在已打补丁的源码目录跑 `fix_patched_source.py` 再 `ninja -C build`；或还原 `*.orig` 用新脚本重跑 `04` |
| `End-of-central-directory signature not found` / `unzip: cannot find zipfile directory` | `runtime-src.zip` 下载到损坏文件（国内访问 GitHub 附件常见） | 无害，可忽略：只跳过可选的 lzip.so，不影响启动/分享码/中文。修正后的 `02` 已自动校验并丢弃 |

---

## 附录 A：Qt5（master）与 Qt6 分支的差异

你的 UOS 20 走的是 **Qt5 / master 分支**，它与 qt6 分支的关键差异（都已在本工具包处理）：

| 差异点 | master（Qt5，默认） | qt6（可选覆盖） |
|---|---|---|
| 源码布局 | 根目录 `main.cpp` + `pobwindow.hpp`（单文件） | `src/` 子目录、多文件 |
| 补丁脚本 | `patch_frontend_qt5.py`（已按真实源码试跑验证） | `patch_frontend.py` |
| 字体表 | 原只认 3 种，补丁扩到 7 种（FONTIN 系列） | 原本就支持 8 种 |
| 构建 | meson + `dependency('qt5', modules:['Gui'])` | meson + Qt6 modules |
| 维护状态 | 最后提交 2021-02-28，较旧但稳定 | 较新 |

**想升级到 Qt6**（非必需）：先装 Qt6 开发库，再
`POBFRONTEND_BRANCH=qt6 ./02_fetch_sources.sh` 重新克隆前端，`04` 会自动切到 `patch_frontend.py`。
UOS 20 软件源通常没有 Qt6，需要从 Qt 官网离线包安装——收益有限，不建议为它折腾。

## 附录 B：为什么不用你原来的中文字体包

你的 TGA 中文图集和 `r_font.cpp` Unicode 补丁是给 Windows 版 `SimpleGraphic.dll` 用的。
Qt 前端用系统字体渲染文本，不读 TGA 图集——所以中文显示靠 UOS 自带字体，路径更短。
代价是界面字体观感与 Windows 版略有不同（可通过替换系统字体或调 `fontFudge` 改善）。

---

## 附录 C：能力边界

本工作区是 Windows，无法编译/验证 Linux 程序。脚本按上游源码与 Arch AUR 的
`PKGBUILD` 编写。**首次执行请逐段观察输出**；任何 FAIL 把那一段贴回，我按你的实际
UOS 环境迭代修正。真正需要"手"的部分只有编译和真机输入法验证。
