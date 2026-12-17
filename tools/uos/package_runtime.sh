#!/usr/bin/env bash
# 生成「可运行整包」发布物：解压即用 tar.gz + zip + .deb 安装包。
# 解压后得到一个 PathOfBuilding-UOS/ 文件夹（等同于本机的 ~/PathOfBuilding-UOS），
# 内含 src/（PoB 程序本体）、runtime/（前端二进制与依赖）、run.sh、桌面启动器、使用说明。
# 不包含 tools/、docs/、开发说明、.git 等开发资产。
#
# 用法：
#   bash tools/uos/package_runtime.sh
#   VERSION=2.69.1 bash tools/uos/package_runtime.sh
#   DIST=/path/out bash tools/uos/package_runtime.sh
#
# 输出：dist/*.tar.gz、dist/*.zip、dist/*.deb、dist/SHA256SUMS
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DIST="${DIST:-$ROOT/dist}"
VERSION="${VERSION:-2.69.1}"
PKG_NAME="pathofbuilding-cn-uos"
ARCH="amd64"
APP_DIR="PathOfBuilding-UOS"

log() { printf '[package] %s\n' "$*"; }
die() { printf '[package] ERROR: %s\n' "$*" >&2; exit 1; }

command -v tar >/dev/null 2>&1 || die "缺少 tar"
command -v gzip >/dev/null 2>&1 || die "缺少 gzip"
command -v zip >/dev/null 2>&1 || die "缺少 zip（UOS: sudo apt install zip）"
command -v dpkg-deb >/dev/null 2>&1 || die "缺少 dpkg-deb（Debian/UOS 上执行，或安装 dpkg-dev）"
[ -d "$ROOT/runtime" ] || die "仓库中缺少 runtime/，请先完成 UOS 部署并把可运行文件提交入库"
[ -d "$ROOT/src" ] || die "仓库中缺少 src/"

# 不自动递归删除已有 DIST（避免误删用户数据，也便于在受限环境运行）。
# CI 中 dist/ 每次都是新目录；本地重复构建请指定新的 DIST 或先自行清理。
[ -e "$DIST" ] && die "输出目录已存在：$DIST（请先自行清理或改用 DIST=/新路径）"
mkdir -p "$DIST/stage/$APP_DIR" "$DIST/tmp"
# dpkg-deb 会在 TMPDIR 下生成 data.tar 中间文件；本机 /tmp 可能是 10M tmpfs，
# 显式指向输出目录可避免「设备上没有空间」。
export TMPDIR="$DIST/tmp"

# ---------------------------------------------------------------------------
# 1) 只复制可运行整包需要的内容（与 ~/PathOfBuilding-UOS 一致）
#    src/ 虽是 Lua 脚本与数据，但它是 PoB 的程序本体（Launch.lua 等），
#    因此属于运行时资产；tools/ 与 docs/ 才是这里要排除的开发源码与文档。
# ---------------------------------------------------------------------------
log "复制可运行整包（src/ + runtime/ + 启动器）"
cp -a "$ROOT/runtime" "$DIST/stage/$APP_DIR/"
cp -a "$ROOT/src" "$DIST/stage/$APP_DIR/"
for f in run.sh "Path Of Building CN.desktop" 使用说明.md; do
  [ -e "$ROOT/$f" ] || die "缺少必要文件：$f"
  cp -a "$ROOT/$f" "$DIST/stage/$APP_DIR/"
done

# 个人数据与开发残留不应随发布包分发
log "剔除个人数据与开发残留"
rm -rf "$DIST/stage/$APP_DIR/src/Builds" \
       "$DIST/stage/$APP_DIR/src/Settings.xml" \
       "$DIST/stage/$APP_DIR/src/Screenshots" \
       "$DIST/stage/$APP_DIR/src/imgui.ini"
find "$DIST/stage" -type d -name '__pycache__' -prune -exec rm -rf {} + 2>/dev/null || true
find "$DIST/stage" -type f \( -name '*.pyc' -o -name '*.log' -o -name '*.orig' -o -name '*.rej' \) -delete 2>/dev/null || true

# 写入版本号文件，便于用户核对下载的是哪个版本
printf '%s\n' "$VERSION" > "$DIST/stage/$APP_DIR/版本.txt"

# 把版本号注入 Launch.lua 的内置常量：UOS 独立版没有 manifest.xml，
# 程序靠该常量在左下角「关于」显示版本，避免出现 "Version: ?"。
log "注入内置版本号 $VERSION -> Launch.lua"
sed -i "s/local APP_VERSION = \"[^\"]*\"/local APP_VERSION = \"$VERSION\"/" \
  "$DIST/stage/$APP_DIR/src/Launch.lua"
grep -q "local APP_VERSION = \"$VERSION\"" "$DIST/stage/$APP_DIR/src/Launch.lua" \
  || die "版本号注入失败：src/Launch.lua 中没有 APP_VERSION 常量"

# ---------------------------------------------------------------------------
# 2) 完整性校验：发布包必须能独立启动
# ---------------------------------------------------------------------------
STAGE="$DIST/stage/$APP_DIR"
[ -x "$STAGE/runtime/pobfrontend" ] || die "runtime/pobfrontend 不存在或不可执行"
[ -f "$STAGE/src/Launch.lua" ] || die "src/Launch.lua 不存在"
[ -f "$STAGE/run.sh" ] || die "run.sh 不存在"
for f in lcurl.so lua-utf8.so; do
  [ -e "$STAGE/runtime/$f" ] || die "runtime/$f 不存在，PoB 将无法正常联网/处理 UTF-8"
done
# src 下指向 runtime 的相对软链必须在解压后仍有效
broken=0
while IFS= read -r link; do
  target="$(readlink "$link")"
  case "$target" in
    ../*) [ -e "$(dirname "$link")/$target" ] || { log "失效软链：$link -> $target"; broken=1; } ;;
  esac
done < <(find "$STAGE/src" -maxdepth 1 -type l)
[ "$broken" -eq 0 ] || die "src/ 中存在指向 runtime/ 的失效软链"

# ---------------------------------------------------------------------------
# 3) 解压即用包（顶层保留一个文件夹，避免解压后散落当前目录）
# ---------------------------------------------------------------------------
TARBALL="$DIST/PathOfBuilding-UOS-${VERSION}-portable.tar.gz"
log "生成 tar.gz 整包：$TARBALL"
tar -I 'gzip -1' -cf "$TARBALL" -C "$DIST/stage" "$APP_DIR"

ZIPFILE="$DIST/PathOfBuilding-UOS-${VERSION}-portable.zip"
log "生成 zip 整包：$ZIPFILE"
(cd "$DIST/stage" && zip -q -1 -r "$ZIPFILE" "$APP_DIR")

# ---------------------------------------------------------------------------
# 4) .deb 安装包（安装到 /opt，自动注册 /usr/bin 启动器与桌面入口）
# ---------------------------------------------------------------------------
DEBROOT="$DIST/deb/$PKG_NAME"
mkdir -p "$DEBROOT/DEBIAN" "$DEBROOT/opt/$APP_DIR" \
         "$DEBROOT/usr/bin" "$DEBROOT/usr/share/applications"
cp -a "$STAGE/." "$DEBROOT/opt/$APP_DIR/"

cat > "$DEBROOT/DEBIAN/control" <<EOF
Package: $PKG_NAME
Version: $VERSION
Section: games
Priority: optional
Architecture: $ARCH
Depends: libqt5core5a, libqt5gui5, libqt5widgets5, libgl1, zlib1g, libcurl4, libluajit-5.1-2, fonts-noto-cjk
Maintainer: keiu <keiu@users.noreply.github.com>
Homepage: https://github.com/keiu/PathOfBuilding-UOS-CN
Description: Path of Building CN (UOS/Linux native Qt runtime)
 Offline build planner for Path of Exile with Simplified Chinese UI.
 Native Qt frontend; no Wine or Windows runtime required.
EOF

cat > "$DEBROOT/usr/bin/pathofbuilding-cn" <<EOF
#!/usr/bin/env bash
APP="/opt/$APP_DIR"
cd "\$APP/src" || exit 1
export POB_CJK_FONT="\${POB_CJK_FONT:-Noto Sans CJK SC}"
export QT_QPA_PLATFORM="\${QT_QPA_PLATFORM:-xcb}"
exec "\$APP/runtime/pobfrontend" "\$@"
EOF
chmod +x "$DEBROOT/usr/bin/pathofbuilding-cn"

cat > "$DEBROOT/usr/share/applications/pathofbuilding-cn.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Version=1.0
Name=Path Of Building CN
Name[zh_CN]=流放之路构筑规划器
GenericName=Path of Building
Comment=流放之路 BD 计算器（UOS 中文原生版）
Exec=/usr/bin/pathofbuilding-cn
Icon=applications-games
Terminal=false
Categories=Game;
StartupNotify=false
EOF

DEBFILE="$DIST/${PKG_NAME}_${VERSION}_${ARCH}.deb"
log "生成安装包：$DEBFILE"
# 用 gzip 压缩（而非默认 xz）：800MB+ 的 src/ 数据打 xz 很慢，gzip 更稳且 UOS 完全支持
dpkg-deb --root-owner-group -Zgzip -z6 --build "$DEBROOT" "$DEBFILE" >/dev/null

# ---------------------------------------------------------------------------
# 5) 校验和 + 清理中间目录
# ---------------------------------------------------------------------------
(cd "$DIST" && sha256sum *.tar.gz *.zip *.deb > SHA256SUMS)

log "完成，产物："
log "中间目录 $DIST/stage、$DIST/deb 已保留（CI 会随 job 结束自动清理；本地可自行删除）"
ls -lh "$DIST"/*.tar.gz "$DIST"/*.zip "$DIST"/*.deb "$DIST"/SHA256SUMS
