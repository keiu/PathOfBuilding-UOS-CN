#!/usr/bin/env python3
"""
对 pobfrontend master 分支（Qt5）源码打汉化适配补丁。

用法:
    python3 patch_frontend_qt5.py <pobfrontend_dir>

master（Qt5）与 qt6 分支结构完全不同：源码在仓库根目录，只有一个
main.cpp（约 56KB）+ pobwindow.hpp，没有 src/ 子目录。因此不能用
patch_frontend.py（那是给 qt6 分支用的）。

采用「文本锚点替换」，不依赖行号；每处替换都校验锚点存在，
任一必须锚点缺失则整体不落盘并报错。会为每个改动文件保存 .orig 备份。

补丁内容（全部锚点已在 master 2021-02-28 版本源码上逐字核实）:
  1) fontMap 从 3 种扩展到 7 种：src/ 大量使用 FONTIN SC，
     旧版 luaL_checkoption 遇到它会直接抛 Lua 错误。
  2) DrawStringCmd 的字体 switch 增加 FONTIN 系列映射。
  3) CJK 字体回退：3 处 QFont 构造在文本含中文时改用系统中文字体。
  4) IME 中文输入：inputMethodEvent 提交 UTF-8 给 OnChar；
     keyPressEvent 对非 ASCII 直输走同样路径。Lua 栈严格平衡。
  5) 8 个缺失 API 桩：GetScreenScale / DPI / GetDrawColor /
     GetDrawLayer / GetCloudProvider / TakeScreenshot / SetForeground。
"""
import sys, os, shutil

PATCHES = []


def add_patch(name, filename, anchor, replacement, must=True, expect=None):
    """expect=None 表示替换全部；否则必须至少出现 expect 次。"""
    PATCHES.append(dict(name=name, file=filename, anchor=anchor,
                        replacement=replacement, must=must, expect=expect))


# ---------------- 1. pobwindow.hpp：IME 声明 ----------------
add_patch(
    name="IME: 前向声明 QInputMethodEvent",
    filename="pobwindow.hpp",
    anchor="class POBWindow : public QOpenGLWindow {",
    replacement="class QInputMethodEvent;\n\nclass POBWindow : public QOpenGLWindow {",
)

add_patch(
    name="IME: 声明 inputMethodEvent",
    filename="pobwindow.hpp",
    anchor="    void keyPressEvent(QKeyEvent *event);",
    replacement=(
        "    void keyPressEvent(QKeyEvent *event);\n"
        "    void inputMethodEvent(QInputMethodEvent *event);  // [ZH] IME 中文输入"
    ),
)

# ---------------- 2. main.cpp：辅助函数总块 ----------------
# 插在 keyPressEvent 定义之前：此时 pushCallback / lua_State* L 已定义，
# 且该函数位于所有 QFont 构造与 ADDFUNC 注册之前，满足 C++ 先声明后使用。
HELPERS = r'''
// ==================== [ZH] 汉化适配辅助函数（master/Qt5） ====================
#include <QByteArray>
#include <QInputMethodEvent>

// 把一个 Unicode 码位按 UTF-8 压入 Lua 栈。
// 注意：本函数不负责栈平衡；调用方必须先 pushCallback("OnChar")（压 2），
// 再调用本函数（压 1）、lua_pushboolean（压 1），最后 lua_pcall(L,3,0,0)（消耗 4）。
static void zhPushUtf8String(lua_State* L, unsigned int cp) {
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
    lua_pushlstring(L, buf, n);
}

// 输入法提交：把 commitString 逐字符（UTF-8）推给 Lua 的 OnChar 回调
void POBWindow::inputMethodEvent(QInputMethodEvent *event) {
    const QString commit = event->commitString();
    for (QChar ch : commit) {
        unsigned int cp = ch.unicode();
        if (!cp) continue;
        pushCallback("OnChar");
        zhPushUtf8String(L, cp);
        lua_pushboolean(L, false);
        lua_pcall(L, 3, 0, 0);
    }
    if (!commit.isEmpty()) update();
    event->accept();
}

// CJK 字体回退：Liberation/Vera 无中文字形，文本含非 ASCII 时换系统 CJK 字体
static QString zhFontFamilyFor(const QString& baseName, const QString& text) {
    for (QChar ch : text) {
        if (ch.unicode() > 0x7E) {
            QByteArray env = qgetenv("POB_CJK_FONT");
            return env.isEmpty() ? QStringLiteral("Noto Sans CJK SC") : QString::fromUtf8(env);
        }
    }
    return baseName;
}

// 旧前端缺失、但汉化版 src 会用到的引擎 API 桩
static int l_GetScreenScale(lua_State* L)             { lua_pushnumber(L, 1.0); return 1; }
static int l_GetDPIScaleOverridePercent(lua_State* L) { lua_pushinteger(L, 0); return 1; }
static int l_SetDPIScaleOverridePercent(lua_State* L) { return 0; }
static int l_GetDrawColor(lua_State* L)               { for (int i = 0; i < 4; i++) lua_pushnumber(L, 1); return 4; }
static int l_GetDrawLayer(lua_State* L)               { lua_pushinteger(L, 0); return 1; }
static int l_GetCloudProvider(lua_State* L)           { lua_pushnil(L); lua_pushnil(L); lua_pushnil(L); return 3; }
static int l_TakeScreenshot(lua_State* L)             { return 0; }
static int l_SetForeground(lua_State* L)              { return 0; }
// ==================== [ZH] 汉化适配辅助函数结束 ====================

'''

add_patch(
    name="通用: 插入汉化辅助函数块",
    filename="main.cpp",
    anchor="void POBWindow::keyPressEvent(QKeyEvent *event) {",
    replacement=HELPERS + "void POBWindow::keyPressEvent(QKeyEvent *event) {",
)

# ---------------- 3. 字体表扩展（FONTIN 系列）----------------
add_patch(
    name="字体: fontMap 扩展到 7 种（支持 FONTIN SC）",
    filename="main.cpp",
    anchor='    static const char* fontMap[4] = { "FIXED", "VAR", "VAR BOLD", nullptr };',
    replacement=(
        '    static const char* fontMap[8] = { "FIXED", "VAR", "VAR BOLD", '
        '"FONTIN SC", "FONTIN SC ITALIC", "FONTIN", "FONTIN ITALIC", nullptr };'
    ),
)

SWITCH_OLD = '''        QString fontName;
        switch (Font) {
        case 1:
            fontName = "Liberation Sans";
            break;
        case 2:
            fontName = "Liberation Sans Bold";
            break;
        case 0:
        default:
            fontName = "Bitstream Vera Mono";
            break;
        }
'''
SWITCH_NEW = '''        QString fontName;
        switch (Font) {
        case 1:
            fontName = "Liberation Sans";
            break;
        case 2:
            fontName = "Liberation Sans Bold";
            break;
        case 3: case 4: case 5: case 6:
            // [ZH] FONTIN 系列无 Linux 原生字体，用系统无衬线字体近似
            fontName = "Liberation Sans";
            break;
        case 0:
        default:
            fontName = "Bitstream Vera Mono";
            break;
        }
'''
add_patch(
    name="字体: DrawStringCmd switch 支持 FONTIN 系列",
    filename="main.cpp",
    anchor=SWITCH_OLD,
    replacement=SWITCH_NEW,
)

# ---------------- 4. CJK 字体回退（3 处 QFont）----------------
add_patch(
    name="字体: 3 处 QFont 使用 CJK 回退",
    filename="main.cpp",
    anchor="QFont font(fontName);",
    replacement="QFont font(zhFontFamilyFor(fontName, text));",
    expect=3,
)

# ---------------- 4b. CJK 纹理高度按基础字体归一化 ----------------
# CJK 字体在 16px 时行高 24，而 VAR(Liberation Sans) 是 19。Lua 按 19 布局，
# 若纹理用 24 会导致中文超框、相邻行重叠、与数字错位。
# 用基础字体高度作为纹理高度，并把 CJK 字形按基线差上移避免裁剪。
TEX_OLD = '''        QFont font(zhFontFamilyFor(fontName, text));
        font.setPixelSize(Size + pobwindow->fontFudge);
        QFontMetrics fm(font);
        QSize size = fm.size(0, text);

        QImage brush(size, QImage::Format_ARGB32);
        brush.fill(QColor(255, 255, 255, 0));
        tex = nullptr;
        if (brush.width() && brush.height()) {
            QPainter p(&brush);
            p.setPen(QColor(255, 255, 255, 255));
            p.setFont(font);
            p.setCompositionMode(QPainter::CompositionMode_Plus);
            p.drawText(0, 0, size.width(), size.height(), 0, text);
            p.end();
            tex.reset(new QOpenGLTexture(brush));
        }'''
TEX_NEW = '''        QFont font(zhFontFamilyFor(fontName, text));
        font.setPixelSize(Size + pobwindow->fontFudge);
        QFontMetrics fm(font);
        QSize size = fm.size(0, text);

        // [ZH] 纹理高度按基础拉丁字体归一化：Lua 用 Size 作为行高布局，
        // CJK 字体行高更大（16px: 24 vs 19），直接用会导致中文超框/错位。
        // 按基线差把字形上移，避免压进固定高度纹理时被裁剪。
        QFont baseFont(fontName);
        baseFont.setPixelSize(Size + pobwindow->fontFudge);
        QFontMetrics baseFm(baseFont);
        int zhAscentDelta = fm.ascent() - baseFm.ascent();
        if (zhAscentDelta < 0) zhAscentDelta = 0;
        size.setHeight(baseFm.height());

        QImage brush(size, QImage::Format_ARGB32);
        brush.fill(QColor(255, 255, 255, 0));
        tex = nullptr;
        if (brush.width() && brush.height()) {
            QPainter p(&brush);
            p.setPen(QColor(255, 255, 255, 255));
            p.setFont(font);
            p.setCompositionMode(QPainter::CompositionMode_Plus);
            p.drawText(0, -zhAscentDelta, size.width(), size.height() + zhAscentDelta, 0, text);
            p.end();
            tex.reset(new QOpenGLTexture(brush));
        }'''
add_patch(
    name="字体: CJK 纹理高度按基础字体归一化",
    filename="main.cpp",
    anchor=TEX_OLD,
    replacement=TEX_NEW,
)

# ---------------- 5. keyPressEvent 非 ASCII 直输 ----------------
KP_OLD = '''    if (!pushKeyString(event->key())) {
        if (event->key() >= ' ' && event->key() <= '~') {'''
KP_NEW = '''    if (!pushKeyString(event->key())) {
        // [ZH] 非 ASCII 字符（输入法直输 / 部分 IME 不走 commitString）走 UTF-8 OnChar
        QString zhText = event->text();
        if (!zhText.isEmpty() && zhText.at(0).unicode() > 0x7E) {
            lua_pop(L, 2);  // 弹掉上面 pushCallback("OnKeyDown") 压入的 2 个值
            for (QChar zhCh : zhText) {
                unsigned int cp = zhCh.unicode();
                if (!cp) continue;
                pushCallback("OnChar");
                zhPushUtf8String(L, cp);
                lua_pushboolean(L, false);
                lua_pcall(L, 3, 0, 0);
            }
            update();
            return;
        }
        if (event->key() >= ' ' && event->key() <= '~') {'''
add_patch(
    name="IME: keyPressEvent 处理非 ASCII 直输",
    filename="main.cpp",
    anchor=KP_OLD,
    replacement=KP_NEW,
)

# ---------------- 6. 输入法事件开关（不需要）----------------
# POBWindow 继承 QOpenGLWindow -> QWindow，而 QWidget::setAttribute() 在
# QWindow 上不存在。早期版本在此插入
#   pobwindow->setAttribute(Qt::WA_InputMethodEnabled, true);
# 会导致编译失败：'class POBWindow' has no member named 'setAttribute'。
# QWindow 只要重写 inputMethodEvent()（补丁已做）即可接收输入法提交，
# 无需任何属性开关，故此处不再插入任何代码。

# ---------------- 7. 注册缺失 API ----------------
REG_OLD = '''    ADDFUNC(RenderInit);
    ADDFUNC(GetScreenSize);'''
REG_NEW = '''    ADDFUNC(RenderInit);
    ADDFUNC(GetScreenSize);
    // [ZH] 补齐汉化版 src 需要、旧前端缺失的 API
    ADDFUNC(GetScreenScale);
    ADDFUNC(GetDPIScaleOverridePercent);
    ADDFUNC(SetDPIScaleOverridePercent);
    ADDFUNC(GetDrawColor);
    ADDFUNC(GetDrawLayer);
    ADDFUNC(GetCloudProvider);
    ADDFUNC(TakeScreenshot);
    ADDFUNC(SetForeground);'''
add_patch(
    name="API: 注册缺失的 8 个桩函数",
    filename="main.cpp",
    anchor=REG_OLD,
    replacement=REG_NEW,
)

# ---------------- 8. 修正 package.path（目录模块 sha1/init.lua）----------------
# pobfrontend 从不设置 package.path，用 LuaJIT 默认值，只有 ./?.lua 与系统路径，
# 缺 ./?/init.lua。汉化版 Common.lua require("sha1") 是目录模块（sha1/init.lua，
# 内部 require "sha1.common"），因此报 module 'sha1' not found。
# 在 luaL_openlibs 之后把 ./?.lua 与 ./?/init.lua 前置到 package.path。
PATH_OLD = '''    L = luaL_newstate();
    luaL_openlibs(L);'''
PATH_NEW = '''    L = luaL_newstate();
    luaL_openlibs(L);
    // [ZH] 修正 package.path：前置 ./?.lua 与 ./?/init.lua，
    // 使 sha1 这类目录模块（sha1/init.lua）可被 require 到
    {
        lua_getglobal(L, "package");
        lua_getfield(L, -1, "path");
        const char* zhOldPath = lua_tostring(L, -1);
        std::string zhPath = std::string("./?.lua;./?/init.lua;") + (zhOldPath ? zhOldPath : "");
        lua_pop(L, 1);
        lua_pushlstring(L, zhPath.c_str(), zhPath.size());
        lua_setfield(L, -2, "path");
        lua_pop(L, 1);
    }'''
add_patch(
    name="PATH: package.path 前置 ./?.lua 与 ./?/init.lua",
    filename="main.cpp",
    anchor=PATH_OLD,
    replacement=PATH_NEW,
)

# ---------------- 9. 修复 PCall：去掉未注册的 traceback errfunc ----------------
# master 的 l_PCall 从 registry["traceback"] 取错误处理器传给 lua_pcall 的
# errfunc（索引 1），但 Qt5 前端初始化时从未注册该函数（对照
# patches/reference/main_qt5.cpp：只有 getfield，没有任何 setfield）。
# 于是 registry["traceback"] 恒为 nil：
#   - 无错误时一切正常；
#   - 一旦 OnFrame 内抛出真实错误（例如打开 BD 时某 API 不兼容），Lua 会
#     尝试调用 nil 作为错误处理器 -> LUA_ERRERR -> "error in error handling"，
#     把真实错误完全掩盖。
# 上游 SimpleGraphic 会注册 traceback；Qt 前端不会。PoB 的 PCall 契约本来
# 只需要"把错误对象作为返回值交给 Launch.lua 显示"（见 _SimpleGraphic.def.lua），
# 根本不需要 traceback。
# 修复：errfunc 用 0（不使用 traceback），失败时直接返回栈顶的真实错误对象；
# 成功时前置 nil 以返回 nil, ret...（与契约一致）。
PCALL_OLD = '''    lua_getfield(L, LUA_REGISTRYINDEX, "traceback");
    lua_insert(L, 1); // Insert traceback function at start of stack
    int err = lua_pcall(L, n - 1, LUA_MULTRET, 1);
    if (err) {
        lua_error(L);
        return 1;
    }
    lua_pushnil(L);
    lua_replace(L, 1); // Replace traceback function with nil
    return lua_gettop(L);'''
PCALL_NEW = '''    // [ZH] 不使用 registry.traceback：Qt 前端从未注册该函数，errfunc 指向 nil
    // 会在真实错误发生时触发 LUA_ERRERR "error in error handling" 掩盖真实错误。
    // errfunc=0，直接把真实错误对象返回给 Lua 层（PoB PCall 契约）。
    int err = lua_pcall(L, n - 1, LUA_MULTRET, 0);
    if (err) {
        return 1; // 栈顶即真实错误对象
    }
    lua_pushnil(L);
    lua_insert(L, 1); // 成功：前置 nil，返回 nil, ret...
    return lua_gettop(L);'''
add_patch(
    name="PCALL: 去掉未注册的 traceback errfunc，暴露真实错误",
    filename="main.cpp",
    anchor=PCALL_OLD,
    replacement=PCALL_NEW,
)


def main():
    if len(sys.argv) != 2:
        print("用法: python3 patch_frontend_qt5.py <pobfrontend_dir>")
        sys.exit(2)
    root = sys.argv[1]
    if not os.path.isdir(root):
        print(f"FAIL: 目录不存在: {root}")
        sys.exit(1)

    # 预检查所有锚点，全部通过才落盘
    errors = []
    plan = {}
    for p in PATCHES:
        path = os.path.join(root, p["file"])
        if not os.path.isfile(path):
            if p["must"]:
                errors.append(f"{p['name']}: 文件不存在 {path}")
            continue
        with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
            text = f.read()
        cnt = text.count(p["anchor"])
        need = p["expect"]
        ok = (cnt >= need) if need is not None else (cnt > 0)
        if not ok and p["must"]:
            errors.append(
                f"{p['name']}: 在 {p['file']} 锚点出现 {cnt} 次"
                f"（需要 {'全部' if need is None else need}）-> {p['anchor'][:70]!r}"
            )
        plan.setdefault(path, []).append((p, text, cnt))

    if errors:
        print("FAIL: 锚点校验未通过，未做任何改动:")
        for e in errors:
            print("  -", e)
        print("说明上游代码已变化；请把以上信息贴回，我更新补丁脚本。")
        sys.exit(1)

    # 落盘
    for path, items in plan.items():
        if not os.path.exists(path + ".orig"):
            shutil.copy2(path, path + ".orig")
            print(f"  备份 {path} -> {path}.orig")
        text = items[0][1]
        for p, _, cnt in items:
            if p["expect"] is None:
                text = text.replace(p["anchor"], p["replacement"])
                print(f"  APPLY {p['name']} (全部 {cnt} 处)")
            else:
                text = text.replace(p["anchor"], p["replacement"], p["expect"])
                print(f"  APPLY {p['name']} ({min(cnt, p['expect'])} 处)")
        with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(text)

    print("OK: master/Qt5 汉化补丁全部应用成功")
    print("提示: 若编译报错，用 *.orig 还原:  for f in *.orig; do mv \"$f\" \"${f%.orig}\"; done")


if __name__ == "__main__":
    main()
