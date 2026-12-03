#!/usr/bin/env python3
"""改稿前后的数字比对：改稿只能删数、不能凭空多出数或改数。

用法: numdiff.py 改前.tex 改后.tex
输出三类：改后新出现的数（最要紧：要么是改错了，要么要说出处）、改后消失的数（确认是有意删的）、
出现次数变化的数（只列出来看一眼）。LaTeX 注释、\\ref/\\cite/\\label 里的数字不算。
"""
import re, sys
from collections import Counter

def nums(path):
    t = open(path, encoding='utf-8').read()
    t = '\n'.join(re.sub(r'(?<!\\)%.*', '', ln) for ln in t.split('\n'))
    t = re.sub(r'\\(ref|eqref|cite\w*|label|input|include\w*|url|href|setlength|vspace|hspace|tabcolsep|arraystretch)\*?(\[[^\]]*\])?\{[^}]*\}', ' ', t)
    t = re.sub(r'\{,\}', ',', t)
    c = Counter()
    for m in re.finditer(r'(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?', t):
        v = m.group(1).replace(',', '') + ('.' + m.group(2) if m.group(2) else '')
        if len(v) == 1: continue          # 单个数字太常见（章节号、步数），不比
        c[v] += 1
    return c

a, b = nums(sys.argv[1]), nums(sys.argv[2])
new = sorted(set(b) - set(a), key=lambda x: float(x))
gone = sorted(set(a) - set(b), key=lambda x: float(x))
print(f'改后新出现的数（{len(new)} 个，逐个确认出处）：')
print('  ' + ', '.join(new) if new else '  无')
print(f'改后消失的数（{len(gone)} 个，确认是有意删的）：')
print('  ' + ', '.join(gone) if gone else '  无')
chg = [(k, a[k], b[k]) for k in sorted(set(a) & set(b), key=lambda x: float(x)) if a[k] != b[k]]
print(f'出现次数变了的数（{len(chg)} 个）：')
print('  ' + ', '.join(f'{k}:{x}→{y}' for k, x, y in chg[:60]) if chg else '  无')
sys.exit(1 if new else 0)
