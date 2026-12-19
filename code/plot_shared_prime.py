"""以實驗 A 的 CSV 繪製圖 3，不重新產生金鑰或計時。"""

import csv
from math import ceil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPORT = Path(__file__).resolve().parents[1]


def main() -> None:
    with (REPORT / "data" / "shared_prime.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    bits = [int(row["seed_bits"]) for row in rows]
    if bits != list(range(7, 21)):
        raise ValueError("請先完成 7 到 20 位元各一批的實驗")
    observed = [100 * float(row["observed_fraction"]) for row in rows]
    theory = [100 * float(row["expected_fraction"]) for row in rows]
    difference = [actual - expected for actual, expected in zip(observed, theory)]

    ink, blue, orange = "#172E42", "#006C82", "#AC460C"
    plt.rcParams["font.sans-serif"] = [
        "PingFang TC",
        "Noto Sans CJK TC",
        "Microsoft JhengHei",
        "Heiti TC",
        "DejaVu Sans",
    ]
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(8, 5.8), sharex=True, height_ratios=[3, 1])
    fig.subplots_adjust(left=0.145, right=0.955, top=0.80, bottom=0.15, hspace=0.19)
    fig.text(0.035, 0.915, "圖 3　種子長度與共用質數的金鑰比例", color=ink, size=16, weight=600)
    fig.text(
        0.035,
        0.852,
        f"每種長度各測一批，每批 {int(rows[0]['keys']):,} 把 {rows[0]['key_bits']} 位元金鑰。",
        color=ink,
        size=10,
    )
    for ax in (top, bottom):
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=7, colors=ink)
        ax.grid(axis="y", color="#DCE4E8", linewidth=0.7)
        ax.set_axisbelow(True)

    top.set_xlim(min(bits) - 0.45, max(bits) + 0.45)
    top.set_ylim(-4, 104)
    top.set_yticks(range(0, 101, 20), [f"{value}%" for value in range(0, 101, 20)])
    top.set_ylabel("共用質數的金鑰比例", color=ink, size=11, labelpad=8)
    top.plot(bits, theory, color=blue, lw=2, label="理論值")
    top.scatter(bits, observed, color=orange, s=42, edgecolors="white", zorder=3, label="實測值")
    top.legend(
        loc="lower right",
        bbox_to_anchor=(1, 1.09),
        frameon=False,
        ncol=2,
        labelcolor=ink,
        handletextpad=0.5,
        columnspacing=1,
        borderaxespad=0,
    )

    # 取原型實驗的 12 位元設定，標出同一批實測值與理論值的差異。
    i = bits.index(12)
    top.annotate(
        f"12 位元種子\n實測 {observed[i]:.1f}%　理論 {theory[i]:.1f}%",
        xy=(12, observed[i]),
        xytext=(13.3, 54),
        color=ink,
        size=10,
        linespacing=1.6,
        arrowprops={"arrowstyle": "-", "color": "#788D98", "shrinkB": 6},
    )

    # 兩條趨勢接近時，在下方以百分點呈現差距。
    limit = max(1, ceil(max(abs(d) for d in difference)))
    bottom.set_ylim(-1.1 * limit, 1.1 * limit)
    bottom.set_yticks([-limit, 0, limit], [f"−{limit}", "0", f"+{limit}"])
    bottom.axhline(0, color="#788D98", lw=0.8)
    bottom.bar(bits, difference, width=0.5, color=orange)
    bottom.set_ylabel(
        "實測 − 理論\n（百分點）", color=ink, rotation=0, ha="center", va="center", size=9
    )
    bottom.yaxis.set_label_coords(-0.108, 0.5)
    bottom.set_xticks(bits)
    bottom.set_xlabel("產生質數 p 的種子長度（位元）", color=ink, size=11, labelpad=9)
    output = REPORT / "figures" / "fig03_shared_prime.png"
    output.parent.mkdir(exist_ok=True)
    fig.savefig(output, dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
