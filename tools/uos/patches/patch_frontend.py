#!/usr/bin/env python3
"""
对 pobfrontend(qt6 分支) 源码打汉化适配补丁。用法:
    python3 patch_frontend.py <pobfrontend_dir>

采用「文本锚点替换」，不依赖行号；每处替换都会校验锚点存在，
失败则整体回滚并报错。会为每个改动文件保存 .orig 备份。

补丁内容:
  1) IME 中文输入: 增加 inputMethodEvent，把提交文本按 UTF-8 推给 OnChar；
     keyPressEvent 对非 ASCII 的 event->text() 也走 UTF-8 OnChar。
  2) CJK 字体回退: DrawString 遇到非 ASCII 文本改用系统中文字体。
  3) 缺失 API: 补 GetScreenScale / GetDPIScaleOverridePercent /
     SetDPIScaleOverridePercent / GetDrawColor / GetCloudProvider / TakeScreenshot /
     SetForeground / ConClear / TakeScreenshot 等桩函数，避免 nil 报错。
"""
import sys, os, shutil, re

PATCHES = []

def add_patch(name, filename, anchor, replacement, must=True):
    PATCHES.append(dict(name=name, file=filename, anchor=anchor,
                        replacement=replacement, must=must))

# ---------------- 1. IME: pobwindow.hpp 声明 ----------------
add_patch(
    name="IME: 声明 inputMethodEvent",
    filename="src/pobwindow.hpp",
    anchor="void keyPressEvent(QKeyEvent *event) override;",
    replacement=(
        "void keyPressEvent(QKeyEvent *event) override;\n"
        "    void inputMethodEvent(QInputMethodEvent *event) override;  // [ZH] IME 中文输入"
    ),
)

# ---------------- 2. IME: pobwindow.cpp 实现 ----------------
IME_IMPL = r'''
// ==================== [ZH] IME 中文输入支持 ====================
// 把一个 Unicode 码位按 1~4 字节编码成 UTF-8，然后走 OnChar 回调（PoB EditControl 依赖此回调收字）
static void zhPushUtf8CharToLua(lua_State* L, unsigned int cp) {
    char buf[5]; int n = 0;
    if (cp < 0x80) {
        buf[n++] = char(cp);
    } else if (cp < 0x800) {
        buf[n++] = char(0xC0 | (cp >> 6));
        buf[n++] = char(0x80 | (cp & 0x3F));
    } else if (cp < 0x10000) {
        buf[n++] = char(0xE0 | (cp >> 12));
        buf[n++] = char(0x80 | ((cp >> 6) & 0x3F));
        buf[n++] = char(0x80 | (cp & 0x3F));
    } else {
        buf[n++] = char(0xF0 | (cp >> 18));
        buf[n++] = char(0x80 | ((cp >> 12) & 0x3F));
        buf[n++] = char(0x80 | ((cp >> 6) & 0x3F));
        buf[n++] = char(0x80 | (cp & 0x3F));
    }
    lua_pop(L, 2);                 // 弹掉调用方压入的 OnKeyDown/占位
    pushCallback("OnChar");
    lua_pushlstring(L, buf, n);
    lua_pushboolean(L, false);
    lua_pcall(L, 3, 0, 0);
}

void POBWindow::inputMethodEvent(QInputMethodEvent *event) {
    // 预编辑串可忽略；只把最终提交的文本逐字符推给 Lua
    const QString commit = event->commitString();
    for (QChar ch : commit) {
        unsigned int cp = ch.unicode();
        if (cp == 0) continue;
        zhPushUtf8CharToLua(L, cp);
    }
    if (!commit.isEmpty()) update();
    event->accept();
}
// ================== [ZH] IME 中文输入支持结束 ==================

'''

add_patch(
    name="IME: 实现 inputMethodEvent",
    filename="src/pobwindow.cpp",
    anchor="void POBWindow::keyPressEvent(QKeyEvent *event) {",
    replacement=IME_IMPL + "void POBWindow::keyPressEvent(QKeyEvent *event) {",
)

# keyPressEvent: 对 event->text() 的非 ASCII 可打印字符也走 UTF-8 OnChar
add_patch(
    name="IME: keyPressEvent 处理非 ASCII 直输",
    filename="src/pobwindow.cpp",
    anchor=(
        "    if (!pushKeyString(event->key())) {\n"
        "        if (event->key() >= ' ' && event->key() <= '~') {"
    ),
    replacement=(
        "    if (!pushKeyString(event->key())) {\n"
        "        // [ZH] 非 ASCII 字符（直接输入或某些输入法不经 commitString）按 UTF-8 推给 OnChar\n"
        "        QString zhText = event->text();\n"
        "        if (!zhText.isEmpty() && zhText.at(0).unicode() > 0x7E) {\n"
        "            for (QChar zhCh : zhText) {\n"
        "                unsigned int cp = zhCh.unicode();\n"
        "                if (cp) zhPushUtf8CharToLua(L, cp);\n"
        "            }\n"
        "            lua_pushboolean(L, false);\n"
        "            lua_pcall(L, 3, 0, 0);\n"
        "            update();\n"
        "            return;\n"
        "        }\n"
        "        if (event->key() >= ' ' && event->key() <= '~') {"
    ),
)

# 让窗口接受输入法事件
add_patch(
    name="IME: 开启输入Method属性",
    filename="src/main.cpp",
    anchor="pobwindow = new POBWindow;",
    replacement=(
        "pobwindow = new POBWindow;\n"
        "    pobwindow->setAttribute(Qt::WA_InputMethodEnabled, true);  // [ZH] 接收输入法事件"
    ),
)

# ---------------- 3. CJK 字体回退 ----------------
# 在 lua_cb_gfx.cpp 顶部加入辅助函数，在两处 QFont font(fontName) 之后插入回退
FONT_HELPER = r'''
// [ZH] CJK 字体回退：Fontin/Liberation 无中文字形，含非 ASCII 文本改用系统中文字体
static QString zhFontFamilyFor(const QString& baseName, const QString& text) {
    static const QString cjk = QString::fromUtf8("%1"); // 运行时由环境变量覆盖
    for (QChar ch : text) {
        if (ch.unicode() > 0x7E) {
            QByteArray env = qgetenv("POB_CJK_FONT");
            QString family = env.isEmpty() ? QStringLiteral("Noto Sans CJK SC") : QString::fromUtf8(env);
            return family;
        }
    }
    return baseName;
}
'''
add_patch(
    name="字体: 加入 CJK 回退辅助函数",
    filename="src/lua_cb_gfx.cpp",
    anchor="static const char* fontMap[8]",
    replacement=FONT_HELPER + "\nstatic const char* fontMap[8]",
)

# 两处 QFont font(fontName); 都改为使用回退（DrawStringCmd 与 DrawStringWidth/CursorIndex）
# 用全局替换，统计次数
add_patch(
    name="字体: DrawString 使用 CJK 回退",
    filename="src/lua_cb_gfx.cpp",
    anchor="QFont font(fontName); \n\tfont.setPixelSize(Size + pobwindow->fontFudge);",
    replacement=("QFont font(zhFontFamilyFor(fontName, text)); \n\tfont.setPixelSize(Size + pobwindow->fontFudge);"),
    must=False,
)
add_patch(
    name="字体: DrawStringWidth 使用 CJK 回退",
    filename="src/lua_cb_gfx.cpp",
    anchor="QFont font(fontName); \n\tfont.setPixelSize(fontsize + pobwindow->fontFudge);",
    replacement=("QFont font(zhFontFamilyFor(fontName, text)); \n\tfont.setPixelSize(fontsize + pobwindow->fontFudge);"),
    must=False,
)

# ---------------- 4. 缺失 API 桩函数 ----------------
STUBS = r'''
// ==================== [ZH] 缺失引擎 API 桩函数 ====================
static int l_GetScreenScale(lua_State* L)            { lua_pushnumber(L, 1.0); return 1; }
static int l_GetDPIScaleOverridePercent(lua_State* L){ lua_pushinteger(L, 0); return 1; }
static int l_SetDPIScaleOverridePercent(lua_State* L){ return 0; }
static int l_GetDrawColor(lua_State* L)              { lua_pushnumber(L,1);lua_pushnumber(L,1);lua_pushnumber(L,1);lua_pushnumber(L,1); return 4; }
static int l_GetDrawLayer(lua_State* L)              { lua_pushinteger(L, 0); return 1; }
static int l_GetCloudProvider(lua_State* L)          { lua_pushnil(L);lua_pushnil(L);lua_pushnil(L); return 3; }
static int l_TakeScreenshot(lua_State* L)            { return 0; }
static int l_SetForeground(lua_State* L)             { return 0; }
static int l_SetProfilingStub(lua_State* L)          { return 0; }
// ================== [ZH] 缺失引擎 API 桩函数结束 ==================

'''
add_patch(
    name="API: 定义桩函数",
    filename="src/main.cpp",
    anchor="#define ADDFUNC(n)",
    replacement=STUBS + "#define ADDFUNC(n)",
)

add_patch(
    name="API: 注册桩函数",
    filename="src/main.cpp",
    anchor="    ADDFUNC(RenderInit);\n    ADDFUNC(GetScreenSize);",
    replacement=(
        "    ADDFUNC(RenderInit);\n"
        "    ADDFUNC(GetScreenSize);\n"
        "    // [ZH] 补齐汉化版 src 需要、旧前端缺失的 API\n"
        "    ADDFUNC(GetScreenScale);\n"
        "    ADDFUNC(GetDPIScaleOverridePercent);\n"
        "    ADDFUNC(SetDPIScaleOverridePercent);\n"
        "    ADDFUNC(GetDrawColor);\n"
        "    ADDFUNC(GetDrawLayer);\n"
        "    ADDFUNC(GetCloudProvider);\n"
        "    ADDFUNC(TakeScreenshot);\n"
        "    ADDFUNC(SetForeground);"
    ),
)

# ---------------- 应用 ----------------
def main():
    if len(sys.argv) != 2:
        print("用法: python3 patch_frontend.py <pobfrontend_dir>")
        sys.exit(2)
    root = sys.argv[1]
    if not os.path.isdir(root):
        print(f"FAIL: 目录不存在: {root}"); sys.exit(1)

    # 预检查所有锚点
    plan = {}
    errors = []
    for p in PATCHES:
        path = os.path.join(root, p["file"])
        if not os.path.isfile(path):
            if p["must"]: errors.append(f"{p['name']}: 文件不存在 {path}")
            continue
        with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
            text = f.read()
        cnt = text.count(p["anchor"])
        if cnt == 0 and p["must"]:
            errors.append(f"{p['name']}: 在 {p['file']} 找不到锚点 -> {p['anchor'][:60]!r}")
        plan.setdefault(path, []).append((p, text, cnt))

    if errors:
        print("FAIL: 锚点校验未通过，未做任何改动:")
        for e in errors: print("  -", e)
        print("说明上游代码已变化；请把以上信息贴回，我更新补丁脚本。")
        sys.exit(1)

    # 执行替换
    for path, items in plan.items():
        if not os.path.exists(path + ".orig"):
            shutil.copy2(path, path + ".orig")
            print(f"  备份 {path} -> {path}.orig")
        text = items[0][1]
        for p, _, cnt in items:
            if cnt == 0:
                print(f"  SKIP {p['name']} (锚点不存在，非必须)")
                continue
            text = text.replace(p["anchor"], p["replacement"], 1)
            print(f"  APPLY {p['name']}")
        with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(text)

    print("OK: 补丁全部应用成功")
    print("提示: 若编译报错，可用 *.orig 还原:  for f in $(find src -name '*.orig'); do mv \"$f\" \"${f%.orig}\"; done")

if __name__ == "__main__":
    main()
