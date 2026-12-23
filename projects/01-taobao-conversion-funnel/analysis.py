from __future__ import annotations

import math
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "UserBehavior.csv"
FIG = BASE / "figures"

THREADS = 4
DPI = 160

C_BROWSE = "#2F6FD0"
C_INTENT = "#E8863A"
C_BUY = "#2E9B6B"
C_GAP = "#3E9E94"
C_HL = "#C0392B"
C_GOLD = "#D9A441"
C_GRID = "#E8EDF3"


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.sans-serif": [
                "Microsoft YaHei",
                "SimHei",
                "Noto Sans CJK SC",
                "DejaVu Sans",
            ],
            "axes.unicode_minus": False,
            "figure.dpi": 110,
            "savefig.dpi": DPI,
            "axes.titlesize": 14,
            "axes.labelsize": 11,
            "xtick.labelsize": 10,
            "ytick.labelsize": 10,
            "axes.edgecolor": "#BBBBBB",
            "axes.grid": True,
            "grid.color": C_GRID,
            "grid.linewidth": 0.8,
            "axes.axisbelow": True,
        }
    )


def clean_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def savefig(name: str) -> None:
    path = FIG / name
    plt.tight_layout()
    plt.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close()
    print(f"图已保存：{path.relative_to(BASE)}")


def load_data() -> duckdb.DuckDBPyConnection:
    if not DATA.exists():
        raise SystemExit(f"找不到数据文件：{DATA}\n请先按 data/README.md 下载到该目录。")

    con = duckdb.connect()
    con.execute(f"SET threads={THREADS}")
    con.execute(
        f"""
    CREATE VIEW ub AS
    SELECT CAST(user_id AS BIGINT) AS user_id,
           CAST(item_id AS BIGINT) AS item_id,
           CAST(behavior_type AS INT) AS behavior_type,
           user_geohash,
           CAST(item_category AS BIGINT) AS item_category,
           CAST(strptime(time, '%Y-%m-%d %H') AS TIMESTAMP) AS ts
    FROM read_csv('{DATA.as_posix().replace("'", "''")}', header=true, columns={{
      'user_id':'VARCHAR', 'item_id':'VARCHAR', 'behavior_type':'VARCHAR',
      'user_geohash':'VARCHAR', 'item_category':'VARCHAR', 'time':'VARCHAR'}});
    """
    )
    return con


def analyze_quality(con: duckdb.DuckDBPyConnection) -> None:
    section("数据质量")
    total, users, items, cats, null_geo = con.execute(
        """
    SELECT count(*), count(DISTINCT user_id), count(DISTINCT item_id), count(DISTINCT item_category),
           count(*) FILTER (WHERE user_geohash IS NULL OR user_geohash='')
    FROM ub
    """
    ).fetchone()
    dup_rows = con.execute(
        """
    SELECT COALESCE(SUM(c - 1), 0)
    FROM (SELECT user_id, item_id, behavior_type, ts, count(*) AS c
          FROM ub GROUP BY 1, 2, 3, 4 HAVING c > 1)
    """
    ).fetchone()[0]
    print(f"记录 {total:,} 条，用户 {users:,} 人，商品 {items:,} 个，品类 {cats:,} 个")
    print(f"同用户-商品-行为-小时重复 {dup_rows:,} 条（{dup_rows / total * 100:.1f}%），去重后 {total - dup_rows:,} 条")
    print(f"user_geohash 缺失 {null_geo:,} 条")


def analyze_traffic(con: duckdb.DuckDBPyConnection) -> None:
    section("流量分析")
    daily = con.execute(
        """
    SELECT CAST(ts AS DATE) AS d,
           count(*) FILTER (WHERE behavior_type=1) AS pv,
           count(DISTINCT user_id) AS uv,
           count(*) FILTER (WHERE behavior_type=4) AS buy
    FROM ub GROUP BY 1 ORDER BY 1
    """
    ).fetchdf()
    promo_rows = daily[daily["d"].astype(str) == "2014-12-12"]
    if promo_rows.empty:
        raise SystemExit("数据中缺少 2014-12-12，无法计算双十二对比。")
    promo = promo_rows.iloc[0]
    normal = daily[daily["d"].astype(str) != "2014-12-12"]
    print(
        f"双十二：浏览 {int(promo.pv):,}（平日 {promo.pv / normal.pv.mean():.2f} 倍），"
        f"访客 {int(promo.uv):,}（{promo.uv / normal.uv.mean():.2f} 倍），"
        f"购买 {int(promo.buy):,}（{promo.buy / normal.buy.mean():.2f} 倍）"
    )

    hourly = con.execute(
        """
    WITH h AS (
      SELECT CAST(ts AS DATE) AS d, hour(ts) AS h,
             count(*) FILTER (WHERE behavior_type=1) AS pv,
             count(DISTINCT CASE WHEN behavior_type=1 THEN user_id END) AS uv
      FROM ub GROUP BY 1, 2
    )
    SELECT h, avg(pv) AS pv, avg(uv) AS uv FROM h GROUP BY 1 ORDER BY 1
    """
    ).fetchdf()
    peak_share = con.execute(
        """
    SELECT round(sum(behavior_type=1 AND hour(ts) BETWEEN 19 AND 22) * 100.0 / sum(behavior_type=1), 2)
    FROM ub
    """
    ).fetchone()[0]
    top = hourly.loc[hourly["pv"].idxmax()]
    print(f"浏览高峰在 {int(top.h)} 点，日均 {int(top.pv):,} 次；19–22 点占全部浏览的 {peak_share}%")

    hours = hourly["h"].astype(int).tolist()
    fig, ax = plt.subplots(figsize=(8.4, 4.4))
    ax.bar(hours, hourly["pv"], color=C_BROWSE, width=0.62, label="日均浏览")
    ax.axvspan(18.5, 22.5, color=C_GOLD, alpha=0.10)
    ax.text(
        20.5,
        hourly["pv"].max() * 1.03,
        f"19–22 点占浏览 {peak_share}%",
        ha="center",
        va="bottom",
        fontsize=9.5,
        color="#8A6A1F",
    )
    ax.set_xticks(hours)
    ax.set_xticklabels([str(h) for h in hours], fontsize=8)
    ax.set_xlim(-0.6, 23.6)
    ax.set_ylim(0, hourly["pv"].max() * 1.16)
    ax.set_xlabel("小时")
    ax.set_ylabel("日均浏览次数")

    ax2 = ax.twinx()
    ax2.plot(hours, hourly["uv"], color=C_INTENT, lw=2, marker="o", ms=3, label="日均访客")
    ax2.set_ylabel("日均独立访客", color=C_INTENT)
    ax2.tick_params(axis="y", labelcolor=C_INTENT)
    ax2.spines["top"].set_visible(False)
    ax2.grid(False)

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper left")
    ax.set_title("用户行为的时段分布")
    clean_axes(ax)
    savefig("traffic_hourly.png")


def analyze_funnel(con: duckdb.DuckDBPyConnection) -> None:
    section("整体漏斗（行为次数口径）")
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

    d_pv, d_intent, d_buy = con.execute(
        """
    SELECT sum(behavior_type=1), sum(behavior_type IN (2, 3)), sum(behavior_type=4)
    FROM (SELECT DISTINCT user_id, item_id, behavior_type, ts FROM ub)
    """
    ).fetchone()
    print(
        f"去重后：浏览 {d_pv:,} / 意向 {d_intent:,} / 购买 {d_buy:,}，"
        f"浏览→意向 {d_intent / d_pv * 100:.2f}%，意向→购买 {d_buy / d_intent * 100:.2f}%"
    )

    stages = [pv, fav + cart, buy]
    fig, ax = plt.subplots(figsize=(8.2, 5))
    bars = ax.bar(
        ["浏览", "收藏或加购", "购买"],
        stages,
        color=[C_BROWSE, C_INTENT, C_BUY],
        width=0.55,
    )
    for bar, value in zip(bars, stages):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value,
            f"{value:,}",
            ha="center",
            va="bottom",
            fontsize=11,
        )

    for i, (rate, label) in enumerate(
        [(pv_intent, "浏览→意向"), (intent_buy, "意向→购买")]
    ):
        lo, hi = stages[i + 1], stages[i]
        ax.annotate(
            "",
            xy=(i + 0.72, lo * 1.15),
            xytext=(i + 0.28, hi * 0.85),
            arrowprops=dict(arrowstyle="->", color="#888888", lw=1.2),
        )
        ax.text(
            i + 0.5,
            math.sqrt(lo * hi) * 1.15,
            f"{label} {rate}%",
            ha="center",
            va="center",
            fontsize=10.5,
            color="#333333",
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#CCCCCC", alpha=0.9),
        )

    ax.set_yscale("log")
    ax.set_ylabel("行为次数（对数刻度）")
    ax.set_title("整体转化漏斗（行为次数口径）")
    ax.set_ylim(bottom=stages[-1] / 4, top=stages[0] * 3)
    clean_axes(ax)
    savefig("funnel.png")


def analyze_double12(con: duckdb.DuckDBPyConnection) -> None:
    section("双十二 vs 平日")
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
        print(
            f"{r[0]}：浏览 {r[1]:,} 意向 {r[2]:,} 购买 {r[3]:,} "
            f"| 浏览→意向 {r[4]}% 意向→购买 {r[5]}%"
        )

    labels = [r[0] for r in rows]
    pv_intent_vals = [r[4] for r in rows]
    intent_buy_vals = [r[5] for r in rows]
    x = list(range(len(labels)))

    fig, ax = plt.subplots(figsize=(7.6, 4.8))
    ax.bar(
        [i - 0.19 for i in x],
        pv_intent_vals,
        width=0.38,
        label="浏览→意向",
        color=C_BROWSE,
    )
    bars = ax.bar(
        [i + 0.19 for i in x],
        intent_buy_vals,
        width=0.38,
        label="意向→购买",
        color=C_INTENT,
    )
    for i, v in enumerate(pv_intent_vals):
        ax.text(i - 0.19, v, f"{v}%", ha="center", va="bottom", fontsize=10)
    for i, b in enumerate(bars):
        v = intent_buy_vals[i]
        ax.text(
            b.get_x() + b.get_width() / 2,
            v,
            f"{v}%",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
            color=C_HL,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("转化率 (%)")
    ax.set_ylim(0, max(intent_buy_vals) * 1.18)
    ax.set_title("双十二与平日的转化对比")
    ax.legend(frameon=False, loc="upper left")
    clean_axes(ax)
    savefig("double12_compare.png")


def analyze_intent_mapping(con: duckdb.DuckDBPyConnection) -> None:
    section("加购与收藏的成交转化（user-item 去重）")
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


def analyze_repurchase(con: duckdb.DuckDBPyConnection) -> None:
    section("复购率")
    buyer, repeat_buyer, repeat_rate = con.execute(
        """
    SELECT count(*), sum(nday>=2), ROUND(sum(nday>=2)*100.0/count(*), 2)
    FROM (SELECT user_id, count(DISTINCT CAST(ts AS DATE)) AS nday
          FROM ub WHERE behavior_type=4 GROUP BY user_id)
    """
    ).fetchone()
    print(f"购买用户 {buyer:,}，其中两天及以上有购买 {repeat_buyer:,}，复购率 {repeat_rate}%")

    section("复购间隔（相邻两次购买日的间隔）")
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
        print(f"{lab}：{n:,}（{n * 100.0 / total_gap:.1f}%）")
    print(f"10 天内复购占比：{sum(gap_counts[:3]) * 100.0 / total_gap:.1f}%")

    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    bars = ax.bar(gap_labels, gap_counts, color=C_GAP, width=0.58)
    for bar, n in zip(bars, gap_counts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            n,
            f"{n * 100.0 / total_gap:.1f}%",
            ha="center",
            va="bottom",
            fontsize=10,
        )
    ax.set_ylabel("次数")
    ax.set_ylim(0, max(gap_counts) * 1.18)
    ax.set_title("复购间隔分布（相邻两次购买日）")

    cum = [sum(gap_counts[: i + 1]) * 100.0 / total_gap for i in range(len(gap_counts))]
    ax2 = ax.twinx()
    ax2.plot(
        gap_labels,
        cum,
        "o-",
        color=C_INTENT,
        lw=1.8,
        ms=5,
        label="累计占比",
    )
    ax2.set_ylabel("累计占比 (%)", color=C_INTENT)
    ax2.set_ylim(0, 105)
    ax2.tick_params(axis="y", labelcolor=C_INTENT)
    ax2.spines["top"].set_visible(False)
    ax2.grid(False)
    ax2.legend(frameon=False, loc="center right")

    clean_axes(ax)
    savefig("repurchase_gap.png")


def analyze_purchase_freq(con: duckdb.DuckDBPyConnection) -> None:
    section("购买次数分布")
    rows = con.execute(
        """
    WITH f AS (SELECT user_id, count(*) AS n FROM ub WHERE behavior_type=4 GROUP BY 1)
    SELECT CASE WHEN n=1 THEN '1 次' WHEN n<=5 THEN '2–5 次' WHEN n<=10 THEN '6–10 次'
                WHEN n<=20 THEN '11–20 次' WHEN n<=50 THEN '21–50 次' ELSE '50 次以上' END AS bucket,
           count(*) AS buyers, round(avg(n), 1) AS avg_orders, min(n) AS ord
    FROM f GROUP BY bucket ORDER BY ord
    """
    ).fetchdf()
    total = rows["buyers"].sum()
    for r in rows.itertuples():
        print(f"{r.bucket}：{r.buyers:,} 人（{r.buyers / total * 100:.1f}%），人均 {r.avg_orders} 次")
    within10 = rows.iloc[:3]["buyers"].sum() / total * 100
    print(f"购买 10 次以内的用户占比：{within10:.1f}%")

    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    bars = ax.bar(rows["bucket"], rows["buyers"], color=C_INTENT, width=0.58)
    for bar, n in zip(bars, rows["buyers"]):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            n,
            f"{n / total * 100:.1f}%",
            ha="center",
            va="bottom",
            fontsize=10,
        )
    ax.set_ylabel("用户数（人）")
    ax.set_ylim(0, rows["buyers"].max() * 1.18)
    ax.set_title("购买用户的购买次数分布")
    clean_axes(ax)
    savefig("purchase_freq.png")


def analyze_arpu(con: duckdb.DuckDBPyConnection) -> None:
    section("ARPU 与 ARPPU（以购买次数近似）")
    rows = con.execute(
        """
    SELECT CAST(ts AS DATE) AS d,
           count(DISTINCT user_id) AS dau,
           count(DISTINCT CASE WHEN behavior_type=4 THEN user_id END) AS payers,
           count(*) FILTER (WHERE behavior_type=4) AS buy
    FROM ub GROUP BY 1 ORDER BY 1
    """
    ).fetchdf()
    promo = rows[rows["d"].astype(str) == "2014-12-12"].iloc[0]
    normal = rows[rows["d"].astype(str) != "2014-12-12"]
    n_arpu = normal["buy"].sum() / normal["dau"].sum()
    n_arppu = normal["buy"].sum() / normal["payers"].sum()
    p_arpu = promo["buy"] / promo["dau"]
    p_arppu = promo["buy"] / promo["payers"]
    print(f"平日 ARPU {n_arpu:.2f}，ARPPU {n_arppu:.2f}")
    print(f"双十二 ARPU {p_arpu:.2f}，ARPPU {p_arppu:.2f}")

    x = [0, 1]
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    b1 = ax.bar([i - 0.19 for i in x], [n_arpu, n_arppu], width=0.38, label="平日", color=C_BROWSE)
    b2 = ax.bar([i + 0.19 for i in x], [p_arpu, p_arppu], width=0.38, label="双十二", color=C_INTENT)
    for bars in (b1, b2):
        for bar in bars:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                f"{bar.get_height():.2f}",
                ha="center",
                va="bottom",
                fontsize=10,
            )
    ax.set_xticks(x)
    ax.set_xticklabels(["ARPU", "ARPPU"])
    ax.set_ylabel("购买次数 / 人")
    ax.set_ylim(0, max(n_arppu, p_arppu) * 1.2)
    ax.set_title("ARPU 与 ARPPU：双十二 vs 平日")
    ax.legend(frameon=False)
    clean_axes(ax)
    savefig("arpu_compare.png")


def analyze_rfm(con: duckdb.DuckDBPyConnection) -> None:
    section("RFM 用户分层")
    rows = con.execute(
        """
    WITH f AS (
      SELECT user_id,
             date_diff('day', max(CAST(ts AS DATE)), DATE '2014-12-18') AS recency,
             count(*) AS freq
      FROM ub WHERE behavior_type=4 GROUP BY 1
    ),
    g AS (SELECT recency, freq, avg(recency) OVER () AS ar, avg(freq) OVER () AS af FROM f)
    SELECT CASE WHEN recency <= ar THEN 1 ELSE 0 END AS r,
           CASE WHEN freq > af THEN 1 ELSE 0 END AS f,
           count(*) AS users,
           round(any_value(ar), 2) AS avg_r,
           round(any_value(af), 2) AS avg_f
    FROM g GROUP BY 1, 2
    """
    ).fetchall()
    avg_r, avg_f = rows[0][3], rows[0][4]

    info = {
        (1, 1): ("价值客户", C_BUY),
        (1, 0): ("可发展客户", C_BROWSE),
        (0, 1): ("可保持客户", C_GOLD),
        (0, 0): ("需挽留客户", C_HL),
    }
    counts = {(r, f): n for r, f, n, _, _ in rows}
    total = sum(counts.values())
    order = [(1, 1), (1, 0), (0, 1), (0, 0)]
    labels = [info[k][0] for k in order]
    values = [counts.get(k, 0) for k in order]
    colors = [info[k][1] for k in order]
    print(f"划分阈值：平均最近购买间隔 {avg_r} 天，平均购买次数 {avg_f} 次")
    for lab, v in zip(labels, values):
        print(f"{lab}：{v:,} 人（{v / total * 100:.1f}%）")

    fig, ax = plt.subplots(figsize=(7.8, 4.2))
    bars = ax.barh(labels[::-1], values[::-1], color=colors[::-1], height=0.55)
    for bar, n in zip(bars, values[::-1]):
        ax.text(
            n,
            bar.get_y() + bar.get_height() / 2,
            f" {n:,}（{n / total * 100:.1f}%）",
            va="center",
            fontsize=10,
        )
    ax.set_xlim(0, max(values) * 1.25)
    ax.set_xlabel("用户数（人）")
    ax.set_title(f"RFM 用户分层（购买用户 {total:,} 人）")
    clean_axes(ax)
    ax.grid(axis="y", visible=False)
    savefig("rfm_segments.png")


def main() -> None:
    setup_style()
    FIG.mkdir(exist_ok=True)
    con = load_data()
    try:
        analyze_quality(con)
        analyze_traffic(con)
        analyze_funnel(con)
        analyze_double12(con)
        analyze_intent_mapping(con)
        analyze_repurchase(con)
        analyze_purchase_freq(con)
        analyze_arpu(con)
        analyze_rfm(con)
    finally:
        con.close()
    print("\n分析完成，图表已保存到 figures/。")


if __name__ == "__main__":
    main()
