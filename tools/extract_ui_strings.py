# -*- coding: utf-8 -*-
"""结构化提取 Tab 里的 UI 文案：
1) 控件构造调用 ( :XxxControl(...) / new("XxxControl"):XxxControl(...) ) 里的顶层字符串参数
2) DrawString / AddLine 的文本参数
3) label = "..." 赋值
跳过 {} 锚点表、嵌套 ()、颜色码常量，只保留真正会显示的文本。
"""
import re, sys, os, collections

CTRL_RE = re.compile(r':\w*Control\s*\(')
DRAW_RE = re.compile(r'\b(?:DrawString|DrawStringWidth)\s*\(')
ADDLINE_RE = re.compile(r'\bAddLine\s*\(')
STR_START = re.compile(r'"((?:\\.|[^"\\])*)"')

ANCHOR_WORDS = {'TOPLEFT','TOPRIGHT','BOTTOMLEFT','BOTTOMRIGHT','TOP','BOTTOM','LEFT','RIGHT',
                'CENTER','TOPRIGHT_X','RIGHT_X','TOP_X','CENTER_X','INSET','OUTSIDE','VAR','VAR BOLD',
                'FIXED','FONTIN','FONTIN SC','NORMAL','TRUE','FALSE'}
EXCLUDE_EVENTS = {'KeyDown','KeyUp','MouseDown','MouseUp','MouseMove','MouseWheel','Occurred',
                  'Click','Hover','Focus','Blur','Char','LeftClick','RightClick','ENTER','ESCAPE',
                  'LEFT','RIGHT_X','TOPLEFT','CENTER_X','OUTSIDE','INSET'}

def clean(s):
    return s.replace('\\"','"').replace('\\n',' ').replace('\\t',' ').replace('\\r',' ')

def top_level_strings(src, start):
    """从 src[start:] 解析括号内容，返回顶层的字符串字面量（跳过嵌套 {} () 与函数调用参数）。"""
    i = start
    depth_curly = 0
    depth_paren = 0
    results = []
    n = len(src)
    while i < n:
        c = src[i]
        if c == '"':
            m = STR_START.match(src, i)
            if m:
                if depth_curly == 0 and depth_paren == 0:
                    results.append(clean(m.group(1)))
                i = m.end()
                continue
        elif c == '{':
            depth_curly += 1
        elif c == '}':
            depth_curly = max(0, depth_curly - 1)
        elif c == '(':
            depth_paren += 1
        elif c == ')':
            if depth_paren == 0 and depth_curly == 0:
                break  # 结束调用
            depth_paren = max(0, depth_paren - 1)
        elif c == "'":
            # 单引号字符/字符串，简单跳过
            j = i + 1
            while j < n and src[j] != "'":
                j += 2 if src[j] == '\\' else 1
            i = j + 1
            continue
        i += 1
    return results

def keep(s):
    if len(s) < 2 or len(s) > 60:
        return False
    if s in ANCHOR_WORDS or s in EXCLUDE_EVENTS:
        return False
    # 颜色码常量引用之后的部分
    if re.fullmatch(r'\^x[0-9A-Fa-f]{6}', s):
        return False
    if not re.search(r'[A-Za-z]{2,}', s):
        return False
    if re.search(r'[/\\]|\.lua|\.txt|%[sdifqx]|function|self\.|==|\.\.', s):
        return False
    # 数据 key 风格
    if ' ' not in s and re.fullmatch(r'[a-z][A-Za-z0-9_]*', s):
        return False
    return True

def main():
    files = sys.argv[1:]
    entries = collections.defaultdict(lambda: [0, set()])
    for path in files:
        txt = open(path, encoding='utf-8', errors='ignore').read()
        calls = []
        for pat in (CTRL_RE, DRAW_RE, ADDLINE_RE):
            for m in pat.finditer(txt):
                calls.append(m.end() - 1)
        for pos in calls:
            for s in top_level_strings(txt, pos):
                if keep(s):
                    entries[s][0] += 1
                    entries[s][1].add(os.path.basename(path))
        # label = "..." 直接赋值
        for m in re.finditer(r'\blabel\s*=\s*"((?:\\.|[^"\\])*)"', txt):
            s = clean(m.group(1))
            if keep(s):
                entries[s][0] += 1
                entries[s][1].add(os.path.basename(path))
    items = sorted(entries.items(), key=lambda kv: (-len(kv[1][1]), -kv[1][0], kv[0].lower()))
    print('# 去重候选 %d 条' % len(items))
    for s, (n, fs) in items:
        print('%3d  %-42s  <%s>' % (n, s, ','.join(sorted(fs))))

if __name__ == '__main__':
    main()
