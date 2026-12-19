"""圖 8 與表 3 只讀取配對實驗的紀錄，不重新產生金鑰或計時。"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from comparison import CSV, METHODS, REPEATS, SIZES, TRIAL_MAX, read_rows
from plot_trial_division import time_label

REPORT = CSV.parents[1]
FIGURE = REPORT / "figures" / "fig08_comparison.png"
TABLE = REPORT / "tables" / "table03_comparison.md"
STYLES = {
    "trial": ("試除法", "#AC460C", "s--"),
    "root": ("小明文", "#2562A6", "o-"),
    "broadcast": ("廣播", "#754599", "D-"),
    "shared": ("共用質數", "#006C61", "v-"),
    "pollard": ("Pollard p−1", "#1D3449", "^-"),
}
CONDITIONS = {
    "trial": ("逐一搜尋", "只給模數 $n$", "因數"),
    "root": ("整數立方根", "未填補，$e=3$ 且 $m^3<n$", "明文"),
    "broadcast": ("中國剩餘定理與立方根", "同一明文、三份密文，$e=3$ 且模數兩兩互質", "明文"),
    "shared": ("最大公因數", "另有一把金鑰與目標共用一個質數", "因數"),
    "pollard": ("模冪與最大公因數", "$p-1$ 整除指定指數，$q$ 未同時被找出", "因數"),
}


def elapsed(seconds: float) -> str:
    if seconds < 0.001:
        return f"{seconds * 1e6:.3g} 微秒"
    return time_label(seconds)


def plot(rows: list[dict[str, str]], output: Path = FIGURE) -> None:
    ink, gray = "#172E42", "#475E6D"
    plt.rcParams["font.sans-serif"] = ["PingFang TC", "Noto Sans CJK TC", "DejaVu Sans"]
    fig, ax = plt.subplots(figsize=(9, 6.1))
    fig.subplots_adjust(left=0.138, right=0.963, top=0.78, bottom=0.205)
    fig.text(
        0.036, 0.919, "圖 8　同一個目標模數下，五種方法各花多久？", size=16, weight=600, color=ink
    )
    ax.set_yscale("log")
    ax.set_ylim(1e-8, 1e4)
    ticks = [1e-8, 1e-6, 1e-4, 1e-2, 1, 100, 10000]
    labels = ["0.01 微秒", "1 微秒", "100 微秒", "10 毫秒", "1 秒", "100 秒", "10,000 秒"]
    ax.set_yticks(ticks, labels)
    ax.set_xticks(range(len(SIZES)), [str(b) for b in SIZES])
    ax.set_xlim(-0.32, len(SIZES) - 0.66)
    ax.set_xlabel("模數位元數（等距排列各次測試）", color=ink, labelpad=9, size=11)
    ax.set_ylabel("CPU 時間（對數刻度）", color=ink, labelpad=7, size=11)
    ax.grid(axis="y", color="#DCE4E8", linewidth=0.7)
    ax.minorticks_off()
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6, colors=ink)
    ax.set_axisbelow(True)
    edge = SIZES.index(TRIAL_MAX) + 0.5
    ax.axvspan(edge, len(SIZES), color="#F3F7F9", zorder=-3)
    ax.text(edge + 0.24, 300, f"試除法只測到 {TRIAL_MAX} 位元", size=10.5, color=gray)
    for method, (title, color, style) in STYLES.items():
        data = [r for r in rows if r["method"] == method and r["status"] == "ok"]
        x = [SIZES.index(int(r["bits"])) for r in data]
        y = [float(r["cpu_seconds"]) for r in data]
        ax.plot(
            x,
            y,
            style,
            color=color,
            label=title,
            markersize=7,
            linewidth=2,
            markeredgecolor="white",
        )
        if method == "trial" and y:
            ax.annotate(
                elapsed(y[-1]),
                (x[-1], y[-1]),
                xytext=(-10, 0),
                textcoords="offset points",
                va="center",
                ha="right",
                color=color,
                size=10,
            )
    for row in rows:
        if row["status"] == "timeout":
            ax.annotate(
                "試除逾時",
                (SIZES.index(int(row["bits"])), float(row["limit_seconds"])),
                color=STYLES["trial"][1],
                ha="right",
            )
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.05),
        ncol=5,
        frameon=False,
        columnspacing=1.3,
        labelcolor=ink,
        handletextpad=0.4,
    )
    fig.text(
        0.036,
        0.068,
        "每種長度各用一把刻意設計的金鑰。廣播另用兩份密文，共用質數另用一把公鑰。",
        color=gray,
        size=10,
    )
    fig.text(
        0.036,
        0.026,
        f"小明文與廣播還原明文，其餘方法找出因數。試除法測一次，其餘取 {REPEATS} 批的中位數。",
        color=gray,
        size=10,
    )
    fig.savefig(output, dpi=300)
    plt.close(fig)


def table(rows: list[dict[str, str]], output: Path = TABLE) -> None:
    values = {(int(r["bits"]), r["method"]): r for r in rows}
    common = max(int(r["bits"]) for r in rows if r["method"] == "trial" and r["status"] == "ok")
    largest = max(SIZES)
    lines = [
        "# 表 3　同一個目標模數下的運算條件、結果與 CPU 時間",
        "",
        f"每個長度共用一個目標模數。{common} 位元是五種方法都完成的最大測試長度。"
        f"{largest} 位元只測四種利用特定條件的計算。兩欄皆為實測值。",
        "",
        f"| 方法 | 運算 | 給定的條件 | 得到的結果 | {common} 位元 | {largest} 位元 |",
        "| --- | --- | --- | :---: | ---: | ---: |",
    ]
    for method, (name, _, _) in STYLES.items():
        first = elapsed(float(values[common, method]["cpu_seconds"]))
        last = (
            "未測" if method == "trial" else elapsed(float(values[largest, method]["cpu_seconds"]))
        )
        lines.append("| " + " | ".join((name, *CONDITIONS[method], first, last)) + " |")
    lines += [
        "",
        "小明文取符合條件的最大整數，廣播則另選必須合併三份密文才能還原的明文。"
        "共用質數計時只含一次最大公因數運算，假設已給定共用質數的另一把公鑰。"
        "Pollard $p-1$ 固定底數為 2、界限為 5,000，包含計算最小公倍數的時間。",
        "",
        f"試除法各測一次。其餘各測 {REPEATS} 批，先將每批時間除以該批的運算次數，再取中位數。"
        "計時排除金鑰產生、加密及驗算。特別挑選符合條件的範例，只比較執行時間，無法估計一般金鑰的成功率。",
        "",
        "[逐筆紀錄](../data/comparison.csv)　｜　[圖 8](../figures/fig08_comparison.png)",
    ]
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    data = read_rows()
    if not data or (int(data[-1]["bits"]), data[-1]["method"]) != (SIZES[-1], METHODS[-1]):
        raise ValueError("配對實驗尚未完成")
    plot(data)
    table(data)
