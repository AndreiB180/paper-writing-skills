# paper-writing-skills

两个 Claude Code skill，用来改论文和技术报告：

- **paper-revise**（改稿）：先定主线和两三个核心数，再选材删材、按概念重排骨架，然后才改句子，最后对账每个数和每句 claim。
- **paper-review-senior**（审稿）：用资深作者的眼光审稿，先问主线清不清、重点在哪、每个数经不经得起追问、图表该不该存在，再挑 AI 腔。输出按严重程度排好的问题清单。

两个 skill 配对使用，做“审 → 改 → 再审”的循环：

1. 用 paper-review-senior 起一个干净的子代理审稿，出问题清单；
2. 用 paper-revise 只改标了“必改、该改”的条目；
3. 改完跑数字比对（`numdiff.py`），再让一个新的子代理做“新事实检查”，把改稿时凭空多出来的条件、范围、因果说法挑出来删掉或标成待确认；
4. 换一个新子代理再审。剩下的必改都只有作者能答时停，最多三轮。

skill 正文是中文写的，主要针对英文论文和技术报告；中文报告的结构部分也适用，生物、医学论文和课程报告各有对应的说法。

这些规矩是在修改真实论文的过程中总结出来的。例子都换成了虚构的场景和数字。

## 安装

```bash
git clone https://github.com/AndreiB180/paper-writing-skills.git
mkdir -p ~/.claude/skills
cp -R paper-writing-skills/paper-revise paper-writing-skills/paper-review-senior ~/.claude/skills/
```

想用 `git pull` 跟着更新，就用链接代替复制：

```bash
ln -s "$PWD/paper-writing-skills/paper-revise" ~/.claude/skills/paper-revise
ln -s "$PWD/paper-writing-skills/paper-review-senior" ~/.claude/skills/paper-review-senior
```

脚本只要 Python 3 标准库。编译和看 PDF 要自己装 LaTeX（例如 `latexmk`），没有也能用。

## 目录

```
paper-revise/
  SKILL.md                  改稿流程：主张卡、选材表、骨架、句子、数字、claim 对账、压缩、检查、对抗审
  references/examples.md    改坏 → 改好的对照例子，按问题分节
  references/新事实检查.md   新事实检查的子代理提示和判完后的处理
  scripts/paper_lint.py     机器检查：反面立论、过程史、防御用语、强断言、表格用语、文件名进正文、相邻重复词等；可导出数字台账
  scripts/numdiff.py        改稿前后的数字比对：新出现的数、消失的数、出现次数变了的数
paper-review-senior/
  SKILL.md                  审稿的读法、检查项（A 主线 / B claim / C 数字图表 / D 行文）、不要提的意见、输出格式、换领域对照
```

脚本用法：

```bash
python3 paper-revise/scripts/paper_lint.py main.tex
python3 paper-revise/scripts/paper_lint.py main.tex --only D1,C5 --ledger 台账.csv
python3 paper-revise/scripts/numdiff.py main.before.tex main.tex
```

paper-revise 提到的中文句子层面的写作规范（zh-tech-writing）是另一个 skill，不在这个仓库里；没有它，按 paper-revise 第 4 步的规矩改中文句子即可。

## English

Two Claude Code skills for revising papers and technical reports.

- **paper-revise** fixes the storyline and the two or three headline numbers first, then cuts and reorders material by concept, then edits sentences, and finally checks every number and claim against the paper's own tables.
- **paper-review-senior** reviews a draft the way a senior author would: is the main line clear, where is the emphasis, does every number survive a follow-up question, does each table and figure need to exist, and only then the AI-sounding prose. It returns a ranked list of issues.

They are meant to run as a loop: review, revise, run the number diff and a fresh-facts check (a new subagent lists every condition, scope or cause the revision added that the original did not state), then review again with a new subagent. Stop when the remaining must-fix items can only be answered by the authors, or after three rounds.

The skill text is in Chinese. The skills target mainly English papers; the structural steps also apply to Chinese reports. The rules were distilled from revising real papers; all examples use invented settings and numbers.

Install: clone the repository, then copy or symlink `paper-revise` and `paper-review-senior` into `~/.claude/skills/` (commands above). The scripts need only the Python 3 standard library.

## License

MIT, see [LICENSE](LICENSE).
