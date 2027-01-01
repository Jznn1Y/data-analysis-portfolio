import importlib.util
import json
import math
from pathlib import Path

import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
ECO_DIR = ROOT / "projects" / "01-taobao-conversion-funnel"
ECO_CSV = ECO_DIR / "data" / "UserBehavior.csv"
AB_CSV = ROOT / "projects" / "02-cookie-cats-ab-test" / "data" / "cookie_cats.csv"
OUT = ROOT / "docs" / "data.json"

_spec = importlib.util.spec_from_file_location("taobao_queries", ECO_DIR / "queries.py")
queries = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(queries)


def z_test_two_prop(x1: int, n1: int, x2: int, n2: int) -> dict:
    p1, p2 = x1 / n1, x2 / n2
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se if se else 0.0
    diff_se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return {
        "diff_pp": round((p1 - p2) * 100, 2),
        "z": round(z, 3),
        "p": round(float(2 * stats.norm.sf(abs(z))), 4),
        "ci_low_pp": round(((p1 - p2) - 1.96 * diff_se) * 100, 2),
        "ci_high_pp": round(((p1 - p2) + 1.96 * diff_se) * 100, 2),
    }


def chi2_two_groups(n1: int, n2: int) -> dict:
    total = n1 + n2
    res = stats.chisquare([n1, n2], [total / 2, total / 2])
    return {
        "share_a": round(n1 / total * 100, 2),
        "chi2": round(float(res.statistic), 3),
        "p": round(float(res.pvalue), 4),
    }


def build_ecommerce() -> dict:
    con = queries.connect(ECO_CSV)
    try:
        q = queries.quality(con)
        f = queries.funnel(con)
        d = queries.funnel_dedup(con)
        u = queries.users(con)
        daily = queries.daily(con)
        gaps = queries.repurchase_gaps(con)
        hourly = queries.hourly(con)
        peak_share = queries.peak_share(con)
        mapping = queries.intent_mapping(con)
        freq = queries.purchase_freq(con)
        r = queries.rfm(con)
    finally:
        con.close()

    pv, fav, cart, buy = f["pv"], f["fav"], f["cart"], f["buy"]
    intent = fav + cart
    promo_rows = daily[daily["d"].astype(str) == "2014-12-12"]
    if promo_rows.empty:
        raise SystemExit("数据中缺少 2014-12-12，无法计算双十二对比。")
    double12 = promo_rows.iloc[0]
    weekday = daily[daily["d"].astype(str) != "2014-12-12"]
    freq_total = int(freq["buyers"].sum())
    gap_total = int(gaps["n"].sum())
    n_arpu = weekday["buy"].sum() / weekday["uv"].sum()
    n_arppu = weekday["buy"].sum() / weekday["payers"].sum()
    p_arpu = double12["buy"] / double12["uv"]
    p_arppu = double12["buy"] / double12["payers"]

    rfm_info = [
        ((1, 1), "价值客户", "近期有购买、频次高，重点维护"),
        ((1, 0), "可发展客户", "近期有购买、频次低，提升复购"),
        ((0, 1), "可保持客户", "频次高、近期未购买，主动召回"),
        ((0, 0), "需挽留客户", "近期未购买、频次低，低成本触达"),
    ]
    rfm_counts = r["counts"]
    rfm_total = sum(rfm_counts.values())

    return {
        "source": "阿里天池 · 淘宝用户购物行为（2014-11-18 至 2014-12-18）",
        "kpi": {
            "pv": pv,
            "intent": intent,
            "buy": buy,
            "fav": fav,
            "cart": cart,
            "uv": u["uv"],
            "buyer": u["buyer"],
            "repeat_rate": round(u["repeat_buyer"] / u["buyer"] * 100, 2) if u["buyer"] else 0,
            "pv_buy": queries.rates(pv, intent, buy)["pv_buy"],
            "days": int(len(daily)),
        },
        "quality": {
            "rows": q["rows"],
            "dup_rows": q["dup_rows"],
            "dedup_rows": q["rows"] - q["dup_rows"],
            "null_geohash": q["null_geohash"],
            "dedup_pv_intent": round(d["intent"] / d["pv"] * 100, 2),
            "dedup_intent_buy": round(d["buy"] / d["intent"] * 100, 2),
        },
        "funnel": [
            {"stage": "浏览", "value": pv},
            {"stage": "意向（收藏或加购）", "value": intent},
            {"stage": "购买", "value": buy},
        ],
        "rates": queries.rates(pv, intent, buy),
        "daily": [
            {
                "date": (row.d.strftime("%m-%d") if hasattr(row.d, "strftime") else str(row.d)[5:]),
                "pv": int(row.pv),
                "intent": int(row.intent),
                "buy": int(row.buy),
                "uv": int(row.uv),
                "arpu": round(row.buy / row.uv, 2),
                "arppu": round(row.buy / row.payers, 2) if row.payers else 0,
            }
            for row in daily.itertuples()
        ],
        "double12": {
            "promo": {**queries.rates(int(double12.pv), int(double12.intent), int(double12.buy)),
                      "pv": int(double12.pv), "buy": int(double12.buy)},
            "normal": {**queries.rates(int(weekday["pv"].sum()), int(weekday["intent"].sum()),
                                       int(weekday["buy"].sum())),
                       "pv": int(weekday["pv"].sum()), "buy": int(weekday["buy"].sum())},
        },
        "traffic": {
            "peak_hour": int(hourly.loc[hourly["pv"].idxmax(), "h"]),
            "peak_share": peak_share,
            "pv_mult": round(double12["pv"] / weekday["pv"].mean(), 2),
            "uv_mult": round(double12["uv"] / weekday["uv"].mean(), 2),
            "buy_mult": round(double12["buy"] / weekday["buy"].mean(), 2),
        },
        "gaps": [
            {"bucket": row.gap_bucket, "n": int(row.n), "share": round(row.n / gap_total * 100, 1)}
            for row in gaps.itertuples()
        ],
        "within10d": round(
            gaps[gaps["gap_bucket"].isin(["1-3天", "4-7天", "8-10天"])]["n"].sum() / gap_total * 100, 1
        ),
        "hourly": [
            {"hour": int(row.h), "pv": round(row.pv), "uv": round(row.uv)}
            for row in hourly.itertuples()
        ],
        "intent_mapping": [{"kind": row[0], "conv": row[2]} for row in mapping],
        "freq": [
            {"bucket": row.bucket, "buyers": int(row.buyers), "avg": float(row.avg_orders),
             "share": round(row.buyers / freq_total * 100, 1)}
            for row in freq.itertuples()
        ],
        "arpu": {
            "normal": {"arpu": round(n_arpu, 2), "arppu": round(n_arppu, 2)},
            "promo": {"arpu": round(p_arpu, 2), "arppu": round(p_arppu, 2)},
        },
        "rfm": {
            "avg_r": r["avg_r"],
            "avg_f": r["avg_f"],
            "segments": [
                {"label": label, "users": rfm_counts.get(k, 0),
                 "share": round(rfm_counts.get(k, 0) / rfm_total * 100, 1), "note": note}
                for k, label, note in rfm_info
            ],
        },
    }


def build_abtest() -> dict:
    if not AB_CSV.exists():
        raise SystemExit(f"找不到数据文件：{AB_CSV}\nCookie Cats 数据随仓库附带，请检查仓库是否完整。")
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
            "below_gate30": round((df["sum_gamerounds"] < 30).mean() * 100, 1),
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
