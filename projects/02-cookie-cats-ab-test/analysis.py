"""Cookie Cats 关卡位置 A/B 实验分析。

问题：把第一个卡点从第 30 关挪到第 40 关，会不会影响玩家留存？
数据：Kaggle「Mobile Games A/B Testing - Cookie Cats」，90,189 名玩家。
     数据已随仓库放在 data/cookie_cats.csv，直接运行即可。

依赖：pip install pandas scipy matplotlib
运行：python analysis.py

口径与数字与 README 完全一致；本脚本只做结构整理与可视化增强。
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy import stats

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------
BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "cookie_cats.csv"
FIG = BASE / "figures"

DPI = 160

# 统一配色：蓝=gate_30，橙=gate_40（与淘宝项目同一套色板）
C_A = "#4C78A8"
C_B = "#F58518"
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
    ax.grid(axis="y", alpha=0.6)
    ax.grid(axis="x", visible=False)


def line(title: str) -> None:
    """打印分节标题。"""
    print(f"\n=== {title} ===")


def savefig(fig: plt.Figure, name: str) -> None:
    """统一保存图表：紧凑布局、固定 DPI、关闭 figure。"""
    path = FIG / name
    fig.tight_layout()
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    print(f"图已保存：figures/{name}")


def load_data() -> pd.DataFrame:
    """读取实验数据，缺失时给出友好提示。"""
    if not DATA.exists():
        raise SystemExit(
            f"找不到数据文件：{DATA}\n"
            "Cookie Cats 数据应随仓库附带，请检查仓库是否完整。"
        )
    return pd.read_csv(DATA)


def check_data(df: pd.DataFrame) -> tuple[np.ndarray, object]:
    """实验前检查：样本量、分流均衡性、回合数异常值。"""
    line("数据检查")
    print(f"样本数 {len(df):,}")
    print(df["version"].value_counts().to_string())
    print(f"重复 userid：{df.userid.duplicated().sum()}，缺失值：{df.isna().sum().sum()}")

    obs = np.array([(df.version == "gate_30").sum(), (df.version == "gate_40").sum()])
    srm = stats.chisquare(obs, [obs.sum() / 2] * 2)
    print(
        f"分流比例 {obs[0]*100/obs.sum():.1f}% / {obs[1]*100/obs.sum():.1f}%，"
        f"样本比例检验卡方 p={srm.pvalue:.4f}（不是严格 50/50，需在结论里说明）"
    )
    print(
        f"回合数：中位数 {df.sum_gamerounds.median():.0f}，均值 {df.sum_gamerounds.mean():.1f}，"
        f"最大 {df.sum_gamerounds.max():,}（明显是异常值，只在回合数指标里处理）"
    )
    return obs, srm


def two_prop_z(df: pd.DataFrame, col: str) -> dict:
    """双比例 z 检验（双侧），返回 proportions、差值、z、p 与 95% 置信区间。"""
    a = df.loc[df.version == "gate_30", col].astype(int)
    b = df.loc[df.version == "gate_40", col].astype(int)
    n1, n2 = len(a), len(b)
    p1, p2 = a.mean(), b.mean()
    pooled = (a.sum() + b.sum()) / (n1 + n2)
    se_pooled = np.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se_pooled
    pval = 2 * stats.norm.sf(abs(z))
    se_diff = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    lo, hi = (p1 - p2) - 1.96 * se_diff, (p1 - p2) + 1.96 * se_diff
    return dict(
        c30=p1, c40=p2, n1=n1, n2=n2, a1=a.sum(), a2=b.sum(),
        diff=p1 - p2, lo=lo, hi=hi, z=z, p=pval,
    )


def analyze_retention(df: pd.DataFrame) -> dict[str, dict]:
    """1 日与 7 日留存的双比例 z 检验，并画两组留存对比图。"""
    line("留存率（双比例 z 检验）")
    res: dict[str, dict] = {}
    for col, name in [("retention_1", "1 日留存"), ("retention_7", "7 日留存")]:
        r = two_prop_z(df, col)
        res[col] = r
        print(
            f"{name}：gate_30 {r['c30']*100:.2f}% ({r['a1']:,}/{r['n1']:,})，"
            f"gate_40 {r['c40']*100:.2f}% ({r['a2']:,}/{r['n2']:,})"
        )
        print(
            f"  差值 {r['diff']*100:+.2f} 个百分点，95% CI [{r['lo']*100:+.2f}, {r['hi']*100:+.2f}]，"
            f"z={r['z']:.3f}，p={r['p']:.4f}"
        )

    # Bonferroni 校正：两个留存指标同时检验
    print(f"7 日留存 Bonferroni 校正后 p={min(res['retention_7']['p']*2, 1):.4f}（阈值 0.05/2=0.025）")

    labels = ["1 日留存", "7 日留存"]
    g30 = [res["retention_1"]["c30"] * 100, res["retention_7"]["c30"] * 100]
    g40 = [res["retention_1"]["c40"] * 100, res["retention_7"]["c40"] * 100]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(6.5, 4))
    b1 = ax.bar(x - 0.18, g30, 0.36, label="gate_30（第 30 关）", color=C_A)
    b2 = ax.bar(x + 0.18, g40, 0.36, label="gate_40（第 40 关）", color=C_B)
    for bars in (b1, b2):
        for bar in bars:
            ax.text(
                bar.get_x() + bar.get_width() / 2, bar.get_height(),
                f"{bar.get_height():.2f}%", ha="center", va="bottom", fontsize=10,
            )
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 52)
    ax.set_ylabel("留存率 (%)")
    ax.set_title("两组留存率对比")
    ax.legend(frameon=False)
    clean_axes(ax)
    savefig(fig, "retention_compare.png")
    return res


def analyze_rounds(df: pd.DataFrame) -> None:
    """护栏指标：回合数右偏，用中位数与秩检验，剔除极端异常值。"""
    line("游玩回合数")
    clean = df[df.sum_gamerounds < df.sum_gamerounds.quantile(0.9999)]
    a = clean.loc[clean.version == "gate_30", "sum_gamerounds"]
    b = clean.loc[clean.version == "gate_40", "sum_gamerounds"]
    u = stats.mannwhitneyu(a, b, alternative="two-sided")
    print(f"中位数：gate_30 {a.median():.0f}，gate_40 {b.median():.0f}")
    print(f"均值（剔除极端值后）：{a.mean():.2f} vs {b.mean():.2f}")
    print(f"Mann-Whitney U p={u.pvalue:.4f}（分布右偏，不用 t 检验）")


def analyze_segments(df: pd.DataFrame) -> list[tuple[str, float, float, int]]:
    """按回合数分层看 7 日留存差异落在哪类玩家，并画分层留存曲线。"""
    line("按游玩回合数分层的 7 日留存")
    df = df.copy()
    df["bin"] = pd.cut(
        df.sum_gamerounds,
        [-1, 0, 10, 30, 40, 50, 99, 10**9],
        labels=["0", "1-10", "11-30", "31-40", "41-50", "51-99", "100+"],
    )
    seg: list[tuple[str, float, float, int]] = []
    for name, sub in df.groupby("bin", observed=True):
        p30 = sub.loc[sub.version == "gate_30", "retention_7"].mean()
        p40 = sub.loc[sub.version == "gate_40", "retention_7"].mean()
        if pd.isna(p30) or pd.isna(p40):
            continue
        seg.append((str(name), p30 * 100, p40 * 100, len(sub)))
        print(
            f"  {name}: n={len(sub):,} gate_30={p30*100:.1f}% "
            f"gate_40={p40*100:.1f}% 差 {(p30-p40)*100:+.1f}pp"
        )

    seg_names = [s[0] for s in seg]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(seg_names, [s[1] for s in seg], marker="o", label="gate_30", color=C_A)
    ax.plot(seg_names, [s[2] for s in seg], marker="s", label="gate_40", color=C_B)
    ax.set_xlabel("游玩回合数")
    ax.set_ylabel("7 日留存率 (%)")
    ax.set_title("分层看：差异集中在刚开始深入玩的玩家")
    ax.legend(frameon=False)
    clean_axes(ax)
    savefig(fig, "retention_by_rounds.png")
    return seg


def main() -> None:
    setup_style()
    FIG.mkdir(exist_ok=True)
    df = load_data()
    check_data(df)
    analyze_retention(df)
    analyze_rounds(df)
    analyze_segments(df)
    print("\n结论：7 日留存显著下降，1 日留存不显著；建议保留第 30 关。")


if __name__ == "__main__":
    main()
