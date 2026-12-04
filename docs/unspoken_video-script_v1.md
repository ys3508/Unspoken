# Unspoken · Demo video script v1

Claude 按 ChatGPT 的视频结构起草，2026-12-03。约 2 分 30 秒（英文旁白约 330 词，按每分钟 140 词）。比赛要求至少 60 秒，并展示从头到尾的流程。录制前请把每个画面对照最终网站核对；所有数字必须和 docs/final-results.md 一致。

**给 CC 的说明**：
- 画面全部来自真实网站的屏幕录制，不加库存图片，不出现老人照片。
- 开场故事请用你自己的话改，旁白是建议稿。不要暗示系统能预防太姥爷经历的那种跌倒。
- 前 60 秒要看到网站在运行（规则要求）。下面的结构在第 10 秒就进入真实回放。
- 录完后把字幕也加上，评委可能静音观看。

---

## 00:00–00:10 · A real person

**画面**：黑底，白字逐行出现，最后出现 "unspoken." 标志。

**旁白**：
> My great-grandfather had Alzheimer's. As it progressed, even asking for help became hard. Almost every help system assumes you can press a button, or answer a call. The people who need help most are the ones losing that ability.

## 00:10–00:25 · What the home sees

**画面**：Home Replay 打开，平面图上传感器随事件亮起，时间轴在走，左上角显示任务名和用时。

**旁白**：
> This is a real recording from a research apartment. No cameras. Only motion, door and item sensors. This is everything the home can see while someone makes a cup of tea, or takes their medication.

## 00:25–00:40 · The reveal

**画面**：回放结束，点击 "Reveal what the observer recorded"，时间轴上出现观察者记录的错误或提示标记。

**旁白**：
> Then we reveal what a human observer, watching on video, actually recorded. Sometimes the sensors show it. Often, they don't. A quiet home is not the same as a person who is fine.

## 00:40–01:05 · The product: where to look first

**画面**：Care Review。先显示 "You cannot review everything"，选择"按任务和用时排序"，再把注意力预算设到 10%，显示留出集结果；然后点开排在首位的活动，跳到它的回放。

**旁白**：
> Where would you look first? We ranked finished activities by task and duration. In the top tenth, 30 of 46 activities had an error marked by an observer. Across the whole study, it was 133 of 460. That's a finding about the review order, not a test of whether it saves caregivers time.

[屏幕字幕：前 10%：30/46 次（65.2%，95% CI 50.0–78.3%）；整体：133/460 次（28.9%）。不是错误召回率。]

## 01:05–01:40 · The surprising finding

**画面**：Evidence Lab 的交互对比，依次点选 Baseline、LLM A、LLM B、LLM C，面板显示每种方法拿到了什么信息和 AUROC。

**旁白**：
> On a separate comparison of 302 held-out activities, the language model with task instructions, a sensor map and events scored 0.59 AUROC, against 0.78 for task and duration. In the full ranking study, the sensor model did not demonstrate an advantage over task and duration.

## 01:40–02:10 · Why you can trust this

**画面**：Evidence Lab 的架构图、"We kept our prespecified headline" 说明、时间线页，最后是 "Claim, evidence, reproduce" 表。

**旁白**：
> We froze our protocol before modelling, tested on held-out participants exactly once, and report every method, including the ones that failed. We even kept our prespecified headline when another method scored higher. Every claim links to the code that reproduces it.

## 02:10–02:30 · Limits and next steps

**画面**：Evidence Lab 的 "What we cannot claim" 段落，然后回到标志。

**旁白**：
> This is scripted research data, not daily life at home, and most errors were missed. Only seven of fifty-three task steps have a documented sensor. Next, we need richer sensing, and caregivers testing this on their own decisions. Care should not depend on the ability to ask for it. This is Unspoken.

**画面**：网站链接、仓库链接，"Data: CASAS, Washington State University, CC BY 4.0"。

---

## 录制清单

- [ ] 网站已托管，链接可公开打开
- [ ] 每个画面的数字与 final-results.md 一致
- [ ] 开场故事已由 CC 改成自己的话
- [ ] 回放和揭示用的是开发集活动，且按 web/README.md 的固定规则选出
- [ ] 加了字幕
- [ ] 时长 ≥ 60 秒
