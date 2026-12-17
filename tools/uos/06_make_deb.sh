#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/config.sh"

echo "========== 打包 .deb =========="
[ -d "$RUN_DIR" ] || die "运行目录不存在，先跑 05_assemble_run.sh"

PKG_NAME="pathofbuilding-cn-uos"
PKG_VER="2.69.1"
ARCH="amd64"
PKGROOT="$UOS_WORK_DIR/deb/$PKG_NAME"
rm -rf "$UOS_WORK_DIR/deb"
mkdir -p "$PKGROOT/DEBIAN" "$PKGROOT/opt/PathOfBuildingCN-UOS" "$PKGROOT/usr/share/applications"

cp -a "$RUN_DIR"/. "$PKGROOT/opt/PathOfBuildingCN-UOS/"

cat > "$PKGROOT/DEBIAN/control" <<EOF
Package: $PKG_NAME
Version: $PKG_VER
Section: games
Priority: optional
Architecture: $ARCH
Depends: libgl1, zlib1g, libcurl4, libluajit-5.1-2, qt6-base, fonts-noto-cjk
Maintainer: Local Build <local@example.com>
Description: Path of Building Community (zh_CN) - native Qt frontend
 Offline build planner for Path of Exile with Chinese UI.
 Uses pobfrontend (Qt6) as native runtime; no Wine required.
EOF

cat > "$PKGROOT/usr/bin-pob-launcher" <<'EOF'
#!/usr/bin/env bash
cd /opt/PathOfBuildingCN-UOS
export POB_CJK_FONT="${POB_CJK_FONT:-Noto Sans CJK SC}"
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"
exec ./pobfrontend "$@"
EOF
mkdir -p "$PKGROOT/usr/bin"
mv "$PKGROOT/usr/bin-pob-launcher" "$PKGROOT/usr/bin/pathofbuilding-cn"
chmod +x "$PKGROOT/usr/bin/pathofbuilding-cn"

cat > "$PKGROOT/usr/share/applications/pathofbuilding-cn.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Path of Building CN
Name[zh_CN]=流放之路构筑规划器
Comment=Offline build planner for Path of Exile
Exec=/usr/bin/pathofbuilding-cn
Icon=pathofbuilding-cn
Terminal=false
Categories=Game;
EOF

dpkg-deb --build "$PKGROOT" "$UOS_WORK_DIR/${PKG_NAME}_${PKG_VER}_${ARCH}.deb"
ok "生成: $UOS_WORK_DIR/${PKG_NAME}_${PKG_VER}_${ARCH}.deb"
echo "安装: sudo dpkg -i $UOS_WORK_DIR/${PKG_NAME}_${PKG_VER}_${ARCH}.deb"
echo "（依赖报错先 sudo apt -f install）"
