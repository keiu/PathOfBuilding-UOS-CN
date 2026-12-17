# -*- coding: utf-8 -*-
"""用 poedb Modifiers 中英文页面补译物品词缀。

页面：https://poedb.tw/us/Modifiers 与 https://poedb.tw/cn/Modifiers
两页条目顺序一致，按行配对；只补本地词典仍无中文译文的词条。
写入 src/Modules/I18n/zh_CN/StatDescriptionsMain.lua（物品词缀通用词典）。
"""
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_stat_descriptions import lua_escape, unescape
from i18n_dict import ROOT, DICT_DIR

US = os.path.join(os.path.dirname(__file__), '_poedb_mod_us.html')
CN = os.path.join(os.path.dirname(__file__), '_poedb_mod_cn.html')
I18N = os.path.join(ROOT, 'src', 'Modules', 'I18n.lua')
DICT = os.path.join(DICT_DIR, 'StatDescriptionsMain.lua')
HAN = re.compile(r'[\u4e00-\u9fff]')


def parse_mods(path):
    """提取 explicitMod 文本，正确处理嵌套 span 与 <br>。"""
    src = open(path, encoding='utf-8', errors='replace').read()
    out = []
    for m in re.finditer(r'<span class="explicitMod">', src):
        i, depth, buf = m.end(), 1, []
        while i < len(src) and depth:
            st = re.search(r'<span[^>]*>|</span>|<br\s*/?>', src[i:])
            if not st:
                break
            tok = st.group(0)
            buf.append(src[i:i + st.start()])
            if tok == '</span>':
                depth -= 1
            elif tok.startswith('<span'):
                depth += 1
            else:
                buf.append('\n')
            i += st.end()
        out.append(html.unescape(re.sub('<[^>]+>', '', ''.join(buf))).strip())
    return out


def load_local_dict():
    """按 I18n.lua 的加载顺序合并词典，后者覆盖前者。"""
    core = open(I18N, encoding='utf-8').read()
    block = re.search(r'local DICT_MODULES = \{(.*?)\}', core, re.S).group(1)
    names = re.findall(r'DICT_PREFIX \.\. "([^"]+)"', block)
    out = {}
    for name in names:
        path = os.path.join(DICT_DIR, name + '.lua')
        if not os.path.exists(path):
            continue
        text = open(path, encoding='utf-8').read()
        for k, v in re.findall(r'^\s*\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"', text, re.M):
            out[unescape(k)] = unescape(v)
    return out


def main():
    en, zh = parse_mods(US), parse_mods(CN)
    if len(en) != len(zh):
        raise RuntimeError('中英文页面条目数不一致: %d / %d' % (len(en), len(zh)))
    local = load_local_dict()
    add = {}
    for a, b in zip(en, zh):
        # 页面尾部混入了 poedb 的调试说明文字，不是实际词缀
        if 'spawn weights' in a.lower() or 'Result for' in a:
            continue
        if not a or not HAN.search(b):
            continue
        if HAN.search(local.get(a, a)):
            continue
        add.setdefault(a, b)

    text = open(DICT, encoding='utf-8').read()
    existing = {unescape(k) for k in re.findall(
        r'^\s*\["((?:[^"\\]|\\.)*)"\]\s*=', text, re.M)}
    new_keys = sorted(k for k in add if k not in existing)
    replace_keys = sorted(k for k in add if k in existing)

    pat = re.compile(r'^(\t\["((?:[^"\\]|\\.)*)"\]\s*=\s*")((?:[^"\\]|\\.)*)(",\s*)$', re.M)
    count = [0]

    def repl(m):
        k = unescape(m.group(2))
        if k not in replace_keys:
            return m.group(0)
        count[0] += 1
        return m.group(1) + lua_escape(add[k]) + m.group(4)

    text = pat.sub(repl, text)
    if new_keys:
        lines = ['\t-- 词缀译名：poedb.tw/us|cn/Modifiers 中英文页面配对']
        lines += ['\t["%s"] = "%s",' % (lua_escape(k), lua_escape(add[k])) for k in new_keys]
        idx = text.rfind('\n}\n')
        if idx < 0:
            raise RuntimeError('找不到词典结尾标记')
        text = text[:idx] + '\n' + '\n'.join(lines) + text[idx:]

    with open(DICT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    print('poedb 对照条目: %d，本地未译: %d，替换: %d，新增: %d'
          % (len(en), len(add), count[0], len(new_keys)))


if __name__ == '__main__':
    main()
