#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/config.sh"

echo "========== 下载第三方源码 =========="
mkdir -p "$UOS_WORK_DIR"
cd "$UOS_WORK_DIR"

if [ ! -d pobfrontend/.git ]; then
  log "clone pobfrontend ($POBFRONTEND_BRANCH)"
  git clone --depth 1 --branch "$POBFRONTEND_BRANCH" "$POBFRONTEND_REPO" pobfrontend
else
  ok "pobfrontend 已存在，跳过"
fi

if [ ! -d Lua-cURLv3/.git ]; then
  log "clone Lua-cURLv3"
  git clone --depth 1 "$LCURL_REPO" Lua-cURLv3
else
  ok "Lua-cURLv3 已存在，跳过"
fi

if [ ! -d luautf8/.git ]; then
  log "clone luautf8"
  git clone --depth 1 "$LUAUTF8_REPO" luautf8
else
  ok "luautf8 已存在，跳过"
fi

# runtime-src.zip 只含可选的 lzip 源码（用于自动更新解压 zip 包），
# 与分享码无关（分享码用前端原生 Deflate/Inflate）。
# 原 GitHub /files/ 附件链接已不可靠（国内常返回损坏的 0 字节文件），
# 工具包自带 vendor/PathOfBuilding-runtime-src.zip（内含官方 SimpleGraphic 仓库的
# LZip/lzip.cpp，天然跨平台），优先使用本地副本；仅当本地副本缺失才尝试联网下载。
log "准备 PathOfBuilding-runtime-src.zip（仅用于可选的 lzip）"
LOCAL_ZIP="$UOS_TOOLS_DIR/vendor/PathOfBuilding-runtime-src.zip"
if [ -f "$LOCAL_ZIP" ] && unzip -tq "$LOCAL_ZIP" >/dev/null 2>&1; then
  cp -f "$LOCAL_ZIP" PathOfBuilding-runtime-src.zip
  ok "使用工具包自带的 lzip 源码（$(stat -c%s "$LOCAL_ZIP" 2>/dev/null || echo '?') 字节）"
elif [ ! -f PathOfBuilding-runtime-src.zip ] || ! unzip -tq PathOfBuilding-runtime-src.zip >/dev/null 2>&1; then
  warn "本地副本不可用，尝试联网下载"
  rm -f PathOfBuilding-runtime-src.zip
  curl -fL --connect-timeout 20 --max-time 240 --retry 2 \
       -o PathOfBuilding-runtime-src.zip.tmp "$RUNTIME_SRC_URL" \
    || { rm -f PathOfBuilding-runtime-src.zip.tmp; warn "下载失败/超时；lzip 将跳过（不影响运行）"; }
  [ -f PathOfBuilding-runtime-src.zip.tmp ] && mv PathOfBuilding-runtime-src.zip.tmp PathOfBuilding-runtime-src.zip
fi
if [ -f PathOfBuilding-runtime-src.zip ] && unzip -tq PathOfBuilding-runtime-src.zip >/dev/null 2>&1; then
  [ -d PathOfBuilding-runtime-src ] || mkdir -p PathOfBuilding-runtime-src
  unzip -oq PathOfBuilding-runtime-src.zip -d PathOfBuilding-runtime-src \
    && ok "runtime-src 解压成功" \
    || warn "解压异常，lzip 将跳过"
else
  warn "无有效 runtime-src zip；lzip 将跳过（只影响自动更新，不影响启动/分享码/中文）"
fi

echo
log "源码树概览"
ls -d "$UOS_WORK_DIR"/*/ 2>/dev/null || true
echo
ok "源码准备完成。继续 ./03_build_modules.sh"
