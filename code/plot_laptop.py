"""從圖 1 與圖 7 的 CSV 繪製時間比較，另用一條等比例尺標示 2048 位元。"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter

from laptop import CSV, LIMIT, RESULTS, read_rows
from plot_trial_division import time_label

FIGURE = CSV.parents[1] / "figures" / "fig07_laptop.png"


def plot(output: Path = FIGURE) -> None:
    rows = read_rows()
    with RESULTS.open(encoding="utf-8", newline="") as file:
        trial = list(csv.DictReader(file))
    if not rows or any(a["n"] != b["n"] for a, b in zip(rows, trial)):
        raise ValueError("兩組實驗的模數不一致")
    final = int(rows[-1]["bits"])
    ink, blue, orange, gray = "#172E42", "#006C82", "#AC460C", "#475E6D"
    plt.rcParams["font.sans-serif"] = ["PingFang TC", "Noto Sans CJK TC", "DejaVu Sans"]
    fig = plt.figure(figsize=(8.6, 6.15))
    fig.text(0.032, 0.922, "圖 7　同一台筆電分解教學模數的時間", color=ink, size=16, weight=600)
    fig.text(0.032, 0.855, "32 到 80 位元使用相同模數。", color=ink, size=10.5)
    ax = fig.add_axes([0.135, 0.323, 0.825, 0.475])
    ax.set_yscale("log")
    ax.set_ylim(1e-4, 20000)
    ax.set_yticks([1e-4, 1e-3, 0.01, 0.1, 1, 10, 100, 1000, 10000])
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,g}"))
    ax.set_xlim(26, final + 6)
    ax.set_xticks(list(range(32, final + 1, 16)))
    ax.set_xlabel("模數位元數", color=ink, size=11, labelpad=6)
    ax.set_ylabel("CPU 時間（秒，對數刻度）", color=ink, size=11, labelpad=6)
    ax.minorticks_off()
    ax.tick_params(length=0, pad=6, colors=ink)
    ax.spines[:].set_visible(False)
    ax.grid(axis="y", color="#DCE4E8", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.axhline(LIMIT, color=gray, linestyle=(0, (4, 4)), linewidth=0.9, zorder=1)
    ax.annotate(
        "一小時",
        (32, LIMIT),
        xytext=(0, 5),
        textcoords="offset points",
        color=gray,
        size=9,
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5},
    )
    for group, color, style, title in [
        (trial, orange, "s--", "試除法"),
        (rows, blue, "o-", "SymPy factorint"),
    ]:
        ok = [r for r in group if r["status"] == "ok"]
        x = [int(r["bits"]) for r in ok]
        y = [float(r["seconds"]) for r in ok]
        ax.plot(
            x,
            y,
            style,
            color=color,
            label=title,
            markersize=6.5,
            linewidth=1.95,
            markeredgecolor="white",
        )
        if group[-1]["status"] == "timeout":
            ax.plot(int(group[-1]["bits"]), LIMIT, "^", color=color, markersize=8)
        if group is rows:
            i = x.index(80)
            ax.annotate(
                time_label(y[i]),
                (80, y[i]),
                xytext=(3, -21),
                textcoords="offset points",
                color=blue,
                size=9.5,
            )
            ax.annotate(
                time_label(y[-1]),
                (x[-1], y[-1]),
                xytext=(-7, 6),
                ha="right",
                textcoords="offset points",
                color=blue,
                size=9.5,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5},
            )
    ax.legend(
        loc="lower right",
        bbox_to_anchor=(1, 1.06),
        ncol=2,
        frameon=False,
        handletextpad=0.4,
        labelcolor=ink,
        borderaxespad=0,
    )
    # 尺規沒有時間軸。2048 位元只用來顯示長度差距，不外推分解時間。
    scale = fig.add_axes([0.135, 0.115, 0.825, 0.07])
    scale.set_xlim(0, 2048)
    scale.set_ylim(0, 1)
    scale.set_axis_off()
    scale.plot([0, 2048], [0.5, 0.5], color="#DCE4E8", linewidth=6, solid_capstyle="butt")
    scale.plot([32, final], [0.5, 0.5], color=blue, linewidth=6, solid_capstyle="butt")
    scale.text(0, 1, f"實測範圍　32 至 {final} 位元", color=blue, size=10, va="bottom")
    scale.text(2048, 1, "2048 位元（僅供對照）", color=ink, size=10, ha="right", va="bottom")
    fig.text(
        0.032,
        0.07,
        "每種長度各測一個模數。三角形表示一小時內未完成，未列入折線。下方尺規只比較長度。",
        color=gray,
        size=9.5,
    )
    fig.text(
        0.032,
        0.029,
        f"使用 SymPy {rows[0]['sympy']} 預設設定。計時包含分解及檢查時間上限，排除產生金鑰與驗算。",
        color=gray,
        size=9.5,
    )
    fig.savefig(output, dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    plot()
