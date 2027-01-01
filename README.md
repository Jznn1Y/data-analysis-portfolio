# 数据分析项目作品集

[![CI](https://github.com/Jznn1Y/data-analysis-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/Jznn1Y/data-analysis-portfolio/actions/workflows/ci.yml)

两个公开数据的分析项目，以及一个汇总核心指标与图表的在线看板。

[在线看板](https://jznn1y.github.io/data-analysis-portfolio/) · [淘宝用户行为转化分析](projects/01-taobao-conversion-funnel) · [Cookie Cats A/B 实验](projects/02-cookie-cats-ab-test)

![看板预览](docs/preview.png)

| | 项目 | 主要内容 | 数据 |
|---|---|---|---|
| 01 | [淘宝用户行为转化分析](projects/01-taobao-conversion-funnel) | 流量与时段、转化漏斗、意向分层、复购与间隔、ARPU/ARPPU、RFM | 淘宝公开行为数据 1,225 万条 |
| 02 | [Cookie Cats 关卡 A/B 实验](projects/02-cookie-cats-ab-test) | 分流校验、双比例 z 检验、置信区间、分层复核 | Kaggle 实验数据 9 万人 |

## 运行

```bash
pip install -r requirements.txt
```

Cookie Cats 数据随仓库附带：

```bash
cd projects/02-cookie-cats-ab-test && python analysis.py
```

淘宝数据 508 MB，按 [data/README.md](projects/01-taobao-conversion-funnel/data/README.md) 下载到 `projects/01-taobao-conversion-funnel/data/UserBehavior.csv`，再运行：

```bash
cd projects/01-taobao-conversion-funnel && python analysis.py
```

两个脚本都会在终端打印指标，并把图存到各自的 `figures/`。

更新看板数据并预览：

```bash
python analysis/build_dashboard.py
python -m http.server 8000 --directory docs
```

## 测试

```bash
python -m pytest -q
```

`tests/` 覆盖三层校验：从 Cookie Cats 原始 CSV 复算留存、p 值与分层结果；`docs/data.json` 各字段口径自洽（漏斗、日汇总、间隔、频次、RFM 等）；README 引用的图表与脚本语法。淘宝原始数据未下载时自动跳过全量复算，下载后会把 `build_dashboard.py` 重跑结果与 `docs/data.json` 逐字段比对。CI 在每次 push 与 PR 时运行同一套测试。

## 目录

```
analysis/build_dashboard.py     看板数据生成
docs/                           GitHub Pages 看板（index.html、data.json、preview.png）
projects/                       两个分析项目的代码、SQL、数据说明与图表
projects/README.md              项目索引，列出两个项目与各自内容
tests/                          pytest 自动化校验
.github/workflows/ci.yml        GitHub Actions：安装依赖并运行测试
references/                     参考来源
```

## 说明

数据均为公开数据集，指标口径写在各自项目的 README 里。看板用 ECharts 实现，数据由 `analysis/build_dashboard.py` 生成到 `docs/data.json`；页面文案也从 `data.json` 读取，更新数据后无需手改页面数字。

## 许可

代码采用 [MIT License](LICENSE)；数据集版权归原发布方（阿里天池、Kaggle）所有。
