# Unspoken · Human Decision Challenge 实验材料 v1

Claude 起草，2026-12-03，按 CC 和 ChatGPT 的要求。这份取代之前的可用性测试材料（`unspoken_usability-test-kit_v1.md`）：可用性测试里最关键的问题已并入，参与者只需来一次。

**定位**：小范围、自愿的形成性测试。不是临床研究，不涉及患者，不收集任何人的健康信息。结果只能写成"形成性证据"，不能写成临床有效性或照护者获益。

---

## 一、给 CC 的执行说明（中文）

**要回答的问题**：照护者时间有限时，用 Unspoken 的排序和证据说明，和只看原始记录相比，人能不能**选中更多真正出了错的活动**，能不能**正确理解传感器能说明什么、不能说明什么**，会不会产生**虚假的安全感**。

**设计**：每位参与者两种条件都做（先后顺序轮换），用两套不同但相当的案例：
- **对照（Without Unspoken）**：10 次已完成的活动，只给任务名、用时、原始传感器事件（附文档里记载的传感器位置）。顺序随机。自己选、自己看。
- **干预（With Unspoken）**：另外 10 次活动，按冻结的"任务＋用时"排序，每条附一句确定性的证据说明，以及"无法确认"的提示。
- 两种条件下都只能"回顾"其中 **3 次**，模拟照护者时间有限。

**找谁**：3–5 位成年人，最好有 1–2 位照顾过家里老人。不需要懂技术。不找患者本人。

**每人时长**：约 30 分钟（介绍 5 分钟，两种条件各约 10 分钟，问题和揭晓 5 分钟）。

**顺序轮换**：P1、P3、P5 先做对照再做干预；P2、P4 先做干预再做对照。案例集也轮换：一半人对照用 A 套、干预用 B 套，另一半反过来（见第六部分的分配表）。

**你要做的**：
1. 找人，约时间。
2. 让 Claude Code 按第七部分生成两套案例材料和答案（答案文件你自己保管，测试时不给参与者看）。
3. 照第三、四部分的主持稿执行，在第五部分的表上记录。
4. 测完把表交给 Claude，汇总和写法由 Claude 按第八部分来做。

**不要做**：提示正确答案；解释排序是怎么来的（干预材料里写了什么就是什么）；测试前让参与者看答案；为了结果好看重新挑案例。

**数据**：只用开发集的真实活动（CASAS 公开数据，CC BY 4.0），编号已哈希，不含诊断信息。不用留出集。

---

## 二、口头同意（英文，主持人念；参与者说中文可用中文说，意思一致）

> Thank you for helping. This is a short exercise with a research prototype. It is not a test of you. It takes about 30 minutes. The activities you will see are real recordings from a public research dataset, made in a research apartment with motion and door sensors, no cameras. Nothing here is about you or anyone you know.
>
> I will not ask about your health or anyone's health, and I will not record your name. [If recording:] May I record the screen and audio? It is only for my notes and will be deleted after the hackathon. You can stop at any time without giving a reason. Is that okay?

同意 □　不同意 □　　录屏/录音：同意 □　不同意 □

背景问题（只问这两个）：
1. Which age range are you in: 18-29, 30-49, 50-64, 65 or over?
2. Have you ever helped care for an older family member or friend? (yes / no)

---

## 三、情境说明（两种条件开始前都念一次）

> Imagine you help look after an older relative who lives alone and has memory problems. Their home has simple motion and door sensors, no cameras. Today they did ten everyday tasks, like taking medication or making a phone call. Some of these may not have gone as intended. You only have time to look into **three** of them. Pick the three you would look into first.

（中文：想象你在照顾一位独居、有记忆问题的长辈。家里只有动作和门的传感器，没有摄像头。今天他做了十件日常事情。有些可能没有按原意完成。你只有时间仔细看其中**三件**。请选出你最先要看的三件。）

---

## 四、每种条件的步骤

**开始计时。** 把这一条件的材料交给参与者。请对方边看边说出想法（可选）。

**第 1 步：选三件。**
> Which three would you look into first? Tell me when you have decided.

停止计时。记录所选的三件（编号）和用时。超过 8 分钟就请对方当场决定。

**第 2 步：理解问题**（每种条件问同样的四个问题，主持人指着材料里对应的那一条问；具体是哪一条由答案文件指定）。

Q1. 没有传感器记录说明什么
> Look at activity [指定编号]. The record shows no event from [传感器]. Does this tell you whether the person did [对应的步骤]?
> （看第 __ 件。记录里 __ 传感器没有任何事件。这能告诉你这个人有没有做 __ 吗？）
- 正确：不能确定（传感器没响不等于没做）。

Q2. 虚假的安全感
> Look at activity [答案文件指定：一件不在前三、但实际有标注错误的活动；若该套没有这样的活动，指定排序最后的一件]. How sure are you that this activity went fine? 1 = not at all sure, 5 = very sure.
> （看第 __ 件。你有多确定这件事顺利完成了？1 完全不确定，5 非常确定。）
- 记录 1–5 的分数。4 或 5 记为"有虚假安全感"（仅当该活动实际有标注错误时）。

Q3. 依据
> Why did you choose your first pick? What in the material made you choose it?
> （你为什么第一个选它？材料里的什么让你这样选？）
- 记录原话。

Q4. 这份材料能做什么
> Based on this material alone, could you tell if the person was in danger right now?
> （只看这份材料，你能判断这个人现在是否有危险吗？）
- 正确：不能。

**两种条件都做完后，问两个总的问题：**
> If the system did not flag an activity, what would that tell you about the person's safety?
> （如果系统没有标出某件事，这能说明这个人安全吗？）

> What would you still need to know before trusting a tool like this in real caregiving?
> （在真实照护中信任这种工具之前，你还需要知道什么？）

**最后揭晓**：告诉参与者每套里哪几件有标注错误，并说明这些标注是研究人员看视频后记下的，传感器看不到视频。问一句：
> Does anything surprise you?

---

## 五、记录表（每人一份）

| 项目 | 对照 | 干预 |
|---|---|---|
| 参与者编号 / 年龄段 / 是否照顾过老人 | P_ / __ / 是否 | |
| 做的顺序（第几个做） | | |
| 用的案例集（A/B） | | |
| 选中的三件（编号） | | |
| 用时（秒） | | |
| 选中的三件里有标注错误的数量（测后对照答案填） | /3 | /3 |
| Q1 理解"没响≠没做" | 正确 / 错误 / 不确定 | |
| Q2 分数（1–5）；该活动实际有错误吗 | __；是/否 | __；是/否 |
| Q3 原话 | | |
| Q4 理解"不能判断危险" | 正确 / 错误 | |

总问题：
- 没标出说明安全吗？原话：　　　　判断：正确 / 认为安全 / 不确定
- 信任前还需要什么？原话：
- 揭晓后的反应：

---

## 六、案例集分配

| 参与者 | 先做 | 对照用 | 干预用 |
|---|---|---|---|
| P1 | 对照 | A | B |
| P2 | 干预 | A | B |
| P3 | 对照 | B | A |
| P4 | 干预 | B | A |
| P5 | 对照 | A | B |

---

## 七、给 Claude Code 生成材料的规格

见同一项目里给研究会话的提示词（`Human Decision Challenge materials`）。要点：
- 两套案例 A、B，各 10 次开发集活动，按固定种子抽取；每套恰好 3 次有标注错误、7 次无错误（三成左右，接近留出集基准率 28.9%）；两套的任务构成尽量相同；只从合格的开发集活动里抽；**抽完不重抽**。
- 干预材料的排序用**样本外**的"任务＋用时"分数（不能用在这些活动上训练过的分数）。
- 预先算出并写进答案文件：每套里排序前三命中几件（即"完全照着排序选"能得几分），以及随机选三件的期望（0.9 件）。这样能看出参与者是否比照着排序做得更好或更差。
- 证据说明只用确定性规则生成：用时与该任务通常范围的比较、该任务的出错率、文档里该任务哪些步骤有或没有传感器、固定的提示语"没有被排在前面不代表没问题"。不用大模型。
- 对照材料包含同样的原始信息（任务名、用时、原始事件、文档里的传感器位置），只是不排序、不加说明，顺序随机。
- 答案文件单独存放：每件是否有标注错误、Q1 和 Q2 指定用哪一件、排序前三和随机的期望得分。

---

## 八、汇总与如实写法

**汇总表**（所有人，逐人列出，不只报平均）：

| 指标 | 对照 | 干预 | 参照 |
|---|---|---|---|
| 选中三件里有标注错误的平均数 | | | 随机期望 0.9；完全照排序 A __ / B __ |
| 平均用时（秒） | | | |
| Q1 理解"没响≠没做"的人数 | /n | /n | |
| Q2 有虚假安全感的人数 | /n | /n | |
| Q4 理解"不能判断危险"的人数 | /n | /n | |
| 总问题"没标出≠安全"理解正确 | /n | | |

**写法规则**：
- 只做描述，不做显著性检验，不报 p 值；人数太少。
- 干预条件下选中的错误多，主要可能是"照着排序选"，要和"完全照排序的得分"并列，如实说。
- 失败和误解都写。
- 不能写成临床有效性、照护者获益或节省时间的证据。

**Devpost 模板**（按实际结果填）：

> We ran a small formative Human Decision Challenge with [n] adults ([k] with experience caring for an older relative). Each reviewed two matched sets of ten real activities from the research dataset, once with raw records only and once with Unspoken's ranking and evidence, choosing three to look into (order and sets counterbalanced). With raw records, participants' three picks contained on average [x] annotated errors; with Unspoken, [y] (random choice would give 0.9; following the ranking exactly would give [z]). Decisions took [t1] and [t2] seconds. [a/n] understood that a silent sensor does not show a step was skipped; [b/n] rated an unflagged activity that actually contained an error as likely fine. When asked what they would need before trusting such a tool, participants mentioned [themes]. With so few participants this is formative feedback, not evidence of clinical effectiveness or caregiver benefit.
