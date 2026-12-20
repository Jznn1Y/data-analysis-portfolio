"""淘宝用户行为转化分析：漏斗、复购、大促对比。

数据：阿里天池「淘宝用户购物行为」数据集（2014-11-18 至 2014-12-18，约 1225 万条）。
     把 UserBehavior.csv 放到 data/ 目录后运行本脚本即可复现 README 里的全部数字。
     数据下载方式见 data/README.md。

依赖：pip install duckdb pandas matplotlib
运行：python analysis.py

口径与数字与 README 完全一致；本脚本只做结构整理与可视化增强。
"""

from __future__ import annotations

import math
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------
BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "UserBehavior.csv"
FIG = BASE / "figures"

THREADS = 4
DPI = 160

# 统一配色：蓝=浏览，橙=意向，绿=购买，青=复购，金=强调
C_BROWSE = "#3B6EA8"
C_INTENT = "#E8863A"
C_BUY = "#4B9B6E"
C_GAP = "#4FA8A0"
C_HL = "#C0392B"
C_GRID = "#E8E8E8"


def setup_style() -> None:
    """统一中文字体、字号与轻量网格，去掉多余边框。"""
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
    """去掉上、右边框，保留水平网格。"""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def line(title: str) -> None:
    print(f"\n=== {title} ===")


def savefig(name: str) -> None:
    path = FIG / name
    plt.tight_layout()
    plt.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close()
    print(f"图已保存：{path.relative_to(BASE)}")


def load_data() -> duckdb.DuckDBPyConnection:
    """读取 CSV 并建立 ub 视图；缺数据时给出明确提示。"""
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
           CAST(strptime(time, '%Y-%m-%d %H') AS TIMESTAMP) AS ts
    FROM read_csv('{DATA.as_posix()}', header=true, columns={{
      'user_id':'VARCHAR', 'item_id':'VARCHAR', 'behavior_type':'VARCHAR',
      'user_geohash':'VARCHAR', 'item_category':'VARCHAR', 'time':'VARCHAR'}});
    """
    )
    return con


# ---------------------------------------------------------------------------
# 1. 整体漏斗（行为次数口径）
# ---------------------------------------------------------------------------
def analyze_funnel(con: duckdb.DuckDBPyConnection) -> None:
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

    # 在柱间标出两段转化率，让「瓶颈在浏览→意向」一眼可见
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


# ---------------------------------------------------------------------------
# 2. 双十二 vs 平日（同一口径）
# ---------------------------------------------------------------------------
def analyze_double12(con: duckdb.DuckDBPyConnection) -> None:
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
        # 双十二的意向→购买是核心结论，用强调色突出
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


# ---------------------------------------------------------------------------
# 3. 复购率与复购间隔
# ---------------------------------------------------------------------------
def analyze_repurchase(con: duckdb.DuckDBPyConnection) -> None:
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

    # 叠加累计占比折线，让「10 天内合计 93.4%」直接可见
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


# ---------------------------------------------------------------------------
# 4. 加购 vs 收藏：最终被同一用户买走的比例（user-item 去重）
# ---------------------------------------------------------------------------
def analyze_intent_mapping(con: duckdb.DuckDBPyConnection) -> None:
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


def main() -> None:
    setup_style()
    FIG.mkdir(exist_ok=True)
    con = load_data()
    try:
        analyze_funnel(con)
        analyze_double12(con)
        analyze_repurchase(con)
        analyze_intent_mapping(con)
    finally:
        con.close()
    print("\n全部指标复现完成。口径说明见 README.md。")


if __name__ == "__main__":
    main()
