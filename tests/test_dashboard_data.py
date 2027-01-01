"""看板数据 docs/data.json 的字段与口径自洽校验（不依赖原始数据）。"""
from __future__ import annotations


def test_funnel_and_rates(dashboard_data):
    e = dashboard_data["ecommerce"]
    kpi, rates = e["kpi"], e["rates"]
    assert [s["value"] for s in e["funnel"]] == [kpi["pv"], kpi["intent"], kpi["buy"]]
    assert kpi["intent"] == kpi["fav"] + kpi["cart"]
    assert (kpi["pv"], kpi["intent"], kpi["buy"]) == (11_550_581, 586_120, 120_205)
    assert rates["pv_intent"] == round(kpi["intent"] / kpi["pv"] * 100, 2) == 5.07
    assert rates["intent_buy"] == round(kpi["buy"] / kpi["intent"] * 100, 2) == 20.51
    assert rates["pv_buy"] == round(kpi["buy"] / kpi["pv"] * 100, 2) == 1.04
    assert kpi["pv_buy"] == rates["pv_buy"]


def test_quality(dashboard_data):
    q = dashboard_data["ecommerce"]["quality"]
    assert (q["rows"], q["dup_rows"]) == (12_256_906, 6_043_527)
    assert q["rows"] - q["dup_rows"] == q["dedup_rows"] == 6_213_379
    assert q["null_geohash"] == 8_334_824
    assert (q["dedup_pv_intent"], q["dedup_intent_buy"]) == (10.31, 18.69)


def test_daily_totals(dashboard_data):
    e = dashboard_data["ecommerce"]
    daily = e["daily"]
    assert len(daily) == e["kpi"]["days"] == 31
    assert sum(d["pv"] for d in daily) == e["kpi"]["pv"]
    assert sum(d["intent"] for d in daily) == e["kpi"]["intent"]
    assert sum(d["buy"] for d in daily) == e["kpi"]["buy"]
    for d in daily:
        assert d["arpu"] == round(d["buy"] / d["uv"], 2)

    promo = next(d for d in daily if d["date"] == "12-12")
    assert promo["pv"] == e["double12"]["promo"]["pv"] == 641_507
    assert promo["buy"] == e["double12"]["promo"]["buy"] == 15_251
    for grp in ("promo", "normal"):
        g = e["double12"][grp]
        assert g["pv_buy"] == round(g["buy"] / g["pv"] * 100, 2)
    assert e["double12"]["promo"]["intent_buy"] == 43.63
    assert e["double12"]["normal"]["intent_buy"] == 19.04


def test_traffic(dashboard_data):
    e = dashboard_data["ecommerce"]
    hourly = e["hourly"]
    assert len(hourly) == 24
    peak = max(hourly, key=lambda h: h["pv"])
    assert e["traffic"]["peak_hour"] == peak["hour"] == 21
    assert e["traffic"]["peak_share"] == 31.51
    assert (e["traffic"]["pv_mult"], e["traffic"]["uv_mult"], e["traffic"]["buy_mult"]) == (1.76, 1.19, 4.36)


def test_repurchase_and_frequency(dashboard_data):
    e = dashboard_data["ecommerce"]
    gaps = e["gaps"]
    assert [g["bucket"] for g in gaps] == ["1-3天", "4-7天", "8-10天", "11-15天", "16天以上"]
    assert [g["n"] for g in gaps] == [26297, 8951, 2387, 1737, 943]
    assert abs(sum(g["share"] for g in gaps) - 100) <= 0.2
    assert e["within10d"] == round(sum(g["n"] for g in gaps[:3]) / sum(g["n"] for g in gaps) * 100, 1) == 93.4

    freq = e["freq"]
    assert [f["bucket"] for f in freq] == ["1 次", "2–5 次", "6–10 次", "11–20 次", "21–50 次", "50 次以上"]
    assert sum(f["buyers"] for f in freq) == e["kpi"]["buyer"] == 8886
    assert abs(sum(f["share"] for f in freq) - 100) <= 0.2
    assert [f["share"] for f in freq] == [8.3, 26.8, 23.5, 22.2, 15.9, 3.2]


def test_intent_arpu_rfm(dashboard_data):
    e = dashboard_data["ecommerce"]
    assert {m["kind"]: m["conv"] for m in e["intent_mapping"]} == {"加购": 21.53, "收藏": 5.22}
    assert e["arpu"] == {"normal": {"arpu": 0.54, "arppu": 2.32},
                         "promo": {"arpu": 1.98, "arppu": 3.91}}

    rfm = e["rfm"]
    segs = rfm["segments"]
    assert (rfm["avg_r"], rfm["avg_f"]) == (5.81, 13.53)
    assert [s["label"] for s in segs] == ["价值客户", "可发展客户", "可保持客户", "需挽留客户"]
    assert sum(s["users"] for s in segs) == e["kpi"]["buyer"] == 8886
    assert abs(sum(s["share"] for s in segs) - 100) <= 0.2
    for s in segs:
        assert s["share"] == round(s["users"] / 8886 * 100, 1)


def test_ab_kpi_consistent(dashboard_data):
    ab = dashboard_data["abtest"]
    kpi = ab["kpi"]
    r1, r7 = ab["retention"]
    assert (r1["metric"], r7["metric"]) == ("1 日留存", "7 日留存")
    assert (kpi["ret1_a"], kpi["ret1_b"]) == (r1["a"], r1["b"])
    assert (kpi["ret7_a"], kpi["ret7_b"]) == (r7["a"], r7["b"])
    assert r1["diff_pp"] == round(r1["a"] - r1["b"], 2) == 0.59
    assert r7["diff_pp"] == round(r7["a"] - r7["b"], 2) == 0.82
    assert r7["ci_low_pp"] > 0  # 7 日留存差值区间不跨 0
    assert r1["ci_low_pp"] < 0 < r1["ci_high_pp"]
