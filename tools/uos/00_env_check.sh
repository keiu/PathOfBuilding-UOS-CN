#!/usr/bin/env bash
set -u
source "$(dirname "$0")/config.sh"

echo "========== UOS 环境探测（只读，不改动系统） =========="
log "时间: $(date)"
log "用户: $(id -un)  家目录: $HOME"

echo
log "--- 架构 / 系统 ---"
uname -a
[ "$(uname -m)" = "x86_64" ] && ok "架构 x86_64 符合预期" || warn "架构非 x86_64，本方案未针对此架构验证"
if [ -f /etc/os-version ]; then cat /etc/os-version 2>/dev/null; fi
cat /etc/os-release 2>/dev/null | head -8

echo
log "--- 开发者模式 / sudo ---"
if sudo -n true 2>/dev/null; then ok "sudo 免密可用"; else warn "sudo 需要密码，装依赖时会提示"; fi
grep -rh '^deb-src' /etc/apt/sources.list /etc/apt/sources.list.d/ 2>/dev/null | head -5 \
  && ok "deb-src 源存在" || warn "未找到 deb-src 源（部分依赖需要源码编译，可跳过 apt 源）"

echo
log "--- 编译工具 ---"
for t in gcc g++ make cmake meson ninja pkg-config git unzip rsync python3 curl; do
  if command -v "$t" >/dev/null 2>&1; then ok "$t -> $(command -v $t)"; else warn "$t 未安装"; fi
done

echo
log "--- Qt（决定用哪个前端分支）---"
if pkg-config --exists Qt6Core 2>/dev/null; then
  ok "Qt6 可用: $(pkg-config --modversion Qt6Core)"
  echo "   结论: 用 qt6 分支（默认），依赖包 qt6-base-dev"
else
  warn "Qt6 不可用"
fi
if pkg-config --exists Qt5Core 2>/dev/null; then
  ok "Qt5 可用: $(pkg-config --modversion Qt5Core)"
  echo "   结论: 若 Qt6 始终装不上，可改 config.sh 的 POBFRONTEND_BRANCH=master"
else
  warn "Qt5 未安装"
fi

echo
log "--- LuaJIT / Lua ---"
if pkg-config --exists luajit 2>/dev/null; then
  ok "LuaJIT 可用: $(pkg-config --modversion luajit)"
  echo "   includedir: $(pkg-config luajit --variable=includedir 2>/dev/null)"
  echo "   libdir:     $(pkg-config luajit --variable=libdir 2>/dev/null)"
else
  warn "LuaJIT 未安装（01_install_deps.sh 会装 libluajit-5.1-dev）"
fi

echo
log "--- OpenGL / zlib / curl 开发库 ---"
for p in gl zlib libcurl; do
  if pkg-config --exists "$p" 2>/dev/null; then ok "$p -> $(pkg-config --modversion $p)"; else warn "$p 未找到"; fi
done

echo
log "--- 中文字体 ---"
if command -v fc-list >/dev/null 2>&1; then
  fc-list :lang=zh family 2>/dev/null | sort -u | head -10
  fc-match "$CJK_FONT" 2>/dev/null || true
else
  warn "fontconfig 未安装；装 fonts-noto-cjk 后可查中文字体"
fi

echo
log "--- 磁盘空间 ---"
df -h "$HOME" | tail -1

echo
log "--- 汉化版仓库路径 ---"
if [ -d "$POB_SRC_ROOT/src" ]; then
  ok "找到汉化版 src/: $POB_SRC_ROOT/src"
  find "$POB_SRC_ROOT/src/Modules/I18n" -name '*.lua' 2>/dev/null | wc -l | xargs echo "   I18n 词典 lua 文件数:"
else
  warn "未找到 $POB_SRC_ROOT/src —— 请把整个仓库拷到 UOS 并修改 config.sh 的 POB_SRC_ROOT"
fi

echo
ok "探测完成。把全部输出贴回对话，我据此确认后续命令。"
