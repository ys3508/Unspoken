# Claude 的标签审核回执

来源：用户转交的评审文本。下表保留原文 `(blank)` 表示实际空标签；模型、日期及盲审情况按评审者自述记录。

Devin 的清点报告我看过了，没有问题：数据校验、去重和不计算时长的边界都守住了。下面是我的独立标签审核意见，可以原样交给 Devin 存档。我没有看到 Devin 的映射草案，也没有看到 ChatGPT 的意见。

- 审核者：Claude（Opus 5.5），2026-12-03
- 依据：只看 LABEL_REVIEW.md 里的标签名称和次数。
- 原则：一个标签如果不能明确归入某一类，就排除，不硬并。理由：排除只会让样本变少；并错了会让一个类别变成两种时长混在一起（例如夜间睡眠和打盹），M0 和 M1 都会被扭曲。
- 本回执不代表对照表已冻结。

```csv
raw_label,class,rationale
(blank),EXCLUDE,空标签，按规定排除
Bathe,BATHE,协议示例
Bed_Toilet_Transition,BED_TO_TOILET,协议示例
Bed_to_Toilet,BED_TO_TOILET,协议示例
Cook,COOK,协议示例
Cook_Breakfast,COOK,餐次合并
Cook_Dinner,COOK,餐次合并
Cook_Lunch,COOK,餐次合并
Dress,DRESS,协议示例
Drink,EXCLUDE,没有对应类别；并入 EAT 会把短暂取水和正餐混在一起（不确定：低）
Eat,EAT,协议示例
Eat_Breakfast,EAT,餐次合并
Eat_Dinner,EAT,餐次合并
Eat_Lunch,EAT,餐次合并
Eating,EAT,协议示例
Enter_Home,EXCLUDE,进出门类，按规定排除
Entertain_Guests,EXCLUDE,和访客有关，按规定排除
Evening_Meds,TAKE_MEDICINE,协议示例
Exercise,EXCLUDE,没有对应类别，次数极少
Go_To_Sleep,EXCLUDE,属于过渡动作（准备上床），不是睡眠本身（不确定：中）
Groom,PERSONAL_HYGIENE,协议示例
Housekeeping,EXCLUDE,没有对应类别
Laundry,EXCLUDE,没有对应类别
Leave_Home,EXCLUDE,进出门类，按规定排除
Meal_Preparation,COOK,协议示例
Morning_Meds,TAKE_MEDICINE,协议示例
Nap,EXCLUDE,白天小睡；并入 SLEEP 会让睡眠时长呈现两个峰（不确定：中）
Personal_Hygiene,PERSONAL_HYGIENE,协议示例
Phone,EXCLUDE,没有对应类别；不新增类别
Read,RELAX,协议示例
Relax,RELAX,协议示例
Respirate,EXCLUDE,含义不明（可能是呼吸治疗），次数极少（不确定：中）
Sleep,SLEEP,协议示例
Sleep_Out_Of_Bed,EXCLUDE,不在床上睡（如沙发、躺椅），可能是白天打盹，也可能是夜间睡眠，时长性质不明；按"拿不准就排除"处理（不确定：高）
Sleeping,SLEEP,协议示例
Step_Out,EXCLUDE,外出类，按规定排除
Take_Medicine,TAKE_MEDICINE,协议示例
Toilet,TOILET,协议示例
Wake_Up,EXCLUDE,过渡动作（起床），不是睡眠本身（不确定：中）
Wash_Breakfast_Dishes,WASH_DISHES,餐次合并
Wash_Dinner_Dishes,WASH_DISHES,餐次合并
Wash_Dishes,WASH_DISHES,协议示例
Wash_Lunch_Dishes,WASH_DISHES,餐次合并
Watch_TV,RELAX,协议示例
Work,WORK,协议示例
Work_At_Desk,WORK,协议示例
Work_At_Table,WORK,协议示例
Work_On_Computer,WORK,坐在桌前用电脑，和 Work_At_Desk 性质相近；但对退休老人来说也可能是休闲（不确定：中）
```

**分歧最可能出现的地方**：`Sleep_Out_Of_Bed`、`Work_On_Computer`、`Nap`、`Go_To_Sleep`、`Wake_Up`。如果和 ChatGPT 的意见不一致，建议这样化解：只要有一方选 EXCLUDE，就取 EXCLUDE。理由同上，排除比误并安全，而且不需要看任何时长就能定。

对 Devin 冻结前两个问题的意见：

1. **夏令时：不需要先确定时区。** 2010–2014 年间美国各个实行夏令时的时区，都在同两天的当地时间 2 点前后切换（3 月第二个星期日、11 月第一个星期日）。建议规则：凡是活动区间和这两天当地时间 01:00–03:00 有重叠的，一律排除并记录。这条规则不依赖任何住户的时区证据。时钟倒退导致的负时长，本来就会被"时长 ≤ 0"的规则排除。
2. **合并后的同类重叠，规则保持不变**（重叠的两次都排除）。但要留意：RELAX 合并了 Watch_TV、Read 和 Relax，可能有"边看电视边休息"这种嵌套标注，被排除的会比其他类别多。这不改规则，只要求正式运行后在排除表里单独列出 RELAX 因重叠排除的次数。

ChatGPT 的回执拿到后，两份一起交给 Devin，由它按上面的化解规则生成 `mapping.csv`，再冻结。
