# UOS 原生部署工具包（配套 docs/路线C-UOS落地操作手册.md）

本目录/scripts 在 **x86_64 统信 UOS** 上运行（不要在本机 Windows 运行）。
目标：用开源 `pobfrontend` 作原生 Qt 外壳，加载本仓库 `src/` 的全部汉化 Lua。

## 用法

在 UOS 上打开终端，进入本目录后按顺序：

```bash
chmod +x *.sh
./00_env_check.sh          # 只探测，不改动系统，先看输出
sudo ./01_install_deps.sh  # 装依赖（需要开发者模式 + 联网）
./02_fetch_sources.sh      # 下载 pobfrontend / Lua-cURL / runtime-src 等
./03_build_modules.sh      # 编译 lcurl.so / lzip.so / lua-utf8.so
./04_build_frontend.sh     # 打补丁 + 编译 pobfrontend
./05_assemble_run.sh       # 组装运行目录并启动
sudo ./06_make_deb.sh      # 可选：打包 .deb
```

每一步都有明确的 "OK / FAIL" 输出。任一步 FAIL 就停下来排查，不要继续。

## 目录内容

- `00_env_check.sh` — 探测架构、Qt 版本、LuaJIT、开发者模式、磁盘空间
- `01_install_deps.sh` — apt 安装依赖（含 Qt6 缺失时的降级建议）
- `02_fetch_sources.sh` — git clone + 下载 runtime-src.zip，校验文件
- `03_build_modules.sh` — 针对 LuaJIT 编译三个 .so
- `04_build_frontend.sh` — 调用 `patches/apply_patches.sh` 打补丁，meson 编译
- `05_assemble_run.sh` — 组装 `<RUN_DIR>` 并启动验证
- `06_make_deb.sh` — 生成 .deb（旧版，依赖声明仍为 Qt6；发布请用 `package_runtime.sh`）
- `package_runtime.sh` — 从本仓库直接生成仅含运行时的 `portable.tar.gz` + `.deb`，GitHub Actions 自动构建也调用它
- `patches/` — IME 中文输入、CJK 字体、缺失 API 的补丁
- `config.sh` — 所有路径/版本变量集中在这里，**先按你的实际环境改**

## 重要前提

1. 这些脚本针对 `pobfrontend` 的 **qt6 分支**（最后更新 2025-10）。若上游代码变动导致补丁
   打不上，`apply_patches.sh` 会报 FAIL 并保存 `.orig` 备份，按手册第 6 节手工处理。
2. 本工作区（Windows）无法编译/验证 Linux 程序，脚本按上游源码与 AUR PKGBUILD 编写，
   **首次运行请在 UOS 上逐段观察输出**，有问题把 FAIL 那一段贴回即可迭代。
3. 依赖的中文字体走 UOS 系统字体，不需要你原来的 TGA 中文图集。
