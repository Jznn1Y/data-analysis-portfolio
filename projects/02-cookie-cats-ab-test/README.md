# Cookie Cats 关卡位置 A/B 实验

消除类手游 Cookie Cats 把第一个付费/等待门槛从第 30 关挪到第 40 关，看玩家留存会不会变。这里用实验数据做双比例 z 检验来回答。

看板：https://jznn1y.github.io/data-analysis-portfolio/#ab

## 数据

Kaggle「Mobile Games A/B Testing - Cookie Cats」，90,189 名玩家，文件就在 `data/cookie_cats.csv`。

| 字段 | 含义 |
|---|---|
| userid | 玩家 ID |
| version | gate_30（对照组）或 gate_40（实验组） |
| sum_gamerounds | 安装后 14 天内玩的回合数 |
| retention_1 | 安装后第 1 天是否回来 |
| retention_7 | 安装后第 7 天是否回来 |

来源：[Kaggle · Mobile Games A/B Testing - Cookie Cats](https://www.kaggle.com/datasets/yanyachen/mobile-games-ab-testing-cookie-cats)

## 运行

```bash
pip install -r ../../requirements.txt
python analysis.py
```

## 结果

样本 gate_30 44,700 人、gate_40 45,489 人，没有重复 ID 和缺失值。分流比例 49.56% / 50.44%，卡方检验 p=0.0086，略有失衡，看差异时要考虑这一点。回合数中位数 16，均值 51.9，最大 49,854，长尾很重。

| 指标 | gate_30 | gate_40 | 差值（gate_30 − gate_40） | p 值 |
|---|---:|---:|---:|---:|
| 1 日留存 | 44.82% | 44.23% | +0.59 pp | 0.0744 |
| 7 日留存 | 19.02%（8,502/44,700） | 18.20%（8,279/45,489） | +0.82 pp | 0.0016 |

7 日留存差值的 95% CI 是 [+0.31, +1.33] pp，两项一起做 Bonferroni 校正后 p=0.0031，依然显著；1 日留存不显著。

![两组留存率对比](figures/retention_compare.png)

回合数中位数 17 vs 16。分布被几个极端值拉偏，去掉 2,013 回合以上的记录后均值 51.13 vs 51.06，Mann-Whitney U 检验 p=0.0502，卡在边缘，看不出差别。

按回合数分层后更清楚（gate_30 / gate_40）：0 回合 0.8%/0.6%，1–10 回合 1.9%/1.9%，11–30 回合 8.6%/7.8%，31–40 回合 16.2%/15.8%，41–50 回合 23.1%/20.8%，51–99 回合 37.9%/33.1%，100+ 回合 71.1%/71.0%。差距主要在 41–99 回合，这部分人刚玩进去就撞上第一个门槛，对门槛位置最敏感。

![按游玩回合数分层的 7 日留存](figures/retention_by_rounds.png)

结论：保留第 30 关，不建议推到第 40 关。7 日留存下降 0.82 个百分点，幅度不大但方向明确、统计显著。数据没有收入字段，付费相关的收益变化这里答不了。

## 文件

```
analysis.py     分析脚本
data/           原始数据
figures/        留存对比和分层留存图
```

参考的 Kaggle 数据集和几份同题分析见 [references/README.md](../../references/README.md)。
