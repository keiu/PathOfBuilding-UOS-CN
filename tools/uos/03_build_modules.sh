#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/config.sh"

echo "========== 编译 Lua C 模块 =========="
cd "$UOS_WORK_DIR"

LUA_INC="$(pkg-config luajit --variable=includedir)"
LUA_LIBDIR="$(pkg-config luajit --variable=libdir)"
LUA_LIBNAME="$(pkg-config luajit --variable=libname)"
log "LuaJIT include=$LUA_INC libdir=$LUA_LIBDIR libname=$LUA_LIBNAME"

# ---- 1. lua-utf8.so ----
log "编译 lua-utf8.so（汉化版 EditControl/Common 需要）"
mkdir -p "$UOS_WORK_DIR/modules"
if [ -f "$UOS_WORK_DIR/modules/lua-utf8.so" ]; then
  ok "lua-utf8.so 已存在"
else
  UTF8SRC=$(find "$UOS_WORK_DIR/luautf8" -name 'lutf8lib.c' | head -1)
  [ -n "$UTF8SRC" ] || die "找不到 lutf8lib.c"
  gcc -O2 -fPIC -shared \
      -I"$LUA_INC" \
      -o "$UOS_WORK_DIR/modules/lua-utf8.so" \
      "$UTF8SRC" \
      -L"$LUA_LIBDIR" -l"$LUA_LIBNAME" || die "lua-utf8 编译失败"
  ok "lua-utf8.so OK"
fi

# ---- 2. lcurl.so ----
log "编译 lcurl.so + lcurl.safe（网络/API 拉取需要）"
if [ -f "$UOS_WORK_DIR/modules/lcurl.so" ]; then
  ok "lcurl.so 已存在"
else
  cd "$UOS_WORK_DIR/Lua-cURLv3"
  make clean >/dev/null 2>&1 || true
  make LUA_IMPL=luajit || die "lcurl 编译失败（尝试 apt install libcurl4-openssl-dev）"
  LCURL_SO=$(find . -name 'lcurl.so' | head -1)
  [ -n "$LCURL_SO" ] || die "make 未产出 lcurl.so"
  cp "$LCURL_SO" "$UOS_WORK_DIR/modules/lcurl.so"
  # lcurl.safe 是纯 Lua 子模块，必须连同 lcurl/ 目录一起放
  if [ -d lcurl ]; then cp -r lcurl "$UOS_WORK_DIR/modules/"; fi
  ok "lcurl.so + lcurl/ 目录 OK"
  cd "$UOS_WORK_DIR"
fi

# ---- 3. lzip.so（可选）----
# 重要澄清：分享码的 Deflate/Inflate 是前端原生 API（master main.cpp 已实现），
# 不依赖 lzip.so。lzip.so 仅被 UpdateCheck.lua 用于解压自动更新包，
# 而 UpdateCheck 只在首次运行(first.run)时加载——缺失不影响启动和分享码。
log "检查 lzip.so（可选：仅自动更新解压 zip 包需要）"
if [ -f "$UOS_WORK_DIR/modules/lzip.so" ]; then
  ok "lzip.so 已存在"
else
  LZIP_CPP=$(find "$UOS_WORK_DIR/PathOfBuilding-runtime-src" -name 'lzip.cpp' | head -1)
  if [ -z "$LZIP_CPP" ]; then
    warn "未找到 lzip.cpp：跳过 lzip.so（只影响自动更新解压 zip 包，不影响启动/分享码/中文）"
  else
    LZIP_DIR="$(dirname "$LZIP_CPP")"
    # 工具包自带的 lzip.cpp 来自官方 SimpleGraphic 仓库，已是跨平台版
    # （自带 LZIP_EXPORT 宏 + #include "zlib.h"），无需打 AUR 旧补丁。
    # 仅当检测到旧版锚点（#include <io.h> 或 _lib/zlib.h）时才打补丁。
    if grep -qE '#include <io\.h>|#include "_lib[/\\]zlib\.h"' "$LZIP_CPP"; then
      if [ -f "$UOS_TOOLS_DIR/patches/lzip-linux.patch" ]; then
        (cd "$LZIP_DIR" && patch -N -p1 < "$UOS_TOOLS_DIR/patches/lzip-linux.patch" \
          && ok "旧版 lzip：AUR Linux 补丁已应用") || warn "补丁可能已应用过，继续"
      fi
    else
      ok "lzip.cpp 已是跨平台版（官方 SimpleGraphic 源码），无需打补丁"
    fi
    g++ -W -Wall -fPIC -shared \
        -I"$LUA_INC" \
        -o "$UOS_WORK_DIR/modules/lzip.so" \
        "$LZIP_CPP" \
        -L"$LUA_LIBDIR" -l"$LUA_LIBNAME" -lz || die "lzip 编译失败"
    ok "lzip.so OK"
  fi
fi

echo
log "产物清单"
ls -la "$UOS_WORK_DIR/modules"
echo
# 冒烟测试：让 luajit 加载这些模块
log "用 luajit 冒烟测试模块加载"
if command -v luajit >/dev/null 2>&1; then
  cd "$UOS_WORK_DIR/modules"
  luajit -e "package.cpath='./?.so;'..package.cpath; assert(require('lua-utf8')); print('lua-utf8 require OK')" || warn "lua-utf8 加载失败"
  luajit -e "package.cpath='./?.so;'..package.cpath; local ok,er=pcall(require,'lcurl.safe'); print(ok and 'lcurl.safe require OK' or ('lcurl.safe FAIL: '..tostring(er)))" || true
else
  warn "luajit 命令不在 PATH（只需库，不必需命令行；可用 /usr/bin/luajit* 验证）"
fi

echo
ok "模块编译完成。继续 ./04_build_frontend.sh"
