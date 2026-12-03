#!/usr/bin/env python3
"""论文/报告的机器检查（LaTeX、Markdown、纯文本都能用）。只报可疑处，判断交给人。

用法:
  paper_lint.py main.tex                 # 全部检查
  paper_lint.py main.tex --only D1,C5    # 只跑某几项
  paper_lint.py main.tex --ledger out.csv  # 另外导出数字台账（每个数、所在句子、位置），供逐个填口径
  paper_lint.py main.tex --name MyModel  # 稿子里系统/方法的名字；以它为主语的强断言句也列进 B2

检查项编号和 paper-review-senior 的清单一致：
  A2 摘要/引言里的倍数和数字个数      A3 过程史用语        A4 小标题里的阶段编号
  B1 防御/自贬用语                   B2 需要对账的强断言词  C5 表格里的 vs/约等号/占位/单位混用
  D1 反面立论句式                    D2 对仗短句（可能是格言） D3 文件名/路径/配置键/提交号进了正文
  D4 连串连接词、重复出现 3 次以上的数  D5 相邻重复词（压缩时改坏的痕迹，如 every 3-layer layer）
  AI  常见 AI 词
"""
import re, sys, csv, argparse
from collections import Counter, defaultdict

def strip_tex_comments(t):
    out = []
    for ln in t.split('\n'):
        m = re.search(r'(?<!\\)%', ln)
        out.append(ln[:m.start()] if m else ln)
    return '\n'.join(out)

def sections(text):
    """返回 [(起始行号, 标题)]，用来给每条报告标位置。"""
    res = [(1, '(开头)')]
    for i, ln in enumerate(text.split('\n'), 1):
        m = re.match(r'\s*\\(?:sub)*section\*?\{(.*)', ln) or re.match(r'\s*(#{1,4})\s+(.*)', ln)
        if m: res.append((i, m.group(m.lastindex)[:60].rstrip('}')))
        if re.match(r'\s*\\abstract\{|\s*\\begin\{abstract\}', ln): res.append((i, 'Abstract'))
    return res

def where(secs, line):
    cur = secs[0][1]
    for ln, t in secs:
        if ln <= line: cur = t
    return cur

def sentences_with_lines(text):
    """粗切句子，带起始行号。"""
    out, buf, start = [], '', 1
    for i, ln in enumerate(text.split('\n'), 1):
        if not buf.strip(): start = i
        buf += ln + '\n'
        if not ln.strip():
            out.extend(_split(buf, start)); buf = ''
    out.extend(_split(buf, start))
    return out

def _split(par, start):
    res, off = [], 0
    for m in re.finditer(r'.+?(?:[.!?](?=\s|$)|[。！？]|$)', par, re.S):
        s = m.group(0)
        if s.strip():
            line = start + par[:m.start()].count('\n')
            res.append((line, ' '.join(s.split())))
    return res

CONTRAST = r"\b(rather than|instead of|whereas|as opposed to|in contrast to)\b|\bnot\b[^.;:]{1,80}\bbut\b|\bnever\b|不是[^。；]{1,40}而是|而不是|而非"
HISTORY = r"\b(our main (training )?run|main run|we (first |initially )?tried|initially|earlier (version|run|attempt)s?|legacy|previously|pilot run|in an earlier|was later replaced|we switched)\b|我们(先|起初|一开始)试|早先|旧版|最初的方案"
DEFENSIVE = r"\b(to (the best of )?our knowledge|we do not claim|we do not attempt|this is not to say|should not be (taken|interpreted)|preliminary|limited (evidence|scope)|it should be noted|it is worth noting)\b|初步尝试|仅供参考|有限的参考|并不声称|需要指出的是|值得注意的是"
CLAIM = r"\b(all|full|fully|entire|stable|stably|exactly|identical|first|only|no (published |existing |other |released )?(system|method|work|model)s?|significant(ly)?|state[- ]of[- ]the[- ]art|consistently|always|never degrades?|lossless|without (any )?loss|real[- ]time|above \d|below \d)\b|全部|完全|首个|首次|唯一|显著|稳定|无损|始终"
AIWORDS = r"\b(delve|crucial|pivotal|seamless(ly)?|notably|furthermore|moreover|in essence|underscore[sd]?|showcase[sd]?|leverag(e|es|ing)|landscape|holistic|paradigm|unlock|empower|realm|tapestry|meticulous(ly)?|comprehensive|robust(ly)?|key insight|it is important to)\b|至关重要|赋能|打通|落地|闭环|抓手|值得一提"
FILEISH = r"[\w\-]+\.(json|ya?ml|py|sh|md|pt|pth|ckpt|safetensors|txt|csv|ipynb|toml|cfg)\b|(?<![\w$\\])(?:[\w\-]+/){2,}[\w\-.]*|\b[a-z]+(?:_[a-z0-9]+){2,}\b|\b[0-9a-f]{7,40}\b(?=[^\d])|\b[a-z]+-[a-z]+-\d{3,4}\b|\\texttt\{[^}]*[_/.][^}]*\}"
STAGE_TITLE = r"\\(?:sub)*section\*?\{[^}]*(\bStage\s*\d|\(Stages?\s*\d|阶段\s*\d)|^#{1,4}.*(Stage\s*\d|阶段\s*\d)"
CONNECT = r"^(Moreover|Furthermore|Specifically|Therefore|Additionally|Notably|Importantly|In addition|As a result|Consequently)\b"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('file'); ap.add_argument('--only'); ap.add_argument('--ledger')
    ap.add_argument('--name', help='稿子里系统/方法的名字，句子以它为主语时也按强断言对账')
    a = ap.parse_args()
    subj = r'\b(we|our|本文|我们' + ('|' + re.escape(a.name) if a.name else '') + r')\b'
    raw = open(a.file, encoding='utf-8').read()
    text = strip_tex_comments(raw) if a.file.endswith('.tex') else raw
    secs = sections(text); sents = sentences_with_lines(text)
    only = set(a.only.split(',')) if a.only else None
    hits = defaultdict(list)
    def add(code, line, msg):
        if not only or code in only: hits[code].append((line, where(secs, line), msg))

    in_table = False; table_start = 0; table_units = set()
    lines = text.split('\n')
    for i, ln in enumerate(lines, 1):
        if re.search(STAGE_TITLE, ln): add('A4', i, ln.strip()[:120])
        if re.search(r'\\begin\{(tabular|tabularx|longtable)', ln): in_table, table_start, table_units = True, i, set()
        if in_table:
            if re.search(r'\bvs\.?\b|\bversus\b', ln, re.I): add('C5', i, '表格里有 vs：' + ln.strip()[:100])
            if re.search(r'\\approx|≈|\$\\sim\$|~\s*\d', ln): add('C5', i, '表格里有约等号：' + ln.strip()[:100])
            if re.search(r'\\pend|\\tbd|\\est\b|TBD|TODO|\?\?|\bXX\b', ln): add('C5', i, '表格里有占位：' + ln.strip()[:100])
            for u in re.findall(r'\d\s*\\?,?\s*(ms|s)\b', ln): table_units.add(u)
            if re.search(r'\\end\{(tabular|tabularx|longtable)', ln):
                in_table = False
                if {'ms', 's'} <= table_units: add('C5', table_start, '同一张表里 ms 和 s 混用')

    for line, s in sents:
        low = s
        if re.search(CONTRAST, low, re.I): add('D1', line, s[:200])
        if re.search(HISTORY, low, re.I): add('A3', line, s[:200])
        if re.search(DEFENSIVE, low, re.I): add('B1', line, s[:200])
        m = re.search(CLAIM, low, re.I)
        if m and re.search(r'\d', low): add('B2', line, f'[{m.group(0)}] ' + s[:200])
        elif m and re.search(subj, low, re.I) and m.group(0).lower() not in ('all', 'only', 'first'):
            add('B2', line, f'[{m.group(0)}] ' + s[:200])
        for w in set(x.group(0) for x in re.finditer(AIWORDS, low, re.I)): add('AI', line, f'[{w}] ' + s[:160])
        f = re.search(FILEISH, s)
        if f and not re.search(r'\\(cite|ref|label|input|includegraphics|url|href)', s[max(0, f.start()-30):f.start()]):
            add('D3', line, f'[{f.group(0)}] ' + s[:180])
        if re.match(CONNECT, s): add('D4', line, '连接词开头：' + s[:120])
        parts = [p.strip() for p in re.split(r';|；', s)]
        if len(parts) == 2 and all(3 <= len(p.split()) <= 12 for p in parts) and not re.search(r'\d', s):
            add('D2', line, '对仗短句？ ' + s[:160])

    # A2：摘要和引言里的倍数和数字
    absintro = []
    for line, s in sents:
        w = where(secs, line).lower()
        if (w.startswith('abstract') or 'introduction' in w or w.startswith('(开头)') or '引言' in w or '摘要' in w) \
                and not re.match(r'\\caption|\\begin\{(figure|table)', s):
            absintro.append((line, s))
    nums = [(l, s) for l, s in absintro if re.search(r'\d', s)]
    MULT = r'(\d+(?:\.\d+)?)\s*(?:\$?\\times\$?|×|倍)(?![\$\s\\,~]*(?:H\d|RTX|A100|GPU|V100|L40|GB\d|\d{3,}|[A-Z]))'
    mult = [(l, s) for l, s in absintro if '&' not in s and re.search(MULT, s)]
    vals = sorted(set(v for _, s in mult for v in re.findall(MULT, s)), key=float)
    nmult = len(vals)
    persec = defaultdict(set); secline = {}
    for line, s in sents:
        if '&' in s: continue
        sec = where(secs, line)
        for v in re.findall(MULT, s): persec[sec].add(v); secline.setdefault(sec, line)
    for sec, vs in persec.items():
        if len(vs) >= 5 and not (sec.lower().startswith('abstract') or 'introduction' in sec.lower()):
            add('A2', secline[sec], f'「{sec}」一节正文里有 {len(vs)} 个不同的倍数 {sorted(vs, key=float)}——读者记不住，挑出这一节要说的一两个')
    if nmult > 3: add('A2', mult[0][0] if mult else 1, f'摘要+引言里有 {nmult} 个不同的倍数 {vals}（建议全文只讲 2–3 个核心数）')
    # D4：同一个数出现 3 次以上
    allnums = Counter()
    numpos = defaultdict(list)
    for line, s in sents:
        for n in re.findall(r'(?<![\w.{])(\d+(?:\.\d+)?)\s*(?:\\,)?\s*(\$?\\times\$?|×|s|ms|GB|GiB|%|\\%|fps|k|B)\b', s):
            key = n[0] + n[1].replace('$', '').replace('\\times', '×')
            if n[0] in ('1', '2', '3', '4', '0'): continue
            allnums[key] += 1; numpos[key].append(line)
    for k, c in allnums.most_common():
        if c >= 3: add('D4', numpos[k][0], f'{k} 出现 {c} 次（行 {", ".join(map(str, numpos[k][:8]))}）——确认每处都必要、口径一致')

    # D5：相邻重复词。精简句子时最容易留下这种痕迹，审稿盲测里不带 skill 的审稿和早期版本的审稿 skill 都没看出来，专门加了逐句检查也只抓到一半，交给机器查。
    for i, l in enumerate(text.split('\n'), 1):
        for m in re.finditer(r'(?<![\\\w])([A-Za-z]{2,})\b[ ~-]+\1\b|(的的|了了|是是|在在|和和)', l, re.I):
            add('D5', i, '重复词「' + l[max(0, m.start() - 25):m.end() + 10].strip() + '」——是不是改句子时改坏了')

    order = ['A2', 'A3', 'A4', 'B1', 'B2', 'C5', 'D1', 'D2', 'D3', 'D4', 'D5', 'AI']
    names = {'A2': '数字太多', 'A3': '过程史', 'A4': '阶段编号当标题', 'B1': '防御/自贬', 'B2': '强断言，要到表里对账',
             'C5': '表格用语', 'D1': '反面立论', 'D2': '对仗短句', 'D3': '文件名/配置进正文', 'D4': '连接词连串/数字重复', 'D5': '相邻重复词', 'AI': 'AI 常用词'}
    for code in order:
        if not hits[code]: continue
        print(f'\n## {code} {names[code]}（{len(hits[code])} 处）')
        for line, sec, msg in hits[code][:40]: print(f'  L{line} [{sec}] {msg}')
        if len(hits[code]) > 40: print(f'  …… 另有 {len(hits[code]) - 40} 处')
    print('\n合计：' + '，'.join(f'{c} {len(hits[c])}' for c in order if hits[c]))

    if a.ledger:
        with open(a.ledger, 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['行', '位置', '数', '句子', '模型/版本', '硬件或样本', '条件/范围', '出处（表/图/日志）'])
            for line, s in sents:
                for m in re.finditer(r'(?<![\w.{])\d+(?:[.,]\d+)*\s*(?:\\,)?\s*(?:\$?\\times\$?|×|s|ms|GB|GiB|%|\\%|fps|k|B|px|dB)?', s):
                    tok = m.group(0).strip()
                    if re.fullmatch(r'\d', tok) or re.fullmatch(r'(19|20)\d\d', tok): continue
                    w.writerow([line, where(secs, line), tok, s[:300], '', '', '', ''])
        print(f'数字台账已写到 {a.ledger}')

if __name__ == '__main__':
    main()
