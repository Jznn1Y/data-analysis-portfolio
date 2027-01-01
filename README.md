# 数据分析项目作品集

[![CI](https://github.com/Jznn1Y/data-analysis-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/Jznn1Y/data-analysis-portfolio/actions/workflows/ci.yml)

两个公开数据集的分析项目，加一页汇总关键图表的[在线看板](https://jznn1y.github.io/data-analysis-portfolio/)。

| 项目 | 分析的问题 | 主要结论 |
|---|---|---|
| [淘宝用户行为转化分析](projects/01-taobao-conversion-funnel) | 1,225 万条电商行为，看漏斗、复购和 RFM | 浏览到意向只有 5.07%，加购成交率是收藏的 4 倍多；双十二增长主要靠转化 |
| [Cookie Cats 关卡 A/B 实验](projects/02-cookie-cats-ab-test) | 9 万名玩家，第 30 关挪到第 40 关对留存的影响 | 7 日留存降 0.82 pp（p=0.0016），保留第 30 关 |

![看板预览](docs/preview.png)

## 怎么跑

```bash
pip install -r requirements.txt
```

Cookie Cats 的数据在仓库里，可以直接跑：

```bash
cd projects/02-cookie-cats-ab-test && python analysis.py
```

淘宝数据 508 MB，按 [data/README.md](projects/01-taobao-conversion-funnel/data/README.md) 下载到 `projects/01-taobao-conversion-funnel/data/UserBehavior.csv`，再：

```bash
cd projects/01-taobao-conversion-funnel && python analysis.py
```

两个脚本都会在终端打印数字，把图写到各自的 `figures/`。看板数据单独生成：

```bash
python analysis/build_dashboard.py
python -m http.server 8000 --directory docs
```

## 测试

```bash
python -m pytest -q
```

`tests/` 用 Cookie Cats 原始 CSV 复算留存和 p 值，检查 `docs/data.json` 各字段是否对得上，以及 README 里的图是否都在。淘宝数据下载了的话会重跑聚合和 `data.json` 比对，没下载就自动跳过。CI 在 push 和 PR 时跑同一套。

## 目录

```
analysis/build_dashboard.py   生成看板数据
docs/                         看板页面（GitHub Pages）
projects/                     两个分析项目，索引见 projects/README.md
tests/                        测试
references/                   参考来源
```

代码用 MIT 许可，数据集版权归阿里天池和 Kaggle。
