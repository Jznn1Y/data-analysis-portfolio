"""Cookie Cats A/B 实验：从原始 CSV 复算，校验 README 与看板数字。"""
from __future__ import annotations

from scipy import stats


def test_sample_and_split(ab_df, dashboard_data):
    assert len(ab_df) == 90_189
    assert not ab_df["userid"].duplicated().any()
    assert int(ab_df.isna().sum().sum()) == 0
    n30 = int((ab_df["version"] == "gate_30").sum())
    n40 = int((ab_df["version"] == "gate_40").sum())
    assert (n30, n40) == (44_700, 45_489)
    kpi = dashboard_data["abtest"]["kpi"]
    assert (kpi["n"], kpi["n_a"], kpi["n_b"]) == (len(ab_df), n30, n40)
    assert kpi["below_gate30"] == round((ab_df["sum_gamerounds"] < 30).mean() * 100, 1) == 63.1


def test_srm_is_minor(ab_df, dashboard_data, dashboard_module):
    n30 = int((ab_df["version"] == "gate_30").sum())
    n40 = int((ab_df["version"] == "gate_40").sum())
    srm = stats.chisquare([n30, n40], [len(ab_df) / 2] * 2)
    assert round(float(srm.pvalue), 4) == 0.0086
    split = dashboard_module.chi2_two_groups(n30, n40)
    assert split == dashboard_data["abtest"]["split"]
    assert split["share_a"] == 49.56


def test_retention_numbers_match_readme(ab_by_analysis):
    r1, r7 = ab_by_analysis["retention_1"], ab_by_analysis["retention_7"]

    assert (r1["a1"], r1["a2"]) == (20034, 20119)
    assert round(r1["c30"] * 100, 2) == 44.82
    assert round(r1["c40"] * 100, 2) == 44.23
    assert round(r1["diff"] * 100, 2) == 0.59
    assert round(r1["p"], 4) == 0.0744

    assert (r7["a1"], r7["a2"]) == (8502, 8279)
    assert round(r7["c30"] * 100, 2) == 19.02
    assert round(r7["c40"] * 100, 2) == 18.20
    assert round(r7["diff"] * 100, 2) == 0.82
    assert round(r7["p"], 4) == 0.0016
    assert (round(r7["lo"] * 100, 2), round(r7["hi"] * 100, 2)) == (0.31, 1.33)
    assert round(min(r7["p"] * 2, 1), 4) == 0.0031


def test_rounds_and_segments(ab_analysis, ab_df, dashboard_data):
    kpi = dashboard_data["abtest"]["kpi"]
    rounds = ab_analysis.analyze_rounds(ab_df)
    assert (rounds["median_a"], rounds["median_b"]) == (kpi["median_rounds_a"], kpi["median_rounds_b"]) == (17.0, 16.0)
    assert round(rounds["cutoff"]) == 2013
    assert round(rounds["mean_a"], 2) == 51.13
    assert round(rounds["mean_b"], 2) == 51.06
    assert round(rounds["p"], 4) == 0.0502

    seg = ab_analysis.compute_segments(ab_df)
    assert [s[0] for s in seg] == ["0", "1-10", "11-30", "31-40", "41-50", "51-99", "100+"]
    readme = {"0": (0.8, 0.6), "1-10": (1.9, 1.9), "11-30": (8.6, 7.8), "31-40": (16.2, 15.8),
              "41-50": (23.1, 20.8), "51-99": (37.9, 33.1), "100+": (71.1, 71.0)}
    assert {name: (round(p30, 1), round(p40, 1)) for name, p30, p40, _ in seg} == readme

    layers = [{"bucket": name, "n": n, "ret7_a": round(p30, 2), "ret7_b": round(p40, 2)}
              for name, p30, p40, n in seg]
    assert layers == dashboard_data["abtest"]["layers"]


def test_dashboard_matches_analysis(ab_by_analysis, dashboard_data, dashboard_module):
    ab = dashboard_data["abtest"]
    kpi = ab["kpi"]
    assert kpi["ret1_a"] == round(ab_by_analysis["retention_1"]["c30"] * 100, 2)
    assert kpi["ret1_b"] == round(ab_by_analysis["retention_1"]["c40"] * 100, 2)
    assert kpi["ret7_a"] == round(ab_by_analysis["retention_7"]["c30"] * 100, 2)
    assert kpi["ret7_b"] == round(ab_by_analysis["retention_7"]["c40"] * 100, 2)

    rows = {row["metric"]: row for row in ab["retention"]}
    for metric, key in [("1 日留存", "retention_1"), ("7 日留存", "retention_7")]:
        r, row = ab_by_analysis[key], rows[metric]
        assert row["a"] == round(r["c30"] * 100, 2)
        assert row["b"] == round(r["c40"] * 100, 2)
        assert row["diff_pp"] == round(r["diff"] * 100, 2)
        assert row["z"] == round(r["z"], 3)
        assert row["p"] == round(r["p"], 4)
        assert row["ci_low_pp"] == round(r["lo"] * 100, 2)
        assert row["ci_high_pp"] == round(r["hi"] * 100, 2)

    assert dashboard_module.build_abtest() == ab
