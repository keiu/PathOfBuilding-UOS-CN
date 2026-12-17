# Path of Building CN — UOS / Linux 原生版

Path of Building 简中汉化版的 **UOS / Linux 原生运行版本**。本仓库包含完整汉化源码、原生 Qt 前端、可运行整包，以及移植与汉化工具链。

> Windows 汉化版请见姊妹仓库：[keiu/PathOfBuildingCN](https://github.com/keiu/PathOfBuildingCN)。本仓库只包含 UOS / Linux 相关内容，不含 Windows 引擎二进制（`.dll` / `SimpleGraphic.exe` / TGA 字库）。

## 文档

- [使用说明.md](使用说明.md) — 面向使用者：如何运行、输入中文、导入/分享构筑、常见问题。
- [开发说明.md](开发说明.md) — 面向开发者：目录结构、构建流程、补丁机制、汉化流水线与协作约定。
- [致谢与来源](#致谢与来源) — 本项目所基于的开源项目与数据源。

## 下载可运行版（推荐给使用者）

无需克隆仓库或编译，直接到 [Releases](https://github.com/keiu/PathOfBuilding-UOS-CN/releases) 下载对应版本（如 `2.69.1`）的发布文件：

- `PathOfBuilding-UOS-<版本号>-portable.tar.gz` / `.zip`：解压即得 `PathOfBuilding-UOS/` 文件夹（等同于本机 `~/PathOfBuilding-UOS`），双击 `Path Of Building CN.desktop` 或执行 `./run.sh` 即可运行。
- `pathofbuilding-cn-uos_<版本号>_amd64.deb`：UOS / Debian 安装包，`sudo dpkg -i ...`，之后从应用菜单启动。
- `SHA256SUMS`：下载后可用 `sha256sum -c SHA256SUMS` 校验完整性。

下载包是**可直接运行的整包**：`src/`（PoB 程序本体）、`runtime/`（前端二进制与依赖）、启动器、使用说明、版本号文件；**不含** `tools/`、`docs/`、`.git/` 等开发资产。文件夹可任意移动或拷给别人，启动器位置无关。

自动构建：push 到 `main` 或手动触发时，GitHub Actions 构建并上传 Artifacts（保留 90 天）；推送任意 tag（如 `2.69.1` 或 `v2.69.1`）时自动在对应 Release 附带可运行整包。详见 [开发说明.md 第 9 节](开发说明.md#9-github-actions-自动构建)。

## 它是什么

上游 PoB 使用 Windows 专用的 SimpleGraphic 引擎。本项目采用二次开发 `pobfrontend`（Qt5）的方式，在 UOS 20 / Linux 上原生运行 PoB 简中汉化版，复用 `src/` 下全套汉化 Lua 逻辑，中文显示走系统 CJK 字体而非 Windows 版 TGA 字库。

## 目录结构

```
.
├── src/                        # 完整汉化 Lua 源码 + 数据 + 天赋树资源
├── runtime/                    # Linux 运行库（pobfrontend、lcurl.so、lua-utf8.so 等）
├── run.sh                      # 终端启动脚本
├── Path Of Building CN.desktop # 双击启动器（位置无关，可随文件夹整体移动/共享）
├── tools/
│   ├── uos/                    # UOS 移植脚本、Qt5/Qt6 补丁、增量修复器、组装脚本
│   ├── *.py                    # 简中汉化工具链（词典生成/校对/同步等）
│   └── data/                   # 汉化数据（JSON）
└── docs/
    ├── 简中汉化说明.md
    ├── 路线B-引擎编译汉化.md
    ├── 路线C-UOS原生Qt前端方案.md
    └── 路线C-UOS落地操作手册.md  # UOS 真机部署、排障、分享说明
```

## 直接运行（UOS / Linux）

```bash
chmod +x run.sh
./run.sh
# 或在文件管理器中双击 "Path Of Building CN.desktop"（首次需选择“信任并运行”）
```

运行依赖：
- Qt5 运行库（`libQt5Core` / `libQt5Gui` / `libQt5Widgets`）
- LuaJIT 运行库
- 系统中文字体（默认探测 `Noto Sans CJK SC`，可用环境变量 `POB_CJK_FONT` 指定）

把整个文件夹复制/共享给别人后，`.desktop` 启动器仍能正确定位并运行（基于字段码 `%k` 自定位，不写死安装路径）。详见 `docs/路线C-UOS落地操作手册.md`。

## 从源码构建

`tools/uos/` 下有 00～06 分阶段脚本（环境检查、装依赖、取源码、编模块、编前端、组装运行目录、打包 deb）。详细步骤与排障见 `docs/路线C-UOS落地操作手册.md`。

注意：上游 PoB 2.69.x 的少数 Lua 文件使用了 Windows 版 LuaJIT 扩展语法（`?.` 安全导航、`..=`、`+=`），系统 LuaJIT 不支持。`tools/uos/fix_lua_syntax.py` 会在组装时自动归一化为标准 Lua 5.1。

## 汉化工具链

`tools/zh_pipeline.py` 是汉化校验/应用总入口（`--check` / `--apply` / `--report`）；`tools/zh_apply_corrections.py` 汇总人工修正。术语与译文来源优先级：官方天赋树 > poedb > 本地 CSV。

## 致谢与来源

本项目站在以下开源项目与数据社区的肩膀上，谨此致谢：

| 项目 / 数据源 | 用途 | 链接 |
|---|---|---|
| **Path of Building Community** | 上游 PoB 本体、`src/` Lua 逻辑与数据，本项目为其简中汉化与移植 | https://github.com/PathOfBuildingCommunity/PathOfBuilding |
| **ernstp/pobfrontend** | 原生 Qt 前端，本项目的 Linux 运行外壳基于其 **二次开发**（Qt5 分支，并针对中文输入、字体度量、新版 API、CJK 渲染等做了大量改造） | https://github.com/ernstp/pobfrontend |
| **LuaJIT** | 脚本运行时 | https://luajit.org |
| **Lua-cURLv3** | 网络/交易 API 支持（`lcurl.so`） | https://github.com/Lua-cURL/Lua-cURLv3 |
| **lua-utf8** | UTF-8 字符串支持（`lua-utf8.so`） | https://github.com/starwing/luautf8 |
| **Qt5** | GUI 与文本渲染框架 | https://www.qt.io |
| **腾讯国服官方天赋树** | 天赋节点与术语的官方中文译名来源 | https://poe.game.qq.com/fullscreen-passive-skill-tree/ |
| **poedb** | 词缀、传奇物品中英对照数据校对来源 | https://poedb.tw |
| **Arch Linux AUR `path-of-building-community-git`** | `pobfrontend` + LuaJIT 原生构建与打包思路参考 | https://aur.archlinux.org/packages/path-of-building-community-git |

`pobfrontend` 采用其上游许可证；Path of Building 与本项目源码遵循 GPL，见 [LICENSE.md](LICENSE.md)。本仓库的二次开发内容包括中文输入法支持、CJK 字体度量归一化、`l_PCall` 错误处理修复、`package.path` 修正、系统 LuaJIT 语法归一化等，具体补丁见 `tools/uos/patches/`。

## 许可

本项目遵循 Path of Building 上游的 GPL 许可，详见 [LICENSE.md](LICENSE.md)。
