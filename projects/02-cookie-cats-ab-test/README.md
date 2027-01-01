# Cookie Cats 关卡位置 A/B 实验分析

Cookie Cats 是一款消除类手游，把第一个付费/等待门槛从第 30 关移到第 40 关，观察玩家留存变化。

看板：https://jznn1y.github.io/data-analysis-portfolio/#ab

## 数据

Kaggle「Mobile Games A/B Testing - Cookie Cats」，90,189 名玩家，随仓库附带在 `data/cookie_cats.csv`。

| 字段 | 含义 |
|---|---|
| userid | 玩家 ID |
| version | gate_30（对照组）或 gate_40（实验组） |
| sum_gamerounds | 安装后 14 天内玩的回合数 |
| retention_1 | 安装后第 1 天是否回来 |
| retention_7 | 安装后第 7 天是否回来 |

来源：https://www.kaggle.com/datasets/yanyachen/mobile-games-ab-testing-cookie-cats

## 运行

```bash
pip install -r ../../requirements.txt
python analysis.py
```

## 结果

数据检查：样本 90,189，gate_30 44,700 人，gate_40 45,489 人（49.56% / 50.44%），无重复 ID 与缺失值；分流比例卡方检验 p=0.0086，存在轻微失衡。回合数中位数 16，均值 51.9，最大 49,854。

| 指标 | gate_30 | gate_40 | 差值（gate_30 − gate_40） | p 值 |
|---|---:|---:|---:|---:|
| 1 日留存 | 44.82% | 44.23% | +0.59 pp | 0.0744 |
| 7 日留存 | 19.02%（8,502/44,700） | 18.20%（8,279/45,489） | +0.82 pp | 0.0016 |

- 7 日留存差值 95% CI [+0.31, +1.33] pp，Bonferroni 校正后 p=0.0031
- 游玩回合数：中位数 17 vs 16；剔除超过 2,013 回合的极端值后均值 51.13 vs 51.06，Mann-Whitney U p=0.0502

![两组留存率对比](figures/retention_compare.png)

*图 1：gate_30 与 gate_40 的 1 日、7 日留存率对比。*

按回合数分层的 7 日留存（gate_30 vs gate_40）：0 回合 0.8%/0.6%，1–10 回合 1.9%/1.9%，11–30 回合 8.6%/7.8%，31–40 回合 16.2%/15.8%，41–50 回合 23.1%/20.8%，51–99 回合 37.9%/33.1%，100+ 回合 71.1%/71.0%。

![按游玩回合数分层的 7 日留存](figures/retention_by_rounds.png)

*图 2：按游玩回合数分层的 7 日留存曲线，两条线在 41 回合后开始拉开。*

结论：保留第 30 关。数据没有收入字段，该结论只涉及留存。

## 文件

```
analysis.py                 完整分析脚本
data/cookie_cats.csv        原始数据
figures/retention_compare.png      两组留存对比
figures/retention_by_rounds.png    分层留存曲线
```

## 参考

- https://www.kaggle.com/datasets/yanyachen/mobile-games-ab-testing-cookie-cats
- https://github.com/amirator/cookie-cats-ab-test-python-r
- https://github.com/aishwarya-hadagali/cookie-cats-ab-test
- https://github.com/SylviaZam/AB-Experimentation-GTM-Playbook

更多来源见 [references/README.md](../../references/README.md)。
