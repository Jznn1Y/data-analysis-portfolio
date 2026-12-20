"""生成在线看板所需的数据文件 docs/data.json。

数据来源与两个分析项目一致：
  - 电商：阿里天池「淘宝用户购物行为」UserBehavior.csv（需自行下载到 projects/01-taobao-conversion-funnel/data/）
  - A/B：Cookie Cats 实验数据（随仓库附带）

运行：python analysis/build_dashboard.py
输出：docs/data.json
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
ECO_CSV = ROOT / "projects" / "01-taobao-conversion-funnel" / "data" / "UserBehavior.csv"
AB_CSV = ROOT / "projects" / "02-cookie-cats-ab-test" / "data" / "cookie_cats.csv"
OUT = ROOT / "docs" / "data.json"


def z_test_two_prop(x1: int, n1: int, x2: int, n2: int) -> dict:
    """双比例 z 检验（双侧），返回差值、标准误、z、p。"""
    p1, p2 = x1 / n1, x2 / n2
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se if se else 0.0
    p_value = 2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2))))
    diff_se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return {
        "diff_pp": round((p1 - p2) * 100, 2),
        "z": round(z, 3),
        "p": round(p_value, 5),
        "ci_low_pp": round(((p1 - p2) - 1.96 * diff_se) * 100, 2),
        "ci_high_pp": round(((p1 - p2) + 1.96 * diff_se) * 100, 2),
    }


def chi2_two_groups(n1: int, n2: int) -> dict:
    """两组样本量是否接近 50/50 的卡方检验（自由度 1）。"""
    total = n1 + n2
    exp = total / 2
    chi2 = (n1 - exp) ** 2 / exp + (n2 - exp) ** 2 / exp
    p_value = math.erfc(math.sqrt(chi2 / 2))
    return {"share_a": round(n1 / total * 100, 2), "chi2": round(chi2, 3), "p": round(p_value, 5)}


def build_ecommerce() -> dict:
    if not ECO_CSV.exists():
        raise SystemExit(f"找不到数据文件：{ECO_CSV}\n请先按 projects/01-taobao-conversion-funnel/data/README.md 下载。")

    con = duckdb.connect()
    con.execute("SET threads=4")
    con.execute(
        f"""
CREATE VIEW ub AS
SELECT CAST(user_id AS BIGINT) AS user_id,
       CAST(item_id AS BIGINT) AS item_id,
       CAST(behavior_type AS INT) AS behavior_type,
       CAST(strptime(time, '%Y-%m-%d %H') AS TIMESTAMP) AS ts
FROM read_csv('{ECO_CSV.as_posix()}', header=true, columns={{
  'user_id':'VARCHAR', 'item_id':'VARCHAR', 'behavior_type':'VARCHAR',
  'user_geohash':'VARCHAR', 'item_category':'VARCHAR', 'time':'VARCHAR'}});
"""
    )

    pv, fav, cart, buy = con.execute(
        "SELECT SUM(behavior_type=1), SUM(behavior_type=2), SUM(behavior_type=3), SUM(behavior_type=4) FROM ub"
    ).fetchone()

    uv, buyer, repeat_buyer = con.execute(
        """
SELECT (SELECT count(DISTINCT user_id) FROM ub),
       (SELECT count(DISTINCT user_id) FROM ub WHERE behavior_type=4),
       (SELECT count(*) FROM (SELECT user_id FROM ub WHERE behavior_type=4
                              GROUP BY user_id HAVING count(DISTINCT CAST(ts AS DATE)) >= 2))
"""
    ).fetchone()

    daily = con.execute(
        """
SELECT CAST(ts AS DATE) AS d,
       SUM(behavior_type=1) AS pv,
       SUM(behavior_type IN (2,3)) AS intent,
       SUM(behavior_type=4) AS buy,
       count(DISTINCT user_id) AS uv
FROM ub GROUP BY d ORDER BY d
"""
    ).fetchdf()

    gaps = con.execute(
        """
WITH d AS (SELECT DISTINCT user_id, CAST(ts AS DATE) AS dt FROM ub WHERE behavior_type=4),
g AS (SELECT date_diff('day', lag(dt) OVER (PARTITION BY user_id ORDER BY dt), dt) AS gap FROM d)
SELECT CASE WHEN gap<=3 THEN '1-3天' WHEN gap<=7 THEN '4-7天' WHEN gap<=10 THEN '8-10天'
            WHEN gap<=15 THEN '11-15天' ELSE '16天以上' END AS gap_bucket,
       count(*) AS n, min(gap) AS ord
FROM g WHERE gap IS NOT NULL GROUP BY gap_bucket ORDER BY ord
"""
    ).fetchdf()

    hourly = con.execute(
        """
SELECT hour(ts) AS h, SUM(behavior_type=1) AS pv, SUM(behavior_type=4) AS buy
FROM ub GROUP BY h ORDER BY h
"""
    ).fetchdf()

    double12 = daily[daily["d"].astype(str) == "2014-12-12"].iloc[0]
    weekday = daily[daily["d"].astype(str) != "2014-12-12"]

    def rates(pv_, intent_, buy_):
        return {
            "pv_intent": round(intent_ / pv_ * 100, 2) if pv_ else 0,
            "intent_buy": round(buy_ / intent_ * 100, 2) if intent_ else 0,
            "pv_buy": round(buy_ / pv_ * 100, 2) if pv_ else 0,
        }

    gap_total = int(gaps["n"].sum())

    return {
        "source": "阿里天池 · 淘宝用户购物行为（2014-11-18 至 2014-12-18）",
        "kpi": {
            "pv": int(pv),
            "intent": int(fav + cart),
            "buy": int(buy),
            "fav": int(fav),
            "cart": int(cart),
            "uv": int(uv),
            "buyer": int(buyer),
            "repeat_rate": round(repeat_buyer / buyer * 100, 2) if buyer else 0,
            "pv_buy": rates(pv, fav + cart, buy)["pv_buy"],
            "days": int(len(daily)),
        },
        "funnel": [
            {"stage": "浏览", "value": int(pv)},
            {"stage": "意向（收藏或加购）", "value": int(fav + cart)},
            {"stage": "购买", "value": int(buy)},
        ],
        "rates": rates(pv, fav + cart, buy),
        "daily": [
            {
                "date": (r.d.strftime("%m-%d") if hasattr(r.d, "strftime") else str(r.d)[5:]),
                "pv": int(r.pv),
                "intent": int(r.intent),
                "buy": int(r.buy),
                "uv": int(r.uv),
            }
            for r in daily.itertuples()
        ],
        "double12": {
            "promo": {**rates(int(double12.pv), int(double12.intent), int(double12.buy)),
                      "pv": int(double12.pv), "buy": int(double12.buy)},
            "normal": {**rates(int(weekday["pv"].sum()), int(weekday["intent"].sum()), int(weekday["buy"].sum())),
                       "pv": int(weekday["pv"].sum()), "buy": int(weekday["buy"].sum())},
        },
        "gaps": [
            {"bucket": r.gap_bucket, "n": int(r.n), "share": round(r.n / gap_total * 100, 1)}
            for r in gaps.itertuples()
        ],
        "within10d": round(gaps[gaps["gap_bucket"].isin(["1-3天", "4-7天", "8-10天"])]["n"].sum() / gap_total * 100, 1),
        "hourly": [{"hour": int(r.h), "pv": int(r.pv), "buy": int(r.buy)} for r in hourly.itertuples()],
    }


def build_abtest() -> dict:
    if not AB_CSV.exists():
        raise SystemExit(f"找不到数据文件：{AB_CSV}\nCookie Cats 数据应随仓库附带，请检查仓库是否完整。")
    df = pd.read_csv(AB_CSV)
    a = df[df["version"] == "gate_30"]
    b = df[df["version"] == "gate_40"]
    n1, n2 = len(a), len(b)
    r1_a, r1_b = int(a["retention_1"].sum()), int(b["retention_1"].sum())
    r7_a, r7_b = int(a["retention_7"].sum()), int(b["retention_7"].sum())

    buckets = [(0, 0, "0"), (1, 10, "1-10"), (11, 30, "11-30"), (31, 40, "31-40"),
               (41, 50, "41-50"), (51, 99, "51-99"), (100, 10**9, "100+")]
    layers = []
    for lo, hi, label in buckets:
        ga = a[(a["sum_gamerounds"] >= lo) & (a["sum_gamerounds"] <= hi)]
        gb = b[(b["sum_gamerounds"] >= lo) & (b["sum_gamerounds"] <= hi)]
        layers.append({
            "bucket": label,
            "n": int(len(ga) + len(gb)),
            "ret7_a": round(ga["retention_7"].mean() * 100, 2) if len(ga) else 0,
            "ret7_b": round(gb["retention_7"].mean() * 100, 2) if len(gb) else 0,
        })

    return {
        "source": "Kaggle · Mobile Games A/B Testing（Cookie Cats，90,189 名新玩家）",
        "kpi": {
            "n": int(n1 + n2),
            "n_a": int(n1),
            "n_b": int(n2),
            "ret1_a": round(r1_a / n1 * 100, 2),
            "ret1_b": round(r1_b / n2 * 100, 2),
            "ret7_a": round(r7_a / n1 * 100, 2),
            "ret7_b": round(r7_b / n2 * 100, 2),
            "median_rounds_a": float(a["sum_gamerounds"].median()),
            "median_rounds_b": float(b["sum_gamerounds"].median()),
        },
        "retention": [
            {"metric": "1 日留存", "a": round(r1_a / n1 * 100, 2), "b": round(r1_b / n2 * 100, 2),
             **z_test_two_prop(r1_a, n1, r1_b, n2)},
            {"metric": "7 日留存", "a": round(r7_a / n1 * 100, 2), "b": round(r7_b / n2 * 100, 2),
             **z_test_two_prop(r7_a, n1, r7_b, n2)},
        ],
        "split": chi2_two_groups(n1, n2),
        "layers": layers,
    }


def main() -> None:
    payload = {"ecommerce": build_ecommerce(), "abtest": build_abtest()}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"已生成 {OUT.relative_to(ROOT)}，{OUT.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
