"""淘宝用户行为转化分析：漏斗、复购、大促对比。

数据：阿里天池「淘宝用户购物行为」数据集（2014-11-18 至 2014-12-18，约 1225 万条）。
     把 UserBehavior.csv 放到 data/ 目录后运行本脚本即可复现 README 里的全部数字。
     数据下载方式见 data/README.md。

依赖：pip install duckdb pandas matplotlib
运行：python analysis.py
"""

from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "UserBehavior.csv"
FIG = BASE / "figures"
FIG.mkdir(exist_ok=True)

if not DATA.exists():
    raise SystemExit(f"找不到数据文件：{DATA}\n请先按 data/README.md 下载到该目录。")

# 中文字体：Windows 用微软雅黑，找不到时退回默认字体（图仍可读，标签可能显示为方块）
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

con = duckdb.connect()
con.execute("SET threads=4")
con.execute(
    f"""
CREATE VIEW ub AS
SELECT CAST(user_id AS BIGINT) AS user_id,
       CAST(item_id AS BIGINT) AS item_id,
       CAST(behavior_type AS INT) AS behavior_type,
       CAST(strptime(time, '%Y-%m-%d %H') AS TIMESTAMP) AS ts
FROM read_csv('{DATA.as_posix()}', header=true, columns={{
  'user_id':'VARCHAR', 'item_id':'VARCHAR', 'behavior_type':'VARCHAR',
  'user_geohash':'VARCHAR', 'item_category':'VARCHAR', 'time':'VARCHAR'}});
"""
)


def line(title):
    print(f"\n=== {title} ===")


def savefig(name):
    path = FIG / name
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()
    print(f"图已保存：{path.relative_to(BASE)}")


# 1. 整体漏斗（行为次数口径）
line("整体漏斗（行为次数口径）")
pv, fav, cart, buy, pv_intent, intent_buy, pv_buy = con.execute(
    """
SELECT SUM(behavior_type=1), SUM(behavior_type=2), SUM(behavior_type=3), SUM(behavior_type=4),
       ROUND(SUM(behavior_type=2 OR behavior_type=3)*100.0/SUM(behavior_type=1), 2),
       ROUND(SUM(behavior_type=4)*100.0/SUM(behavior_type=2 OR behavior_type=3), 2),
       ROUND(SUM(behavior_type=4)*100.0/SUM(behavior_type=1), 2)
FROM ub
"""
).fetchone()
print(f"浏览 {pv:,} / 收藏 {fav:,} / 加购 {cart:,} / 购买 {buy:,}")
print(f"浏览→意向 {pv_intent}%  意向→购买 {intent_buy}%  浏览→购买 {pv_buy}%")

# 收藏与加购没有先后关系，合并为一层「意向」，否则漏斗会出现后一环大于前一环
stages = [pv, fav + cart, buy]
plt.figure(figsize=(7, 4))
bars = plt.bar(["浏览", "收藏或加购", "购买"], stages, color=["#4C78A8", "#F58518", "#54A24B"])
for b, v in zip(bars, stages):
    plt.text(b.get_x() + b.get_width() / 2, v, f"{v:,}", ha="center", va="bottom", fontsize=10)
plt.title("整体转化漏斗（行为次数口径）")
plt.ylabel("行为次数")
plt.yscale("log")
savefig("funnel.png")

# 2. 双十二 vs 平日（同一口径）
line("双十二 vs 平日")
rows = con.execute(
    """
SELECT CASE WHEN CAST(ts AS DATE)=DATE '2014-12-12' THEN '双十二' ELSE '平日' END AS grp,
       SUM(behavior_type=1), SUM(behavior_type=2 OR behavior_type=3), SUM(behavior_type=4),
       ROUND(SUM(behavior_type=2 OR behavior_type=3)*100.0/SUM(behavior_type=1), 2),
       ROUND(SUM(behavior_type=4)*100.0/SUM(behavior_type=2 OR behavior_type=3), 2)
FROM ub GROUP BY grp ORDER BY grp
"""
).fetchall()
for r in rows:
    print(f"{r[0]}：浏览 {r[1]:,} 意向 {r[2]:,} 购买 {r[3]:,} | 浏览→意向 {r[4]}% 意向→购买 {r[5]}%")

labels = [r[0] for r in rows]
pv_intent_vals = [r[4] for r in rows]
intent_buy_vals = [r[5] for r in rows]
x = range(len(labels))
plt.figure(figsize=(7, 4))
plt.bar([i - 0.18 for i in x], pv_intent_vals, width=0.36, label="浏览→意向", color="#4C78A8")
plt.bar([i + 0.18 for i in x], intent_buy_vals, width=0.36, label="意向→购买", color="#F58518")
for i, v in enumerate(pv_intent_vals):
    plt.text(i - 0.18, v, f"{v}%", ha="center", va="bottom", fontsize=10)
for i, v in enumerate(intent_buy_vals):
    plt.text(i + 0.18, v, f"{v}%", ha="center", va="bottom", fontsize=10)
plt.xticks(list(x), labels)
plt.ylabel("转化率 (%)")
plt.title("双十二与平日的转化对比")
plt.legend()
savefig("double12_compare.png")

# 3. 复购率与复购间隔
line("复购率")
buyer, repeat_buyer, repeat_rate = con.execute(
    """
SELECT count(*), sum(nday>=2), ROUND(sum(nday>=2)*100.0/count(*), 2)
FROM (SELECT user_id, count(DISTINCT CAST(ts AS DATE)) AS nday
      FROM ub WHERE behavior_type=4 GROUP BY user_id)
"""
).fetchone()
print(f"购买用户 {buyer:,}，其中两天及以上有购买 {repeat_buyer:,}，复购率 {repeat_rate}%")

line("复购间隔（相邻两次购买日的间隔）")
gaps = con.execute(
    """
WITH d AS (SELECT DISTINCT user_id, CAST(ts AS DATE) AS dt FROM ub WHERE behavior_type=4),
g AS (SELECT date_diff('day', lag(dt) OVER (PARTITION BY user_id ORDER BY dt), dt) AS gap FROM d)
SELECT CASE WHEN gap<=3 THEN '1-3天' WHEN gap<=7 THEN '4-7天' WHEN gap<=10 THEN '8-10天'
            WHEN gap<=15 THEN '11-15天' ELSE '16天以上' END AS b,
       count(*) AS n
FROM g WHERE gap IS NOT NULL GROUP BY b ORDER BY min(gap)
"""
).fetchall()
gap_labels = [r[0] for r in gaps]
gap_counts = [r[1] for r in gaps]
total_gap = sum(gap_counts)
for lab, n in gaps:
    print(f"{lab}：{n:,}（{n*100.0/total_gap:.1f}%）")
print(f"10 天内复购占比：{sum(gap_counts[:3])*100.0/total_gap:.1f}%")

plt.figure(figsize=(7, 4))
plt.bar(gap_labels, gap_counts, color="#72B7B2")
plt.title("复购间隔分布（相邻两次购买日）")
plt.ylabel("次数")
savefig("repurchase_gap.png")

# 4. 加购 vs 收藏：最终被同一用户买走的比例（user-item 去重）
line("加购与收藏的成交转化（user-item 去重）")
for r in con.execute(
    """
WITH b AS (SELECT DISTINCT user_id, item_id FROM ub WHERE behavior_type=4)
SELECT '加购' AS kind, count(*) AS pairs,
       ROUND((SELECT count(*) FROM (SELECT DISTINCT user_id,item_id FROM ub WHERE behavior_type=3) c
              JOIN b USING(user_id,item_id))*100.0/count(*), 2) AS conv
FROM (SELECT DISTINCT user_id,item_id FROM ub WHERE behavior_type=3) c
UNION ALL
SELECT '收藏',
       count(*),
       ROUND((SELECT count(*) FROM (SELECT DISTINCT user_id,item_id FROM ub WHERE behavior_type=2) f
              JOIN b USING(user_id,item_id))*100.0/count(*), 2)
FROM (SELECT DISTINCT user_id,item_id FROM ub WHERE behavior_type=2) f
"""
).fetchall():
    print(f"{r[0]}：{r[2]}%")

print("\n全部指标复现完成。口径说明见 README.md。")
