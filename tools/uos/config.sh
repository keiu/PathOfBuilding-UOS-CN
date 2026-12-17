#!/usr/bin/env bash
# UOS 部署配置：按你的实际环境修改本文件
# 所有脚本都会 source 本文件

# 本工具包所在目录（脚本会自动推断，一般不用改）
export UOS_TOOLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 汉化版 PoB 仓库根目录在 UOS 上的路径
# 把整个 I:/Workspaces/PathOfBuilding-dev 拷到 UOS，例如 /home/uos/PathOfBuilding-dev
export POB_SRC_ROOT="${POB_SRC_ROOT:-/home/$(id -un)/PathOfBuilding-dev}"

# 构建工作目录（脚本会创建）
export UOS_WORK_DIR="${UOS_WORK_DIR:-$HOME/pob-uos-build}"

# 最终运行目录
export RUN_DIR="${RUN_DIR:-$HOME/PathOfBuilding-UOS}"

# 第三方源码版本/分支
export POBFRONTEND_REPO="https://github.com/ernstp/pobfrontend.git"
# UOS 20 Professional 实测：Qt6/Qt5 软件源均需自行安装，Qt6 无可用包，
# 因此默认走 Qt5 的 master 分支（补丁脚本 patch_frontend_qt5.py 已针对它重写）。
# 若你另行装上了 Qt6，可临时用环境变量覆盖：POBFRONTEND_BRANCH=qt6 ./02_fetch_sources.sh
export POBFRONTEND_BRANCH="${POBFRONTEND_BRANCH:-master}"
export LCURL_REPO="https://github.com/Lua-cURL/Lua-cURLv3.git"
# 原 GitHub /files/ 附件链接已不可靠；02 脚本优先用工具包自带的
# vendor/PathOfBuilding-runtime-src.zip（官方 SimpleGraphic 仓库的 LZip/lzip.cpp）
export RUNTIME_SRC_URL="https://github.com/Openarl/PathOfBuilding/files/1167199/PathOfBuilding-runtime-src.zip"
export LUAUTF8_REPO="https://github.com/starwing/luautf8.git"

# 显示/输入法相关
export CJK_FONT="${CJK_FONT:-Noto Sans CJK SC}"   # UOS 自带；可用 fc-list :lang=zh 查

log()  { echo -e "\033[1;34m[INFO]\033[0m $*"; }
ok()   { echo -e "\033[1;32m[ OK ]\033[0m $*"; }
warn() { echo -e "\033[1;33m[WARN]\033[0m $*"; }
fail() { echo -e "\033[1;31m[FAIL]\033[0m $*"; }
die()  { fail "$*"; exit 1; }
