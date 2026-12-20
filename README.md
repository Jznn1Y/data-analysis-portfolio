# 数据分析项目作品集

两个从原始数据出发、可复现的分析项目，加一个把两者串起来的交互看板。不是教程复现，每个数字都能用仓库里的脚本从原始数据算出来。

**在线看板 → https://jznn1y.github.io/data-analysis-portfolio/**

| | 项目 | 解决的问题 | 主要方法 | 数据 |
|---|---|---|---|---|
| 01 | [淘宝用户行为转化分析](projects/01-taobao-conversion-funnel) | 用户从浏览到购买流失在哪、有限预算先触达谁、大促到底起了什么作用 | 漏斗分析、意向分层、复购与间隔分布 | 淘宝公开行为数据 1,225 万条 |
| 02 | [Cookie Cats 关卡 A/B 实验](projects/02-cookie-cats-ab-test) | 把付费门槛从第 30 关挪到第 40 关，该不该上线 | 分流校验、双比例 z 检验、置信区间、分层复核、上线决策 | Kaggle 实验数据 9 万人 |

两个项目一个偏**业务诊断**，一个偏**实验推断**，覆盖数据分析岗最常见的两类问题。

## 看板

`docs/` 是 GitHub Pages 的发布目录，一页看完两个项目的核心指标：KPI 卡、转化漏斗、日趋势、大促对比、复购间隔、留存对比、分层留存。

性质要说清楚：这是用 ECharts 做的前端看板，不是 Power BI 的 `.pbix` 文件。选它的原因是任何人不装软件、点开链接就能看，而 `.pbix` 只能本地打开。指标定义、聚合逻辑与 Power BI 建模基本一致，数据由 `analysis/build_dashboard.py` 生成到 `docs/data.json`，改口径改脚本即可。

## 快速开始

环境要求：Python 3.9+。

```bash
git clone https://github.com/Jznn1Y/data-analysis-portfolio.git
cd data-analysis-portfolio
pip install -r requirements.txt
```

Cookie Cats 数据随仓库附带，可直接跑：

```bash
cd projects/02-cookie-cats-ab-test && python analysis.py
```

电商项目数据 508 MB，不放在仓库里，按 [data/README.md](projects/01-taobao-conversion-funnel/data/README.md) 下载到 `projects/01-taobao-conversion-funnel/data/UserBehavior.csv` 后再跑：

```bash
cd projects/01-taobao-conversion-funnel && python analysis.py
```

两个脚本都会把关键指标打印到终端，并把图存到各自的 `figures/`。

重新生成看板数据（需要电商数据已下载）：

```bash
python analysis/build_dashboard.py
python -m http.server 8000 --directory docs   # 本地预览 http://localhost:8000
```

## 目录结构

```
.
├── README.md                        说明
├── requirements.txt                 依赖
├── analysis/                        看板搭建 · 生成看板数据的脚本
│   └── build_dashboard.py
├── docs/                            在线看板 · 页面与数据，Pages 发布目录
│   ├── index.html
│   └── data.json
├── projects/                        项目目录
│   ├── 01-taobao-conversion-funnel/ 电商用户行为转化分析
│   │   ├── analysis.py              复现脚本
│   │   ├── sql/                     查询语句
│   │   ├── data/                    数据下载说明
│   │   └── figures/                 图表
│   └── 02-cookie-cats-ab-test/      游戏 A/B 实验
└── references/                      参考资料
```

## 用到的东西

- **SQL**：DuckDB 直查 CSV；`sql/` 里另有 MySQL 建表、导入与 4 组核心查询（漏斗、复购、口径校验、归因）
- **指标口径**：收藏与加购合并为「意向」、行为次数口径而非用户级路径口径，口径写在项目 README 里，避免同一数字被两种口径混用
- **分析**：漏斗拆解、意向分层、复购间隔分布、大促前后对比
- **实验**：分流均衡性校验（卡方）、双比例 z 检验、95% 置信区间、分层复核、多重比较校正
- **可视化**：matplotlib 出图存仓库；ECharts 做交互看板
- **工程**：一条命令复现全部数字；数据与代码分离，大文件不入库

## 关于数据与结论

两个数据集都是公开数据，不涉及任何企业与个人信息。结论只在这些数据上成立，边界写在各自项目的 README 里——比如 Cookie Cats 没有收入字段，决策只在留存维度成立；淘宝数据的行为次数口径与用户级路径口径不同，不能混着引用。

参考来源与对照记录在 [references](references/README.md)。发现数字对不上，欢迎提 issue。
