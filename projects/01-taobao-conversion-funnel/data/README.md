# 数据下载

数据不进 Git（CSV 约 508 MB），下载后放到本目录、命名为 `UserBehavior.csv` 即可运行 `../analysis.py`。

## 数据集

- 来源：阿里天池「淘宝用户购物行为」数据集（2014 双十二学习赛）
- 官方页面：https://tianchi.aliyun.com/dataset/dataDetail?dataId=46
- 字段：`user_id, item_id, behavior_type, user_geohash, item_category, time`
- 行为类型：1 浏览、2 收藏、3 加购、4 购买
- 时间范围：2014-11-18 至 2014-12-18，精确到小时
- 规模：12,256,906 条记录，1 万用户

天池另一个同名数据集（dataset/649，2017 年、约 1 亿条，行为字段是 pv/fav/cart/buy 字符串）不是本项目用的这份，别下错。

## 下载方式

### 方式一：Kaggle 镜像（推荐）

数据集镜像：https://www.kaggle.com/datasets/yijiajia/taobao-userbehavior

需要 Kaggle 账号和 API token（Kaggle → Account → Create New API Token，把 `kaggle.json` 放到 `~/.kaggle/`）：

```bash
pip install kaggle
kaggle datasets download -d yijiajia/taobao-userbehavior -p data --unzip
mv data/UserBehavior.csv data/UserBehavior.csv  # 若解压后文件名不同，改成 UserBehavior.csv
```

### 方式二：多线程下载脚本

本仓库 `dl.py` 是分 8 线程下载并拼接的脚本（Kaggle 下载入口会跳转，脚本先拿签名地址再分段请求）。把脚本里的 `OUT` 和 `TMP` 改成你本机的绝对路径后运行：

```bash
python dl.py
```

### 校验

下载完成后应看到：

```bash
$ wc -l UserBehavior.csv
12256907 UserBehavior.csv   # 含 1 行表头
```

## 口径提醒

这份数据的时间只到小时，同一用户同一商品同一行为在同一小时内会被重复记录，因此：

- 漏斗、转化率的常规做法是按**行为次数**统计（与天池官方 notebook 一致）；
- 如果要做用户级路径漏斗，需要先明确去重规则和先后顺序，两种口径的数字会差很多，不要混着用。

仓库 README 与 `analysis.py` 用的是行为次数口径，并单独给出 user-item 去重的对照结果。
