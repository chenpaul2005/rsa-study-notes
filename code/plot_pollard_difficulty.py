"""由 CSV 繪製圖 6，兩軸皆採對數刻度。"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from plot_trial_division import time_label
from pollard_difficulty import DATA, LEVELS, LIMIT, saved_rows

FIGURE = DATA.parents[1] / "figures" / "fig06_pollard_difficulty.png"


def plot(source: Path = DATA, output: Path = FIGURE) -> None:
    rows = saved_rows(source, LIMIT)
    if not rows:
        raise ValueError("尚無實測資料")
    ink, blue, orange = "#172E42", "#006C82", "#AC460C"
    plt.rcParams["font.sans-serif"] = [
        "PingFang TC",
        "Noto Sans CJK TC",
        "Microsoft JhengHei",
        "Heiti TC",
        "DejaVu Sans",
    ]
    fig, ax = plt.subplots(figsize=(8, 5.6))
    fig.subplots_adjust(left=0.12, right=0.96, top=0.805, bottom=0.19)
    fig.text(
        0.035, 0.916, "圖 6　最大質因數與 Pollard p−1 的執行時間", color=ink, size=16, weight=600
    )
    fig.text(0.035, 0.853, "每個界限各測一把 1024 位元實驗金鑰，底數固定為 2。", color=ink, size=10)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlim(2**9.2, 2**29)
    ax.set_ylim(0.001, 12000)
    ax.set_xticks([2**k for k in LEVELS], [f"$2^{{{k}}}$" for k in LEVELS])
    ticks = [10.0**k for k in range(-3, 4)]
    ax.set_yticks(ticks, [f"{v:g}" for v in ticks])
    ax.minorticks_off()
    ax.tick_params(length=0, pad=7, colors=ink)
    ax.set_ylabel("CPU 時間（秒，對數刻度）", color=ink, size=11, labelpad=7)
    ax.set_xlabel("p − 1 的最大質因數（對數刻度）", color=ink, size=11, labelpad=7)
    ax.spines[:].set_visible(False)
    ax.grid(axis="y", color="#DCE4E8", linewidth=0.7)
    ax.set_axisbelow(True)

    ax.axhline(LIMIT, color=orange, linestyle=(0, (4, 4)), linewidth=1)
    ax.annotate(
        "每筆上限 3,600 秒",
        (0, LIMIT),
        xycoords=("axes fraction", "data"),
        xytext=(0, 5),
        textcoords="offset points",
        color=orange,
        size=10,
    )
    # 橫軸使用實際質因數，刻度才用 2 的次方。沒有成功分解的點另外標示。
    x = [int(row["largest_prime"]) for row in rows]
    y = [float(row["cpu_seconds"]) if row["status"] == "ok" else float("nan") for row in rows]
    ax.plot(x, y, "o-", color=blue, linewidth=2.1, markersize=7, markeredgecolor="white")
    for row, prime, seconds in zip(rows, x, y):
        status = row["status"]
        if status == "ok":
            label, color = time_label(seconds), blue
        else:
            seconds = LIMIT if status == "timeout" else float(row["cpu_seconds"])
            label, color = ("逾時" if status == "timeout" else "未找到因數"), orange
            ax.plot(prime, seconds, "^" if status == "timeout" else "x", color=color, markersize=8)
        right = int(row["level"]) >= 26
        ax.annotate(
            label,
            (prime, seconds),
            xytext=(-5 if right else 6, -7 if not right else 5),
            textcoords="offset points",
            ha="right" if right else "left",
            va="bottom" if right else "top",
            color=color,
            size=9,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6},
        )
    fig.text(
        0.035,
        0.038,
        "界限 B 設為已知的最大質因數。計時包含篩選質數及分解運算，排除產生金鑰與驗算。",
        color="#475E6D",
        size=9.5,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    plot()
