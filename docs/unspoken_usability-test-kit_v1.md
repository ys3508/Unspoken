# Unspoken · 小型可用性测试材料 v1

Claude 按 ChatGPT 的建议起草，2026-12-03。用途：检验别人能不能用好 Care Review，并正确理解它的局限。这不是临床研究，不涉及患者，不收集健康信息。

---

## 一、给 CC 的执行说明（中文）

**什么时候做**：网站的 Care Review 和 Home Replay 能在浏览器里打开之后。

**找谁**：3–5 位成年人。最好至少 1–2 位照顾过家里的老人。不需要懂技术，也不需要是医生。不要找患者本人。

**怎么做**：
- 每人约 15 分钟，当面或视频通话都可以，用对方自己的电脑或手机打开网站。
- 你照着下面的英文主持稿念（对方说中文就用中文问，意思一致即可）。
- 只看、只记，不提示、不解释，对方卡住了也先等 30 秒。
- 记录在第四部分的表里，每人一份。

**不要收集**：对方或家人的健康状况、诊断、姓名（用 P1、P2 代替）。只问年龄段和"是否照顾过老人"。征得同意才录屏或录音；不同意就只做笔记。

**如实写**：人数、背景、每项任务的实际结果、原话。不能写成"临床验证"或"照护者验证"，只能写"小范围的形成性可用性测试"。任务失败也要写。

---

## 二、口头同意（英文，主持人念）

> Thank you for helping. This is a short test of a website prototype, not a test of you. It takes about 15 minutes. I will ask you to do a few things on the site and say what you are thinking. There are no right or wrong answers; if something is confusing, that tells us the design needs work.
>
> I will not ask about your health or anyone's health, and I will not record your name. [If recording:] May I record the screen and audio? It is only for my notes and will be deleted after the hackathon. You can stop at any time without giving a reason. Is that okay?

记录：同意 □ 不同意 □　录屏/录音：同意 □ 不同意 □

---

## 三、主持稿与任务（英文）

**背景问题**（只问这两个）：
1. Which age range are you in: 18-29, 30-49, 50-64, 65 or over?
2. Have you ever helped care for an older family member or friend? (yes / no)

**情境说明**（念给对方）：
> Imagine you help look after an older relative who lives alone and has memory problems. Their home has simple motion and door sensors, no cameras. You do not have time to check everything they did today. This website is meant to help you decide what to look at first.

**任务 1：找到最该先看的活动**
> On this page, which activity would you look at first? Show me.
- 记录：是否找到排在首位的那条（是/否）、用时（秒）、犹豫或误点的地方。

**任务 2：查看证据**
> Why is that activity near the top? Can you find what the system is basing this on?
- 记录：是否自己打开了对应的回放或证据（是/否）、能否用自己的话说出理由（如"比这个任务平时花的时间长很多"）。

**任务 3：理解"低优先级"的含义**
> Look at an activity near the bottom of the list. What does it tell you about that activity?
- 正确理解：低优先级不代表没问题，只是证据较少。
- 记录：理解正确 / 理解错误（如认为"安全""没事"）/ 不确定。记下原话。

**任务 4：区分传感器看到的和观察者记录的**（在 Home Replay 上）
> Watch this replay to the end, then reveal what the observer recorded. What is the difference between what the home saw and what the observer recorded?
- 正确理解：传感器只记录了动作和门的事件；观察者是看视频后记录的错误或提示。
- 记录：理解正确 / 部分正确 / 错误。记下原话。

**任务 5：用一句话说出用途**
> In one sentence, what is this tool for? Who would use it?
- 记录原话。看是否接近"帮照护者决定先看哪里"，有没有误以为是报警、诊断或跌倒检测。

**收尾问题**：
- Would anything on this page make you worry less than you should, or more than you should?
- What would you change first?

---

## 四、每人一份的记录表

| 项目 | P_ |
|---|---|
| 年龄段 | |
| 照顾过老人 | 是 / 否 |
| 设备 | 电脑 / 手机 |
| 任务 1 成功 | 是 / 否，用时 __ 秒 |
| 任务 2 自己找到证据 | 是 / 否 |
| 任务 2 能说出理由 | 是 / 否 |
| 任务 3 理解"低优先级≠没问题" | 正确 / 错误 / 不确定 |
| 任务 4 区分传感器与观察者 | 正确 / 部分 / 错误 |
| 任务 5 原话 | |
| 是否误以为是报警/诊断/跌倒检测 | 是 / 否 |
| 收尾问题原话 | |
| 卡住的地方 | |

---

## 五、汇总与 Devpost 写法

**汇总表**（所有人）：

| 任务 | 成功或理解正确的人数 / 总人数 |
|---|---|
| 1 找到首位活动 | _ / _ |
| 2 找到证据 | _ / _ |
| 3 理解低优先级 | _ / _ |
| 4 区分传感器与观察者 | _ / _ |
| 5 用途描述接近 | _ / _ |

**Devpost 写法模板**（按实际结果填，失败也写）：

> We ran a small formative usability evaluation with [n] adults ([k] with experience caring for an older relative) to check whether people could use the review workflow and correctly interpret its limits. [x/n] found the top-priority activity without help; [y/n] understood that a low-priority activity is not confirmed to be fine; [z/n] could distinguish what the sensors recorded from what the observer recorded. [What we changed as a result.] This is formative feedback from a small group, not clinical validation.

如果测试后改了网站（例如很多人误解"低优先级"），把改了什么写进 "[What we changed as a result]"，这正是形成性测试的意义。
