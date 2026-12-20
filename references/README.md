# 参考来源

仓库里的两个项目都基于公开数据和公开分析资料，数字在本地原始数据上重新计算过。这里集中列出依据，方便对照核查。

## 项目一：淘宝用户行为转化分析

| 来源 | 用途 |
|---|---|
| [天池官方 notebook：转化率分析](https://tianchi.aliyun.com/mas-notebook/preview/451832/521232/-1) | 主要依据。漏斗口径、行为计数 11,550,581/242,556/343,564/120,205，以及 5.07%、20.51%、1.04%、双十二 43.63% 均出自这里 |
| [天池学习赛说明](https://tianchi.aliyun.com/forum/post/479039) | 字段定义、行为类型 1/2/3/4 |
| [数据集页面 dataId=46](https://tianchi.aliyun.com/dataset/dataDetail?dataId=46) | 数据来源与时间范围 |
| [GitHub: spg082420/ecommerce-user-behavior-analysis](https://github.com/spg082420/ecommerce-user-behavior-analysis) | 预处理、漏斗、留存、RFM 的流程组织方式 |
| [GitHub: steven-sjh0523/taobao](https://github.com/steven-sjh0523/taobao) | 日 PV/UV、付费率、复购、漏斗的指标体系 |

关于口径差异：公开报告里同一个数据集的转化率从 1% 到 29% 都有，原因是行为计数 vs 用户路径、是否含双十二、全量 vs 抽样。本仓库统一用行为次数口径，与天池官方一致，并写明每一步的计算方式。

## 项目二：Cookie Cats A/B 实验

| 来源 | 用途 |
|---|---|
| [Kaggle 数据集](https://www.kaggle.com/datasets/yanyachen/mobile-games-ab-testing-cookie-cats) | 原始数据来源，90,189 名玩家 |
| [GitHub: amirator/cookie-cats-ab-test-python-r](https://github.com/amirator/cookie-cats-ab-test-python-r) | 方法学主参考：实验健康检查、功效、频率学派/ Bootstrap / 贝叶斯、多重检验校正 |
| [GitHub: aishwarya-hadagali/cookie-cats-ab-test](https://github.com/aishwarya-hadagali/cookie-cats-ab-test) | z 检验、置信区间、Mann-Whitney、到达门槛玩家亚组 |
| [GitHub: SylviaZam/AB-Experimentation-GTM-Playbook](https://github.com/SylviaZam/AB-Experimentation-GTM-Playbook) | 实验前检查清单、Holm 校正、SQL 与 Python 双算 |
| [决策备忘录示例](https://github.com/anthony07-max/ab-test-analysis/blob/main/docs/decision_memo.md) | 结论的组织方式：先给建议，再列数字与边界 |

各来源在 7 日留存 19.02% / 18.20%、p≈0.0016、1 日留存不显著、分流比例 49.6/50.4 这几个点上一致。项目的 `analysis.py` 从原始 CSV 独立算出相同结果。

## 关于复现

两个项目的 README 都写了完整数字和计算口径，`analysis.py` 可以直接跑出这些数字。在线看板的指标由 `analysis/build_dashboard.py` 从同样的数据聚合到 `docs/data.json`，口径与项目 README 一致。如果发现不一致，以脚本实际输出为准，也欢迎提 issue。
