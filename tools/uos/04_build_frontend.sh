#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/config.sh"

echo "========== 打补丁 + 编译 pobfrontend =========="
cd "$UOS_WORK_DIR/pobfrontend"

echo
log "--- 步骤 1: 识别源码结构（master/Qt5 与 qt6 分支布局不同）---"
branch="$(git branch --show-current 2>/dev/null || echo unknown)"
log "当前前端分支: $branch"
if [ -f main.cpp ] && [ -f pobwindow.hpp ] && [ ! -d src ]; then
  ok "master(Qt5) 结构：根目录 main.cpp + pobwindow.hpp"
  PATCH_SCRIPT="$UOS_TOOLS_DIR/patches/patch_frontend_qt5.py"
elif [ -d src ] && [ -f src/main.cpp ]; then
  ok "qt6 结构：src/ 子目录"
  PATCH_SCRIPT="$UOS_TOOLS_DIR/patches/patch_frontend.py"
else
  die "无法识别前端源码结构；请确认克隆分支与 config.sh 的 POBFRONTEND_BRANCH 一致"
fi

echo
log "--- 步骤 2: 应用汉化补丁 ($(basename "$PATCH_SCRIPT")) ---"
python3 "$PATCH_SCRIPT" "$UOS_WORK_DIR/pobfrontend" \
  || die "补丁应用失败：把上面的 FAIL 信息贴回，不要继续编译"

echo
log "--- 步骤 3: meson 配置 ---"
rm -rf build
meson setup build -Dbuildtype=release \
  || die "meson setup 失败（通常是 Qt5/LuaJIT/OpenGL 依赖没装全，回到 01_install_deps.sh）"

echo
log "--- 步骤 4: ninja 编译 ---"
ninja -C build || die "编译失败：把报错贴回（常见：Qt 模块缺失 / 补丁锚点与上游不符）"

[ -x build/pobfrontend ] || die "未生成 build/pobfrontend"
ok "pobfrontend 编译成功: $(pwd)/build/pobfrontend"

echo
ok "继续 ./05_assemble_run.sh"
