"""從實驗 B 的 CSV 繪製圖 4，橫軸及縱軸都使用對數刻度。"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from plot_trial_division import time_label
from shared_prime_scale import BITS, DATA, LIMIT, SIZES, WIDTH, read_rows

FIGURE = DATA.parents[1] / "figures" / "fig04_shared_prime_scale.png"


def plot(source: Path = DATA, output: Path = FIGURE) -> None:
    rows = read_rows(source, SIZES, LIMIT)
    if not rows:
        raise ValueError("尚無實驗 B 的紀錄")
    ink, blue, orange = "#172E42", "#006C82", "#AC460C"
    plt.rcParams["font.sans-serif"] = [
        "PingFang TC",
        "Noto Sans CJK TC",
        "Microsoft JhengHei",
        "Heiti TC",
        "DejaVu Sans",
    ]
    fig, ax = plt.subplots(figsize=(8, 5.6))
    fig.subplots_adjust(left=0.12, right=0.96, top=0.79, bottom=0.19)
    fig.text(0.035, 0.916, "圖 4　兩兩 GCD 與批次 GCD 的執行時間", color=ink, size=16, weight=600)
    fig.text(
        0.035, 0.853, f"模數為 {BITS} 位元，產生質數 p 的種子為 {WIDTH} 位元。", color=ink, size=10
    )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(630, 157000)
    ax.set_ylim(0.01, 10000)
    ax.set_xticks(SIZES, [f"{n:,}" for n in SIZES])
    ticks = [0.01, 0.1, 1, 10, 100, 1000, 10000]
    ax.set_yticks(ticks, [f"{value:,}" for value in ticks])
    ax.minorticks_off()
    ax.tick_params(length=0, pad=7, colors=ink)
    ax.set_ylabel("CPU 時間（秒，對數刻度）", color=ink, size=11, labelpad=7)
    ax.set_xlabel("金鑰數量（把，對數刻度）", color=ink, size=11, labelpad=9)
    ax.spines[:].set_visible(False)
    ax.grid(axis="y", color="#DCE4E8", linewidth=0.7)
    ax.set_axisbelow(True)

    for method, label, color, style in [
        ("pairwise", "兩兩 GCD", orange, "s--"),
        ("batch", "批次 GCD", blue, "o-"),
    ]:
        finished = [r for r in rows if r["method"] == method and r["status"] == "ok"]
        sizes = [int(r["keys"]) for r in finished]
        times = [float(r["cpu_seconds"]) for r in finished]
        ax.plot(
            sizes,
            times,
            style,
            label=label,
            color=color,
            linewidth=2,
            markersize=7,
            markeredgecolor="white",
        )
        for n, seconds in zip(sizes, times):
            above = method == "pairwise"
            ax.annotate(
                time_label(seconds),
                (n, seconds),
                xytext=(-5 if above else 5, 6 if above else -7),
                textcoords="offset points",
                ha="right" if above else "left",
                va="bottom" if above else "top",
                color=color,
                size=9.5,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6},
            )
    if rows[-1]["status"] == "timeout":
        # 逾時只標示時間下限，不和已完成的計時連線。
        size = int(rows[-1]["keys"])
        color = orange if rows[-1]["method"] == "pairwise" else blue
        ax.plot(size, LIMIT, "^", color=color, markersize=8)
        ax.annotate(
            "一小時內未完成",
            (size, LIMIT),
            xytext=(-8, 0),
            textcoords="offset points",
            ha="right",
            va="center",
            color=color,
        )
    ax.legend(
        loc="lower right",
        bbox_to_anchor=(1, 1.08),
        ncol=2,
        frameon=False,
        labelcolor=ink,
        handletextpad=0.5,
        columnspacing=1.2,
        borderaxespad=0,
    )
    fig.text(
        0.035,
        0.038,
        "兩種方法使用相同金鑰，都排除產生金鑰及驗算的時間。批次 GCD 計入建立乘積樹與取餘數的時間。",
        color="#475E6D",
        size=9.5,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    plot()
