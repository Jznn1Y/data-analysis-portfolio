# Cookie Cats 关卡位置 A/B 实验分析

Cookie Cats 是一款消除类手游，玩家每隔一段关卡会遇到一个「门槛」，要么等待要么付费才能继续。这个实验把第一个门槛从第 30 关挪到第 40 关，想看玩家会不会玩得更久。

结论：**不要上线第 40 关的方案，保留第 30 关。** 7 日留存从 19.02% 降到 18.20%，下降 0.82 个百分点，统计上显著；1 日留存没有显著变化，说明伤害出现在玩家越过关卡之后。

在线看板（本项目部分）：https://jznn1y.github.io/data-analysis-portfolio/#ab

## 数据

Kaggle「Mobile Games A/B Testing - Cookie Cats」，90,189 名新玩家，随仓库附带在 `data/cookie_cats.csv`（约 2.6 MB），无需额外下载。

| 字段 | 含义 |
|---|---|
| userid | 玩家 ID |
| version | gate_30（对照组）或 gate_40（实验组） |
| sum_gamerounds | 安装后 14 天内玩的回合数 |
| retention_1 | 安装后第 1 天是否回来 |
| retention_7 | 安装后第 7 天是否回来 |

数据来源：https://www.kaggle.com/datasets/yanyachen/mobile-games-ab-testing-cookie-cats

## 运行

```bash
pip install -r ../../requirements.txt
python analysis.py
```

脚本会把关键指标打印到终端，并把两张图存到 `figures/`。

## 实验前检查

- 样本 90,189，gate_30 有 44,700 人，gate_40 有 45,489 人，无重复 ID、无缺失值。
- **分流不是严格 50/50**（49.6% / 50.4%），卡方检验 p=0.0086。这个偏差不大，各方法的结论也一致，所以不推翻结果，但要在结论里写清楚：真实项目里这应该先交给工程侧查分流日志。
- 回合数高度右偏：中位数 16，均值 51.9，有一名玩家 14 天玩了 49,854 回合（第二高只有 2,961），显然是异常记录。这个异常值只影响回合数这个指标，留存率不受影响。

## 结果

### 主指标：7 日留存

| | gate_30 | gate_40 | 差值 | p 值 |
|---|---:|---:|---:|---:|
| 7 日留存 | **19.02%**（8,502/44,700） | 18.20%（8,279/45,489） | −0.82 pp | **0.0016** |

95% 置信区间 [−1.33, −0.31] pp，整个区间都在负侧。双比例 z 检验，Bonferroni 校正后 p=0.0031，两个留存指标一起检验也不影响结论。

换成业务语言：每 10 万次安装，把门槛挪到第 40 关会让大约 820 人在一周后不再回来。效应不大（不到 1 个百分点），但作用于每一个新玩家。

![两组 1 日与 7 日留存对比](figures/retention_compare.png)

### 次要指标：1 日留存

44.82% vs 44.23%，差 0.59 pp，p=0.074，不显著。1 日留存没被动到，说明新玩家第一次进来并未被劝退，流失发生在越过关卡之后。

### 护栏指标：游玩回合数

中位数 17 vs 16，剔除极端值后均值 51.13 vs 51.06，Mann-Whitney U 检验 p=0.0502（分布右偏，不用 t 检验）。没有证据显示玩家的游玩量整体崩塌，因此留存的下降不是因为大家玩得少了。

### 分层：差异落在哪类玩家

按 14 天回合数分层看 7 日留存：

| 回合数 | gate_30 | gate_40 | 差值 |
|---|---:|---:|---:|
| 0 | 0.8% | 0.6% | +0.2 pp |
| 1–10 | 1.9% | 1.9% | 0.0 pp |
| 11–30 | 8.6% | 7.8% | +0.8 pp |
| 31–40 | 16.2% | 15.8% | +0.4 pp |
| 41–50 | 23.1% | 20.8% | **+2.3 pp** |
| 51–99 | 37.9% | 33.1% | **+4.8 pp** |
| 100+ | 71.1% | 71.0% | +0.1 pp |

差异集中在 41–99 回合、刚开始深入玩的玩家身上，正好是 gate_40 玩家撞到第一个门槛的区间。回合数是分组之后才产生的，所以这只能作为线索，不是因果证据。

![按回合数分层的留存曲线](figures/retention_by_rounds.png)

## 结论与边界

建议保留第 30 关。七个方面的校验都指向同一方向：7 日留存下降显著、置信区间不含零、校正后仍显著，而 1 日留存和回合数没有明显变化。

需要说清楚的边界：

- 数据集没有收入或付费数据，无法判断门槛位置对内购收入的影响，这个决策只在留存维度成立。
- 约 63% 的玩家从未到达第 30 关，门槛实际只影响一部分人，但整体分析用的是全量意向治疗（ITT），包括装了但一局没玩的人，这让估计偏保守。
- 分流比例的小偏差需要在后续实验前排查。
- 一个常见的解释是「享乐适应」：更早的门槛强制打断，让游戏保持新鲜感；更晚的门槛让玩家更快消耗内容、失去兴趣。这是推测，数据本身不能直接证明。

## 文件

```
data/cookie_cats.csv        原始数据
analysis.py                 完整分析：检查、z 检验、秩检验、分层、画图
figures/retention_compare.png      两组留存对比
figures/retention_by_rounds.png    分层留存曲线
```

## 参考

分析方法和结果对照了以下公开项目，数字在本地原始数据上重新计算过：

- Kaggle 数据集主页与 DataCamp 的 Cookie Cats A/B 测试项目：https://www.kaggle.com/datasets/yanyachen/mobile-games-ab-testing-cookie-cats
- GitHub amirator/cookie-cats-ab-test-python-r（双实现、功效分析、多重检验校正、决策备忘录）：https://github.com/amirator/cookie-cats-ab-test-python-r
- GitHub aishwarya-hadagali/cookie-cats-ab-test（双比例 z 检验、置信区间、Mann-Whitney、到达门槛玩家的亚组复核）：https://github.com/aishwarya-hadagali/cookie-cats-ab-test
- GitHub SylviaZam/AB-Experimentation-GTM-Playbook（实验前检查清单、Holm 校正、SQL 与 Python 双算对照）：https://github.com/SylviaZam/AB-Experimentation-GTM-Playbook

这些来源在 7 日留存 19.02% / 18.20%、p≈0.0016，1 日留存不显著，以及分流比例失衡这几个点上高度一致。本仓库的 `analysis.py` 从原始 CSV 独立算出同样的数字。
