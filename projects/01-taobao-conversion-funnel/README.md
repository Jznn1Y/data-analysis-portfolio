# 淘宝用户行为转化分析

用阿里天池淘宝用户行为数据（2014-11-18 至 2014-12-18，12,256,906 条）做用户行为与转化分析。

看板：https://jznn1y.github.io/data-analysis-portfolio/#eco

## 数据

来源：https://tianchi.aliyun.com/dataset/dataDetail?dataId=46

CSV 文件较大，没有放进仓库，下载方式见 [data/README.md](data/README.md)。下载后放到 `data/UserBehavior.csv`，运行：

```bash
pip install -r ../../requirements.txt
python analysis.py
```

字段：`user_id, item_id, behavior_type, user_geohash, item_category, time`。`behavior_type`：1 浏览、2 收藏、3 加购、4 购买，时间精确到小时。

## 口径

- 收藏与加购合并为「意向」。
- 漏斗按行为次数统计，与天池官方 notebook 一致；「去重后」指按 user_id + item_id + behavior_type + 小时去重，用于对照。
- 复购间隔按同一用户相邻两次购买日的间隔统计；SQL 中 `q_core.sql` 另给出「相对首购日」口径作对照。
- 数据无金额字段，ARPU / ARPPU 以购买次数 / 人近似（分母分别为当日独立用户、当日购买用户）。

## 主要结果

数据质量：重复记录 6,043,527 条（49.3%），去重后 6,213,379 条；`user_geohash` 缺失 8,334,824 条。

流量：浏览高峰在 21 点，日均 33,241 次；19–22 点占全部浏览的 31.51%。双十二浏览量为平日 1.76 倍，访客 1.19 倍，购买 4.36 倍。

转化漏斗（行为次数）：

| 环节 | 数量 |
|---|---:|
| 浏览 | 11,550,581 |
| 收藏 | 242,556 |
| 加购 | 343,564 |
| 购买 | 120,205 |

- 浏览 → 意向：5.07%
- 意向 → 购买：20.51%
- 浏览 → 购买：1.04%
- 去重后：浏览 → 意向 10.31%，意向 → 购买 18.69%

双十二与平日对比：

| | 浏览→意向 | 意向→购买 |
|---|---:|---:|
| 双十二 | 5.45% | 43.63% |
| 平日 | 5.05% | 19.04% |

意向类型成交转化（user-item 去重）：加购 21.53%，收藏 5.22%。

复购：购买用户 8,886 人，两天及以上有购买 7,746 人，复购率 87.17%。相邻两次购买日间隔 1–3 天占 65.2%，4–7 天 22.2%，8–10 天 5.9%，10 天内合计 93.4%。

购买次数：1 次 8.3%、2–5 次 26.8%、6–10 次 23.5%、11–20 次 22.2%、21–50 次 15.9%、50 次以上 3.2%。

ARPU / ARPPU（按购买次数）：平日 0.54 / 2.32，双十二 1.98 / 3.91。

RFM（阈值：平均最近购买间隔 5.81 天，平均购买次数 13.53 次）：价值客户 2,394 人（26.9%）、可发展客户 2,986 人（33.6%）、可保持客户 451 人（5.1%）、需挽留客户 3,055 人（34.4%）。

## 图表

见 `figures/`：`traffic_hourly.png`、`funnel.png`、`double12_compare.png`、`repurchase_gap.png`、`purchase_freq.png`、`arpu_compare.png`、`rfm_segments.png`。

## 文件

```
analysis.py   完整分析脚本（DuckDB 读取 CSV，输出指标与图表）
sql/          MySQL 建表、导入与查询示例
data/         数据下载说明
figures/      图表
```

## 参考

- 天池官方 notebook：https://tianchi.aliyun.com/mas-notebook/preview/451832/521232/-1
- 天池学习赛说明：https://tianchi.aliyun.com/forum/post/479039
- https://github.com/spg082420/ecommerce-user-behavior-analysis
- https://github.com/steven-sjh0523/taobao

更多来源见 [references/README.md](../../references/README.md)。
