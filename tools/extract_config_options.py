# -*- coding: utf-8 -*-
"""提取 ConfigOptions.lua 里 label / tooltip / section 字段的静态字符串字面量。
支持单引号、双引号、长括号 [[...]]。排除 var（内部变量名）与非文案值。"""
import re, sys, collections

# 字段：label / tooltip / section / name（var 不翻译）
FIELD = re.compile(r'\b(label|tooltip|section|name)\s*=\s*')

def read_string(src, i):
    """从位置 i 读一个 Lua 字符串字面量，返回 (内容, 结束位置) 或 None。"""
    n = len(src)
    if i >= n:
        return None
    # 长括号 [[ ... ]] 或 [=[ ... ]=]
    if src[i] == '[':
        m = re.match(r'\[(=*)\[', src[i:])
        if m:
            eq = m.group(1)
            close = ']' + eq + ']'
            start = i + m.end()
            end = src.find(close, start)
            if end < 0:
                return None
            return src[start:end], end + len(close)
        return None
    # 普通引号
    q = src[i]
    if q not in ('"', "'"):
        return None
    j = i + 1
    buf = []
    while j < n:
        c = src[j]
        if c == '\\':
            # 转义：保留转义后语义（\n -> 换行等）
            nxt = src[j+1] if j+1 < n else ''
            mp = {'n':'\n','t':'\t','r':'\r','"':'"',"'":"'",'\\':'\\'}
            buf.append(mp.get(nxt, nxt))
            j += 2
            continue
        if c == q:
            return ''.join(buf), j + 1
        buf.append(c)
        j += 1
    return None

def ok(s, field):
    if not s or not s.strip():
        return False
    if len(s) > 400:  # 过长的整段说明单独处理
        return False
    if field == 'name':
        return False
    # 排除纯颜色码 / 数值 / 内部 key
    if re.fullmatch(r'\^x[0-9A-Fa-f]{6}|\^[\w]|[-+0-9%.]+', s.strip()):
        return False
    if not re.search(r'[A-Za-z]', s):
        return False
    return True

def main():
    path = sys.argv[1]
    src = open(path, encoding='utf-8', errors='ignore').read()
    entries = collections.OrderedDict()
    for m in FIELD.finditer(src):
        field = m.group(1)
        if field == 'var':
            continue
        r = read_string(src, m.end())
        if not r:
            continue
        s, _ = r
        s = s.replace('\r', '')
        if ok(s, field):
            entries.setdefault(s, [field, 0])[1] += 1
    print('# 去重候选 %d 条' % len(entries))
    for s, (field, n) in entries.items():
        if field == 'tooltip' and '\n' in s:
            # AddLine 按 \n 拆行绘制，逐行作为独立 key
            for ln in s.split('\n'):
                ln = ln.strip('\r')
                if ln.strip() and re.search(r'[A-Za-z]{2,}', ln):
                    print('%-8s x%-3d | %s' % (field+'-line', n, ln))
        else:
            disp = s.replace('\n', ' ⏎ ')
            print('%-8s x%-3d | %s' % (field, n, disp))

if __name__ == '__main__':
    main()
