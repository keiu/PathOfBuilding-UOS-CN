# Path of Building CN — UOS / Linux 原生版

Path of Building 简中汉化版的 **UOS / Linux 原生运行版本**。本仓库包含完整汉化源码、原生 Qt 前端、可运行整包，以及移植与汉化工具链。

> Windows 汉化版请见姊妹仓库：[keiu/PathOfBuildingCN](https://github.com/keiu/PathOfBuildingCN)。本仓库只包含 UOS / Linux 相关内容，不含 Windows 引擎二进制（`.dll` / `SimpleGraphic.exe` / TGA 字库）。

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

## 许可

本项目遵循 Path of Building 上游的 GPL 许可，详见 [LICENSE.md](LICENSE.md)。
