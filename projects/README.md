# 项目目录

| | 项目 | 内容 | 数据 |
|---|---|---|---|
| 01 | [淘宝用户行为转化分析](01-taobao-conversion-funnel) | 数据质量、流量与时段、转化漏斗、双十二对比、复购与 RFM | 淘宝公开行为数据 12,256,906 条 |
| 02 | [Cookie Cats 关卡 A/B 实验](02-cookie-cats-ab-test) | 分流校验、双比例 z 检验、置信区间、分回合数复核 | Kaggle 实验数据 90,189 人 |

01 的 DuckDB 查询收在 `queries.py` 里，分析脚本和看板生成脚本都调用它。依赖都在根目录的 [requirements.txt](../requirements.txt) 里；各项目的数字和口径见对应 README，看板只做汇总展示。
