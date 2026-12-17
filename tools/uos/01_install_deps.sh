#!/usr/bin/env bash
set -u
source "$(dirname "$0")/config.sh"

echo "========== 安装依赖 =========="
[ "$(id -u)" -eq 0 ] || die "请用 sudo 运行: sudo ./01_install_deps.sh"

log "apt update"
apt-get update -y || die "apt update 失败：检查软件源/开发者模式/网络"

log "安装基础编译工具与库"
# UOS 20 Professional 实测：Qt6 软件源无包，直接按 Qt5 路线安装。
# master 分支 meson.build 需要 dependency('qt5', modules:['Gui']) + luajit。
DEPS="build-essential gcc g++ make cmake meson ninja-build pkg-config git unzip rsync \
      python3 curl zlib1g-dev libgl1-mesa-dev libcurl4-openssl-dev \
      libluajit-5.1-dev libreadline-dev \
      qtbase5-dev qtbase5-dev-tools libqt5opengl5-dev qttools5-dev-tools \
      fontconfig fonts-noto-cjk fonts-liberation ttf-bitstream-vera"
apt-get install -y $DEPS || warn "部分包安装失败，继续（后面按实际缺失再补）"

echo
log "校验 Qt5 开发库（master 分支必需）"
if pkg-config --exists Qt5Core && pkg-config --exists Qt5Gui; then
  ok "Qt5Core $(pkg-config --modversion Qt5Core) / Qt5Gui ready -> 使用 master 分支"
else
  warn "Qt5 开发库不完整，尝试补装"
  apt-get install -y qtbase5-dev qtbase5-dev-tools libqt5opengl5-dev || true
  pkg-config --exists Qt5Core && pkg-config --exists Qt5Gui \
    || die "Qt5 仍不可用：检查开发者模式与软件源（apt-cache policy qtbase5-dev）"
fi
# 若你手动装了 Qt6，这里只做提示，不切换分支（分支由 config.sh 的 POBFRONTEND_BRANCH 决定）
pkg-config --exists Qt6Core && log "检测到 Qt6 $(pkg-config --modversion Qt6Core)（当前仍按 config.sh 分支构建）" || true

echo
log "校验关键依赖"
pkg-config --exists luajit && ok "luajit OK" || die "luajit 仍不可用"
pkg-config --exists gl    && ok "gl OK"    || die "gl 仍不可用"
pkg-config --exists zlib  && ok "zlib OK"  || die "zlib 仍不可用"

if pkg-config --exists Qt5Core; then
  ok "Qt5Core $(pkg-config --modversion Qt5Core)"
elif pkg-config --exists Qt6Core; then
  ok "Qt6Core $(pkg-config --modversion Qt6Core)"
else
  die "Qt 开发库不可用"
fi

echo
ok "依赖安装完成。继续 ./02_fetch_sources.sh"
