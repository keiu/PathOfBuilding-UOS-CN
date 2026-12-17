#!/usr/bin/env bash
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE/src"
export POB_CJK_FONT="${POB_CJK_FONT:-Noto Sans CJK SC}"
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"
exec "$HERE/runtime/pobfrontend" "$@"
