#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/config.sh"

echo "========== 组装运行目录（PoB 标准布局：runtime/ + src/）=========="
[ -d "$POB_SRC_ROOT/src" ] || die "汉化版 src 不存在: $POB_SRC_ROOT/src（改 config.sh 的 POB_SRC_ROOT）"

rm -rf "$RUN_DIR"
mkdir -p "$RUN_DIR/runtime" "$RUN_DIR/src"
cd "$RUN_DIR"

# ---------------------------------------------------------------
# 1) src/ —— 汉化版 Lua 脚本「原样」拷贝，不平坦化
#    这是 PoB 官方布局：Launch.lua / Modules / Classes / Data /
#    TreeData / Assets / Modules/I18n/zh_CN（42 个词典）都在 src/ 里。
#    前端以 src/ 为工作目录，因此 GetScriptPath()/GetRuntimePath() 的
#    相对资源路径与官方一致。
# ---------------------------------------------------------------
log "复制汉化 src/ -> src/（原样，不平铺）"
cp -a "$POB_SRC_ROOT/src/." ./src/
[ -f ./src/Launch.lua ] || die "src/Launch.lua 不存在，检查 $POB_SRC_ROOT/src"
ok "src/ 就位（Launch.lua / Modules / Classes / Data / TreeData / Assets / I18n）"

# PoB 2.69.x 上游使用 Windows 版 LuaJIT 扩展语法（?.:lower()、..=、+=），
# 系统 LuaJIT 无法解析。归一化后再组装，避免打开 BD 时报错。
log "归一化 Lua 语法以适配系统 LuaJIT"
python3 "$UOS_TOOLS_DIR/fix_lua_syntax.py" "$RUN_DIR/src" || die "Lua 语法归一化失败"

# ---------------------------------------------------------------
# 2) runtime/ —— 前端二进制 + C 模块 + 字体 + 纯 Lua 依赖
# ---------------------------------------------------------------
log "安装前端二进制 -> runtime/pobfrontend"
if [ -f "$UOS_WORK_DIR/pobfrontend/build/pobfrontend" ]; then
  cp "$UOS_WORK_DIR/pobfrontend/build/pobfrontend" ./runtime/pobfrontend
  chmod +x ./runtime/pobfrontend
  ok "pobfrontend 就位"
else
  die "找不到编译产物 $UOS_WORK_DIR/pobfrontend/build/pobfrontend（先跑 04）"
fi

log "复制 C 模块 -> runtime/"
so_count=0
for f in "$UOS_WORK_DIR"/modules/*.so; do
  [ -e "$f" ] || continue
  cp "$f" ./runtime/ && so_count=$((so_count+1))
done
ok "C 模块已复制（$so_count 个 .so）"
if [ -d "$UOS_WORK_DIR/modules/lcurl" ]; then
  cp -a "$UOS_WORK_DIR/modules/lcurl" ./runtime/lcurl
  ok "lcurl/ 目录已复制（兼容旧版布局）"
else
  ok "lcurl.safe 由 lcurl.so 内的 luaopen_lcurl_safe 提供，无需单独 lcurl/ 目录"
fi

log "复制 runtime/lua 的纯 Lua 模块 -> runtime/"
for f in base64.lua dkjson.lua sha2.lua socket.lua xml.lua lua-profiler.lua; do
  if [ -f "$POB_SRC_ROOT/runtime/lua/$f" ]; then cp "$POB_SRC_ROOT/runtime/lua/$f" ./runtime/; fi
done
if [ -d "$POB_SRC_ROOT/runtime/lua/sha1" ]; then
  cp -a "$POB_SRC_ROOT/runtime/lua/sha1" ./runtime/sha1
else
  warn "runtime/lua/sha1 未找到"
fi
ok "纯 Lua 模块已就位"

log "复制字体文件 -> runtime/"
for f in VeraMono.ttf LiberationSans-Regular.ttf LiberationSans-Bold.ttf; do
  found=$(find "$POB_SRC_ROOT" -iname "$f" 2>/dev/null | head -1)
  if [ -n "$found" ]; then cp "$found" ./runtime/; ok "$f"; else warn "$f 未找到（不影响运行，Qt 会回退系统字体）"; fi
done

log "复制 changelog.txt -> runtime/"
if [ -f "$POB_SRC_ROOT/changelog.txt" ]; then cp "$POB_SRC_ROOT/changelog.txt" ./runtime/; else warn "changelog.txt 未找到"; fi

# ---------------------------------------------------------------
# 3) 让以 src/ 为工作目录的前端能找到 runtime/ 里的依赖
#    前端用相对路径：字体 addApplicationFont("VeraMono.ttf")、
#    package.path "./?.lua;./?/init.lua"、package.cpath "./?.so"。
#    在 src/ 里做软链接指向 runtime/，真实文件仍只在 runtime/ 一份。
# ---------------------------------------------------------------
log "在 src/ 建立指向 runtime/ 的软链接"

# sha1 是目录模块：init.lua 内部用 require "sha1.common" 等点号路径，
# 因此 src/ 下必须能看到整个 sha1/ 目录（含 common.lua / bit_ops.lua 等），
# 不能只放一个垫片。这里把 runtime/sha1 软链到 src/sha1。
if [ -d ./runtime/sha1 ]; then
  ln -sfn ../runtime/sha1 ./src/sha1
  ok "src/sha1/ 目录软链已建立"
else
  warn "runtime/sha1 未找到，require('sha1') 会失败"
fi

# sha1.lua 垫片（兜底：即使 package.path 未含 ./?/init.lua 也能加载）
cat > ./src/sha1.lua <<'SHA1LUA'
-- [UOS] 兼容垫片：把目录模块 sha1/init.lua 通过 ./?/init.lua 加载
package.path = "./?.lua;./?/init.lua;" .. package.path
return require("sha1.init")
SHA1LUA

# 纯 Lua 模块软链（单文件）
for f in base64.lua dkjson.lua sha2.lua socket.lua xml.lua lua-profiler.lua; do
  if [ -e "./runtime/$f" ]; then ln -sfn "../runtime/$f" "./src/$f"; fi
done
# C 模块软链
for f in "$RUN_DIR"/runtime/*.so; do
  [ -e "$f" ] || continue
  ln -sfn "../runtime/$(basename "$f")" "./src/$(basename "$f")"
done
# lcurl/ 目录软链
if [ -d ./runtime/lcurl ]; then ln -sfn ../runtime/lcurl ./src/lcurl; fi
# 字体软链
for f in VeraMono.ttf LiberationSans-Regular.ttf LiberationSans-Bold.ttf; do
  if [ -e "./runtime/$f" ]; then ln -sfn "../runtime/$f" "./src/$f"; fi
done
ok "软链接就位（src/ 中可见 runtime/ 的依赖，实体文件唯一）"

# ---------------------------------------------------------------
# 4) 启动器：先 cd 到 src/，再从 runtime/ 拉起前端
# ---------------------------------------------------------------
log "写启动脚本 run.sh"
cat > ./run.sh <<'RUNSH'
#!/usr/bin/env bash
# PoB UOS 启动器：工作目录 = src/（前端从此处找 Launch.lua），二进制在 runtime/
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE/src"
export POB_CJK_FONT="${POB_CJK_FONT:-Noto Sans CJK SC}"
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"
exec "$HERE/runtime/pobfrontend" "$@"
RUNSH
chmod +x ./run.sh
ok "run.sh 就位"

# 桌面入口：可在文件管理器双击启动，且位置无关（整个文件夹移动/共享后仍可用）。
# 关键：%k 展开为该 .desktop 自身的绝对路径，作为 bash -c 的 $0 传入，
# 据此定位同目录的 src/ 与 runtime/。Exec 里不能出现字面 '%'（会被当字段码）。
log "写可双击、位置无关的桌面启动器 Path Of Building CN.desktop"
cat > "./Path Of Building CN.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Version=1.0
Name=Path Of Building CN
GenericName=Path of Building
Comment=流放之路 BD 计算器（UOS 中文便携版）
Exec=/bin/bash -c 'D="$(dirname "$(readlink -f "$0")")"; cd "$D/src" || exit 1; export POB_CJK_FONT="${POB_CJK_FONT:-Noto Sans CJK SC}"; export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"; exec "$D/runtime/pobfrontend"' %k
Icon=applications-games
Terminal=false
Categories=Game;
StartupNotify=false
DESKTOP
chmod +x "./Path Of Building CN.desktop"
gio set "./Path Of Building CN.desktop" metadata::trusted true 2>/dev/null || true
ok "Path Of Building CN.desktop 就位（双击启动，位置无关）"

echo
log "目录结构"
echo "runtime/:"; ls -la ./runtime | head -20
echo "src/ (顶层):"; ls -la ./src | head -12
echo
ok "组装完成。"
echo
echo "========== 启动验证 =========="
echo "命令: $RUN_DIR/run.sh"
echo "（run.sh 会 cd 到 src/ 后启动 runtime/pobfrontend）"
echo
read -r -p "现在启动吗？[y/N] " ans
if [[ "$ans" == "y" || "$ans" == "Y" ]]; then
  exec "$RUN_DIR/run.sh"
fi
