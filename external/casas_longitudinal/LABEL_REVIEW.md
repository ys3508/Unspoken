# Independent label review: ChatGPT / Claude

Review independently in separate sessions. Read only this packet. Do not request events, home IDs, dates, durations, interval scores, model rankings or the other reviewer's decision. These are event-label counts, not counts of completed activities. No API purchase is authorized.

For EVERY observed exact spelling return raw_label, one of the 12 canonical classes or EXCLUDE, and a short rationale. Blank is an actual empty label. Do not add classes. Always exclude entry/exit, Step_Out, Other_Activity, blank and guest/visitor-related labels. Merge meals within COOK, EAT and WASH_DISHES. Distinguish activities from transitions. For labels not explicitly listed, decide from spelling and counts only; flag uncertainty. Identify your model and review date. Do not declare the mapping frozen.

Protocol examples (not all need to occur):

- SLEEP: Sleep, Sleeping
- BED_TO_TOILET: Bed_Toilet_Transition, Bed_to_Toilet
- TOILET: Toilet
- PERSONAL_HYGIENE: Personal_Hygiene, Groom
- BATHE: Bathe, Shower
- DRESS: Dress
- COOK: Cook, Cook_Breakfast, Cook_Lunch, Cook_Dinner, Meal_Preparation
- EAT: Eat, Eat_Breakfast, Eat_Lunch, Eat_Dinner, Eating, Dine
- WASH_DISHES: Wash_Dishes, Wash_Breakfast_Dishes, Wash_Lunch_Dishes, Wash_Dinner_Dishes
- TAKE_MEDICINE: Take_Medicine, Morning_Meds, Evening_Meds
- RELAX: Relax, Watch_TV, Read
- WORK: Work, Work_At_Table, Work_At_Desk

Observed counts after exact event de-duplication:

```csv
raw_label,events,begin,end,plain,unlabeled
,11069601,0,0,0,11069601
Bathe,3059,1009,1009,1041,0
Bed_Toilet_Transition,10953,2297,2309,6347,0
Bed_to_Toilet,312,156,156,0,0
Cook,3910,1235,1235,1440,0
Cook_Breakfast,15711,4487,4486,6738,0
Cook_Dinner,13444,2880,2880,7684,0
Cook_Lunch,6982,1534,1533,3915,0
Dress,21850,8500,8538,4812,0
Drink,15548,3874,3874,7800,0
Eat,1737,525,524,688,0
Eat_Breakfast,6174,1729,1728,2717,0
Eat_Dinner,3757,848,849,2060,0
Eat_Lunch,2833,627,627,1579,0
Eating,510,255,255,0,0
Enter_Home,18649,7158,7480,4011,0
Entertain_Guests,3524,1499,1499,526,0
Evening_Meds,5451,1535,1535,2381,0
Exercise,9,2,2,5,0
Go_To_Sleep,1560,780,780,0,0
Groom,13450,3600,3601,6249,0
Housekeeping,136,68,68,0,0
Laundry,33,15,15,3,0
Leave_Home,18913,7672,7342,3899,0
Meal_Preparation,3192,1596,1596,0,0
Morning_Meds,6019,1583,1583,2853,0
Nap,360,28,28,304,0
Personal_Hygiene,53840,10187,10224,33429,0
Phone,10617,3395,3395,3827,0
Read,5930,1845,1843,2242,0
Relax,13337,5125,5125,3087,0
Respirate,12,6,6,0,0
Sleep,15448,5669,5671,4108,0
Sleep_Out_Of_Bed,2766,866,866,1034,0
Sleeping,796,398,398,0,0
Step_Out,3487,1345,1326,816,0
Take_Medicine,2928,735,735,1458,0
Toilet,40317,10307,10308,19702,0
Wake_Up,1508,754,754,0,0
Wash_Breakfast_Dishes,6914,2065,2065,2784,0
Wash_Dinner_Dishes,4743,1171,1172,2400,0
Wash_Dishes,9122,2836,2836,3450,0
Wash_Lunch_Dishes,2792,686,686,1420,0
Watch_TV,24013,7018,7018,9977,0
Work,4007,1740,1739,528,0
Work_At_Desk,1915,398,398,1119,0
Work_At_Table,10639,2823,2822,4994,0
Work_On_Computer,18014,4981,4982,8051,0
```
