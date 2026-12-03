# ChatGPT 独立标签审核回执

来源：用户转交的评审文本。以下将逐项决定整理为 CSV；没有收到或下载另一个 CSV 附件。表中空的首字段就是原文的“空标签”。模型、日期及盲审情况按评审者自述记录。

- 评审模型：GPT-6.2（ChatGPT）
- 评审日期：2026-12-03
- 评审依据：`LABEL_REVIEW.md` 中的原始标签名称、汇总频次及预定分类规则。
- 盲审状态：未查看 Claude 的映射意见、Devin 的映射草案或任何活动时长及模型结果。
- 状态：独立评审完成，映射尚未冻结。保留 12 个标准活动类别，不新增类别。

```csv
raw_label,class,rationale
,EXCLUDE,无活动标注
Bathe,BATHE,洗澡
Bed_Toilet_Transition,BED_TO_TOILET,协议指定的床至卫生间转换
Bed_to_Toilet,BED_TO_TOILET,同上
Cook,COOK,烹饪
Cook_Breakfast,COOK,早餐烹饪
Cook_Dinner,COOK,晚餐烹饪
Cook_Lunch,COOK,午餐烹饪
Dress,DRESS,穿衣
Drink,EXCLUDE,饮水是独立行为，不应等同进餐
Eat,EAT,进餐
Eat_Breakfast,EAT,早餐
Eat_Dinner,EAT,晚餐
Eat_Lunch,EAT,午餐
Eating,EAT,进餐同义标签
Enter_Home,EXCLUDE,进入住宅
Entertain_Guests,EXCLUDE,涉及访客
Evening_Meds,TAKE_MEDICINE,晚间服药
Exercise,EXCLUDE,独立活动，现有类别不包含
Go_To_Sleep,EXCLUDE,入睡过程与完整睡眠时段不同
Groom,PERSONAL_HYGIENE,个人仪容护理
Housekeeping,EXCLUDE,家务不属于预定类别
Laundry,EXCLUDE,洗衣不等同洗餐具
Leave_Home,EXCLUDE,离开住宅
Meal_Preparation,COOK,食物准备
Morning_Meds,TAKE_MEDICINE,晨间服药
Nap,EXCLUDE,午睡与主要睡眠时段的可比性不明确
Personal_Hygiene,PERSONAL_HYGIENE,个人卫生
Phone,EXCLUDE,通话目的不明确，不能归为休息或工作
Read,RELAX,协议指定阅读归为休息
Relax,RELAX,休息
Respirate,EXCLUDE,具体活动含义不明确
Sleep,SLEEP,睡眠
Sleep_Out_Of_Bed,EXCLUDE,睡眠状态及行为边界不明确
Sleeping,SLEEP,睡眠同义标签
Step_Out,EXCLUDE,协议明确排除
Take_Medicine,TAKE_MEDICINE,服药
Toilet,TOILET,如厕
Wake_Up,EXCLUDE,起床或觉醒过程，不等同睡眠
Wash_Breakfast_Dishes,WASH_DISHES,早餐后洗餐具
Wash_Dinner_Dishes,WASH_DISHES,晚餐后洗餐具
Wash_Dishes,WASH_DISHES,洗餐具
Wash_Lunch_Dishes,WASH_DISHES,午餐后洗餐具
Watch_TV,RELAX,看电视
Work,WORK,工作活动
Work_At_Desk,WORK,桌前工作
Work_At_Table,WORK,桌旁工作
Work_On_Computer,WORK,名称明确指向电脑工作
```

重点不确定性：

| 标签 | 判断 | 评审者意见 |
|---|---|---|
| Nap | EXCLUDE | 中：语义上属于睡眠，但行为时段可能不同 |
| Sleep_Out_Of_Bed | EXCLUDE | 高：无法确定具体行为及边界 |
| Go_To_Sleep | EXCLUDE | 中：可能表示入睡过程而非完整睡眠 |
| Wake_Up | EXCLUDE | 低：通常表示转换过程 |
| Respirate | EXCLUDE | 高：仅凭名称无法确定行为 |
| Work_On_Computer | WORK | 低：名称支持归并，但不能确认真实工作目的 |

对 `Nap` 的保守排除基于名称语义及研究目标，不是观察到了任何时长差异。评审者报告：48 种标签，纳入 33、排除 15（含空标签）；计数不是活动次数。其提交时 Claude 回执尚待收取；建议只处理双审分歧，不再讨论已达成一致的部分。本次审核未验证活动的实际语义、时长或数据质量；不批准冻结、启动实验或生成新的执行 prompt。
