# 改坏 → 改好：对照例子

原例都是一份未公开技术报告里的真句子：前一句是被批评或被改掉的版本，后一句是资深作者亲手改的，或者他认可的终版。这里每一对都换成了虚构的场景和数字（流式语音合成、蛋白结构预测、机械臂控制、区域天气预报），毛病和改法照原样保留。系统、模型、数据集的名字都是泛称（the base model、our model、Benchmark B），不对应真实产品。部分对照没放进来，留作改稿 skill 的盲测题。

## 1. 正面陈述，不写翻案句

```
前：These steps let the base model fold a chain domain by domain; two more changes make it fit and finish fast on a
    single workstation, and both are built into training instead of being applied as post-processing.
后：Two further changes are what make a single workstation enough, and both are trained into the model at the stages
    where they are needed.
```
```
前：The grasp labels come from the recorded joint encoders, never from the commanded trajectory. A robot arm does not
    follow commands exactly, so training on the commands would teach the policy to ignore the contact.
后：We recover the executed trajectory from the joint encoders with a forward-kinematics model, contact detection and
    a global smoothing pass.
```
```
前：The base model synthesizes whole utterances bidirectionally in 64 passes without speaker input.
后：The base model synthesizes whole utterances bidirectionally in 64 passes from the text and a reference recording.
```

## 2. 开头说为什么有用；小节首句说还剩什么问题；决定后面跟原因

```
后（引言首句，新加）：Most synthesized speech is wanted as a stream: words that start playing before the sentence is
    finished, that follow the speaker's tone, produced quickly on the device a listener already holds.
```
```
前：Training on expert-state inputs in Stages 1--3 lets errors accumulate at deployment when actions condition on the
    policy's own past states.
后：Every stage so far fed the policy states from expert demonstrations. On the real robot, each action starts from
    where the policy's own earlier actions left the arm, and an early slip can carry through the whole task.
```
```
前：Stage 5 samples crop sizes from {256, 320, 512, 640} residues per example and trains on chains up to 640 residues
    (≈two domains), …
后：Stage 5 extends to long chains with mixed crop sizes: training only at 256 residues would cap how long a chain
    inference can handle, while always training at 640 residues would waste compute on the short chains where most of
    the benchmark lives. Each example's crop size is therefore sampled from {256, 320, 512, 640} residues, …
```

## 3. 摘要说白话，方法里术语配一句白话，公式只是在重述一句话的就换成这句话

```
前：The base model is a 14B non-autoregressive model that synthesizes speech together with background ambience at a
    quality smaller models do not reach, but it synthesizes offline: it decodes a whole utterance bidirectionally in
    about 40 refinement passes, it accepts no prosody input, and its 28 GB of FP16 weights do not fit in a phone's memory.
后：The base model … synthesizes speech together with background ambience at a quality that smaller models cannot
    match, but it works offline: it reads the whole sentence before speaking, … and its 28 GB of weights do not fit in
    a phone's memory.
```
```
前：Learned rank-64 projections with GELU and relative-position encodings form Q_pair, K_pair over all residue-pair
    features Z_ij; their output is added to the trunk state H, scaled by the per-residue norm of H and a learned
    residue-wise sigmoid gate g:  （后面跟一个公式）
后：A rank-64 branch summarizes every residue pair in the background and adds the summary back through a learned
    per-residue gate, so distant parts of the chain still inform each residue in compressed form.
```
```
前（初稿，Stage 3）：Online trajectory optimization (~60 iterations per step) is too slow for closed-loop control at
    250 Hz, so Stage 3 compresses planning to a single forward pass using imitation-based policy distillation. We
    discretize each joint's action range into 21 bins. […] Two choices in this setup matter. First, … Second, the
    discrete formulation avoids the second-order derivatives required by differentiable planners, …
后（终版）：\textbf{Stage 3: one pass per control step.} The Stage-2 policy tracks the target, but each control step
    still costs 60 iterations of trajectory optimization. Stage 3 cuts that to a single pass with policy distillation,
    where a slow optimizing teacher teaches a fast network student to output the same action directly.
```

## 4. 按概念组织；阶段编号只当索引

```
前：Stage 1 teaches the model to speak incrementally (Section 2.1); Stages 2--3 teach it to look ahead less, ahead of
    Stage 4's cut from ≈40 decoding passes per segment to 3 (Sections 2.2 and 2.3); Stages 5--6 let the model practice
    on its own output in the low-bit format it ships in, and stretch utterances to 90 s (Sections 2.4 and 2.5).
后：The base model first learns to take a speaker reference and to synthesize causally, segment by segment. Limited
    look-ahead then teaches it to read only the next few words of text, while it still refines each segment in many
    passes. Few-pass distillation cuts each segment from 40 decoding passes down to 3. Training on its own rollouts
    lets the model practice on its own output, in the low-bit format it ships in, and mixed-length rollouts finally
    stretch synthesis to 90 seconds.
```
小标题从 `Stage 1: Speaker following with joint ambience` …… `Stage 6: …`（六个平铺），先改成带括号阶段号的故事化标题 `Limited Look-Ahead, Taught Before the Pass Cut (Stage 3)`，最后定为方法名：
```
\subsection{Speaker Conditioning and Causal Synthesis}
\subsection{Limited Look-Ahead on the Multi-Pass Model}
\subsection{Few-Pass Distillation}
\subsection{Training on Own Rollouts with Low-Bit Weights}
\subsection{Mixed-Length Rollouts to 90 Seconds}
```
段首标签把编号和概念名配成一对：`\textbf{Stage 1: speaker conditioning.}`、`\textbf{Stage 5: low-bit weights train in.}`。

## 5. 一个理由，正面的；不拿失败史当论据

```
前（初稿，Stage 4）：… Pruning during on-robot fine-tuning lets the student learn to tolerate the missing channels on
    its own trajectories, under the tracking objective it is already trained with. An earlier, separate pruning pass,
    which trained a pruned one-pass policy to match its own dense outputs with an L2 loss, made the gripper hesitate.
    Both the encoder and the action head keep half their channels because sparser heads are fragile: applied after
    training to a Stage-4 checkpoint, they dropped the object after 40--70 s of a 3-minute task.
后（终版）：\textbf{Stage 4: pruning trains in.} The one-pass student is the policy that ships, so pruning enters with
    the first on-robot rollouts: …
```
```
前（初稿，Stage 1 第二段，挂了一串 pilot 数字）
后（终版）：Side-chain prediction trains jointly from Stage 1 on, because adapting a model on backbone-only targets
    degrades the base model's side-chain accuracy.
    （支撑数字挪到附录一句：attaching a backbone-trained adapter raises the base model's side-chain error by 9--35%.）
```

## 6. 引言和贡献：讲“它学会了什么”“加速放在哪一步、为什么”，不讲参数和工程卫生

```
前（初稿引言）：Our model meets the three requirements through a five-stage post-training curriculum. Each stage
    changes one property of the model and initializes the next; … The 9B base stays frozen throughout, and training
    touches only low-rank adapters: a rank-72 LoRA (~0.31B parameters), the regional projections and gates from
    Stage 2, and from Stage 4 a second (coarse-grid) copy of both. The trainable discriminator of Stages 3--5 is a
    separate LoRA on frozen base weights.
前（初稿贡献）：ds-regional-40k, open-sourced. 40k regional cases in 12 balanced weather regimes, with re-gridded
    station labels and a preprocess-once data contract verified by checksums on every node.
后（终版引言）：To build it, we keep the 9B base frozen and train only \textbf{small add-on adapters}, in five stages
    that each continue where the last stopped. The first stages teach the model to take station observations as input
    and to forecast temperature and rainfall together, on 40k cases simulated by the base model itself, whose station
    readings we recover from the gridded fields. Next it learns to forecast hour by hour: each step reads the initial
    state, the terrain and at most three earlier hours …
后（终版贡献）：\textbf{A unified acceleration framework for hourly regional forecasting.} Coarse-grid attention and
    quantization are stages of the forecasting pipeline, each placed where hourly forecasting makes it learnable: …
```

## 7. 数字：少、加粗、带口径；派生倍数删掉

```
前：… faster than the base model decoding the same sentence bidirectionally in 64 passes; against full-precision
    inference of the same model, limited look-ahead and low-bit weights together give \textbf{1.63×}. On a single laptop
    GPU, the engine returns the first audio of a 12-word (3.7 s) sentence in \textbf{0.41 s} including the
    vocoder---\textbf{2.35×} faster than 3-pass FP16 and \textbf{14.8×} faster than the 40-pass baseline.
后：… faster than the base model decoding the same sentence bidirectionally in 64 passes. On a single laptop GPU, the
    engine returns the first audio of a 12-word (3.7 s) sentence in \textbf{0.41 s} including the vocoder,
    \textbf{2.35×} faster than 3-pass FP16.
```
最后资深作者定的是全文只讲三组：笔记本显卡上一句话的首段延迟、手机上一句话的首段延迟、手机上连续合成 90 s 的总耗时。其余速度数都删了。

## 8. 口径和局限：写进主张句或 Setup，各写一次，不另起一段“我们还没做到”

```
前（初稿，Limitations 一整段）：… do not yet cover … （把中间阶段模型、旧硬件旧数、单样本、随机初始化权重全堆在一起）
后（终版 Setup）：The onboard measurements run the Stage-3 one-pass policy with randomly initialized adapter weights and
    load-time weight packing.
后（终版摘要主张句）：on the arm's onboard computer without a discrete GPU, a 3-minute pick-and-place episode of the
    Stage-3 policy runs closed-loop end to end at \textbf{185 Hz}
```

## 9. claim 对账：定稿前交叉挑出的问题怎么改

```
前：No published system does all four: speaks while reading, keeps the full voice quality, handles mixed languages,
    and runs on a phone a person already owns.
后：No system in Table 2 combines all four: incremental synthesis, the base model's full 14B voice, mixed-language
    input, and a phone a person already owns.
```
```
前：… four times the training episode length, with grasp success, tracking error and joint torque stable across the
    four 45 s segments.
后：… four times the training episode length; over 27 held-out episodes, tracking error and grasp success worsen
    slightly from the first to the last 45 s segment, and no episode drops the object or stalls.
```
```
前：Fine-tuning thus sees exactly the numerics the deployed controller runs, and the policy learns to tolerate its own
    quantization error on its own trajectories.
后：Fine-tuning thus sees the numerics the onboard chip runs natively, and the policy learns to tolerate its own
    quantization error on its own trajectories; the desktop GPUs used for evaluation emulate these numerics in software.
```
```
新加（结果节）：On Benchmark B, our model trails the base-model row on all five voice-quality metrics.
```
共同点：
- 定位不撤，“all four”还在，只是把范围限定到表；
- 形容词换成测到的方向和计数；
- 限定紧贴在被挑的那句里。

## 10. 结论：配方细节压成一条线，“还没做到”改成正面的下一步

```
前：… Pair pruning, exact over about 15% of residue pairs, is adapted before single-pass distillation, and low-bit
    quantization-aware training enters together with self-recycling training. […] on these workstation cards chain
    length and memory, rather than arithmetic, are the binding constraints. Folding whole complexes on a single
    workstation remains future work; …
后：Our pipeline turns the base model, an offline structure predictor that needs a GPU cluster, into a model that folds
    long chains domain by domain on one workstation. The base weights stay frozen; everything the model learns lives in
    small adapters, trained in stages that move from domain-aware folding, through pair pruning and single-pass
    distillation, to self-recycling training that reaches 640-residue chains.
    \subsection{Future Work} This report focuses on fast structure prediction on a single workstation. … our next step
    is a pipeline that folds whole multi-chain complexes and updates interactively as the user edits the sequence.
```

## 11. 资深作者批评时说的话（大意，用来判断“像不像他会骂的”）

- 这一块写得太 AI 了，看不太懂；东西一大堆，没有重点。我们最想说的就重点讲，杂七杂八的不用讲那么多。翻成中文读都抓不住重点。
- 老喜欢先说一个东西，再说“而不是什么什么”。就正面去讲。篇幅还能再浓缩，大概一句话就把这件事说清楚：先一个小标题，后面紧接一句话说做了啥，这样就很干练。
- 附录里有很多 AI 读文件读出来、带着文件名的客观叙述，都要改成作者口吻的主观叙述。
- 为什么要拿那个系统当基线？我们和它不是一个赛道。技术报告和发论文不一样。
- 那张表没必要把每个阶段的推理情况都列出来，前面已经有各组件加速比的图了。
- 同一张表里，一种硬件报的是核心模块时间和显存峰值，另一种报的却是别的指标，为什么不一样？“vs” 这种词别写进表格，太口语。
- 那张表的端到端时间是怎么算出来的？中间还有好几个组件，不可能只多出一点点。
- 让 AI 把这几个问题的逻辑 high-level 地写进文章，不然别人看不懂。
- 其实核心就三条，其余乱七八糟的数据都删了吧，我们自己都看不明白，别人更看不明白。
- 帮我删掉没用的、前后重复的、冗余的措辞；每段最后一行尽量别只剩一两个词；排版尽量让正文每一页都有一张漂亮的图。
- 写进文章的东西得核对好，不能乱七八糟，最后被人一问三不知。关键是逻辑和主线要清晰。
- 定稿前对一批交叉挑出的错，他逐条批的处理方式：有的不管，有的加防御性文字，有的加限制文字，有的弱化 claim，有的把 setting 讲清楚，有的照审稿人说的改。
