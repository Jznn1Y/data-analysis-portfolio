# 数据下载

CSV 约 508 MB，没有放进仓库。下载后放到本目录、命名为 `UserBehavior.csv`，即可运行 `../analysis.py`。

## 数据集

- 来源：阿里天池「淘宝用户购物行为」数据集（2014 双十二学习赛）
- 页面：https://tianchi.aliyun.com/dataset/dataDetail?dataId=46
- 字段：`user_id, item_id, behavior_type, user_geohash, item_category, time`
- 行为类型：1 浏览、2 收藏、3 加购、4 购买
- 时间范围：2014-11-18 至 2014-12-18，精确到小时
- 规模：12,256,906 条记录，1 万用户

## 下载方式

### Kaggle 镜像

https://www.kaggle.com/datasets/yijiajia/taobao-userbehavior

需要 Kaggle 账号与 API token（Kaggle → Account → Create New API Token，把 `kaggle.json` 放到 `~/.kaggle/`）。在项目目录 `projects/01-taobao-conversion-funnel/` 下运行：

```bash
pip install kaggle
kaggle datasets download -d yijiajia/taobao-userbehavior -p . --unzip
mv UserBehavior.csv data/UserBehavior.csv
```

### 多线程脚本

`sql/dl.py` 分 8 线程下载并拼接，默认输出到 `data/UserBehavior.zip`，可用 `--out` / `--tmp` 覆盖：

```bash
python sql/dl.py
```

解压压缩包后把 `UserBehavior.csv` 放到本目录（`data/`）。

### 校验

```bash
wc -l UserBehavior.csv
# 12256907 UserBehavior.csv（含 1 行表头）
```

## 口径

数据时间只到小时，同一用户、同一商品、同一行为在同一小时内可能有多条记录。

- 漏斗与转化率按行为次数统计（与天池官方 notebook 一致）；
- 用户级路径漏斗需要先定去重规则和先后顺序，结果会与行为次数口径不同。

`analysis.py` 使用行为次数口径，并单独输出去重后的对照数字。
