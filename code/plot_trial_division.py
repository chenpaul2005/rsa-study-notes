"""由試除法的 CSV 紀錄繪製圖 1。執行 python3 plot_trial_division.py 即可重畫。"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPORT = Path(__file__).resolve().parents[1]
DATA = REPORT / "data" / "trial_division.csv"
FIGURE = REPORT / "figures" / "fig01_trial_division.png"


def time_label(seconds: float) -> str:
    """用易讀的單位標示各點，縱軸仍統一用秒。"""
    if seconds < 1:
        return f"{seconds * 1000:.3g} 毫秒"
    if seconds < 60:
        return f"{seconds:.3g} 秒"
    minutes, remainder = divmod(round(seconds), 60)
    return f"{minutes} 分 {remainder} 秒"


def plot(source: Path = DATA, output: Path = FIGURE) -> None:
    with source.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if not rows:
        raise ValueError("還沒有試除法的實驗紀錄")

    bits = [int(row["bits"]) for row in rows]
    limit = float(rows[0]["limit_seconds"])
    finished = [row for row in rows if row["status"] == "ok"]
    x = [int(row["bits"]) for row in finished]
    y = [float(row["seconds"]) for row in finished]

    ink, blue, orange = "#172E42", "#006C82", "#AC460C"
    plt.rcParams["font.sans-serif"] = [
        "PingFang TC",
        "Noto Sans CJK TC",
        "Microsoft JhengHei",
        "Heiti TC",
        "DejaVu Sans",
    ]
    fig, ax = plt.subplots(figsize=(8, 5.4))
    fig.subplots_adjust(left=0.12, right=0.95, top=0.84, bottom=0.20)
    fig.text(0.035, 0.91, "圖 1　以試除法分解 RSA 模數的時間", color=ink, size=16, weight=600)
    ax.set_yscale("log")
    ax.set_xticks(bits)
    ax.set_xlim(bits[0] - 3, bits[-1] + 3)
    ticks = [10.0**k for k in range(-4, 4)]
    ax.set_yticks(ticks, [f"{value:g}" for value in ticks])
    ax.set_ylim(0.0001, limit * 4)
    ax.minorticks_off()
    ax.tick_params(length=0, pad=7, colors=ink)
    ax.set_xlabel("模數 n 的位元數", color=ink, size=11, labelpad=9)
    ax.set_ylabel("CPU 時間（秒，對數刻度）", color=ink, size=11, labelpad=7)
    ax.spines[:].set_visible(False)
    ax.grid(axis="y", color="#DCE4E8", linewidth=0.7)
    ax.set_axisbelow(True)

    # 只連接已找到因數的點。逾時表示仍未完成，不能當作分解成功的時間。
    ax.plot(x, y, "o-", color=blue, linewidth=2.1, markersize=7, markeredgecolor="white")
    for size, seconds in zip(x, y):
        ax.annotate(
            time_label(seconds),
            (size, seconds),
            xytext=(8, -5),
            textcoords="offset points",
            va="top",
            color=blue,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6},
            size=10,
        )
    ax.axhline(limit, color=orange, linestyle=(0, (4, 4)), linewidth=1)
    ax.annotate(
        f"時間上限 {limit:,.0f} 秒",
        (0, limit),
        xycoords=("axes fraction", "data"),
        xytext=(0, 6),
        textcoords="offset points",
        color=orange,
        size=10,
    )
    if rows[-1]["status"] == "timeout":
        ax.plot(bits[-1], limit, "^", color=orange, markersize=8)
        ax.annotate(
            "逾時，未完成分解",
            (bits[-1], limit),
            xytext=(0, 8),
            textcoords="offset points",
            ha="right",
            color=orange,
            size=10,
        )
    fig.text(
        0.035,
        0.045,
        "每種長度各測一組金鑰。計時只含試除法，排除金鑰產生與結果驗算。",
        color="#475E6D",
        size=10,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    plot()
