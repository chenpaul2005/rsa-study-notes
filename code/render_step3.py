"""讀取小明文與廣播實驗的 CSV，重畫圖 2 並產生表 1，不重新計時。"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPORT = Path(__file__).resolve().parents[1]
DATA = REPORT / "data"


def figure_2() -> None:
    with (DATA / "small_message.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    lengths = [int(row["message_bits"]) for row in rows if row["sample"] == "min"]
    boundary = next(int(row["message_bits"]) for row in rows if row["sample"] == "last")
    modulus = rows[0]["modulus_bits"]

    ink, blue, orange = "#172E42", "#006C82", "#AC460C"
    plt.rcParams["font.sans-serif"] = [
        "PingFang TC",
        "Noto Sans CJK TC",
        "Microsoft JhengHei",
        "Heiti TC",
        "DejaVu Sans",
    ]
    fig, ax = plt.subplots(figsize=(8, 4))
    fig.subplots_adjust(left=0.18, right=0.97, top=0.69, bottom=0.33)
    fig.text(0.035, 0.88, "圖 2　明文長度與直接開立方根的還原結果", color=ink, size=16, weight=600)
    fig.text(0.035, 0.77, f"模數為 {modulus} 位元，公開指數 e = 3，未填補。", color=ink, size=10)
    ax.axvspan(boundary - 0.47, boundary + 0.47, color="#E4EEF2", lw=0)
    ax.axhline(0.5, color="#DCE4E8", lw=0.8)
    ax.set_xlim(min(lengths) - 0.5, max(lengths) + 0.5)
    ax.set_ylim(-0.5, 1.5)
    ax.set_xticks(lengths)
    ax.set_yticks([1, 0], ["最小明文值", "最大明文值"])
    ax.set_xlabel("明文 m 的位元數", color=ink, size=11, labelpad=8)
    ax.tick_params(length=0, pad=7, colors=ink)
    ax.spines[:].set_visible(False)

    # 圓點和叉號即使以黑白列印，也能分辨兩種結果。
    for result, marker, color, label in [
        ("1", "o", blue, "成功還原"),
        ("0", "x", orange, "無法還原"),
    ]:
        points = [
            row for row in rows if row["sample"] in ("min", "max") and row["recovered"] == result
        ]
        x = [int(row["message_bits"]) for row in points]
        y = [int(row["sample"] == "min") for row in points]
        ax.scatter(x, y, marker=marker, color=color, s=72, linewidths=1.8, label=label)
    ax.legend(
        loc="lower right",
        bbox_to_anchor=(1, 1.18),
        frameon=False,
        ncol=2,
        handletextpad=0.2,
        columnspacing=1.1,
        borderaxespad=0,
        labelcolor=ink,
    )
    fig.text(
        0.035,
        0.068,
        f"同為 {boundary} 位元，最小值可以還原，最大值則無法還原。關鍵在於明文的立方是否小於模數。",
        color="#475E6D",
        size=10,
    )
    output = REPORT / "figures" / "fig02_small_message.png"
    output.parent.mkdir(exist_ok=True)
    fig.savefig(output, dpi=300)
    plt.close(fig)


def table_1() -> None:
    with (DATA / "broadcast.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    full = next(row for row in rows if row["recipients"] == "ABC")
    lines = [
        "# 表 1　密文份數與廣播攻擊的還原結果",
        "",
        f"A、B、C 各有一個 {full['modulus_bits']} 位元的模數，三個模數兩兩互質。"
        f"對同一個 {full['message_bits']} 位元的明文 $m$，以 $e=3$ 分別加密，皆未填補。"
        f"明文的立方 $m^3$ 有 {full['cube_bits']} 個位元，$N$ 為該組收件者的模數乘積。",
        "",
        "| 密文份數 | 收件者組合 | $N$ 的位元數 | $m^3 < N$ 是否成立 | 成功組數／測試組數 |",
        "| ---: | --- | ---: | :---: | ---: |",
    ]
    for count in (1, 2, 3):
        group = [row for row in rows if len(row["recipients"]) == count]
        names = "、".join(row["recipients"] for row in group)
        sizes = "、".join(row["product_bits"] for row in group)
        below = sum(int(row["cube_below_product"]) for row in group)
        condition = "是" if below == len(group) else "否" if below == 0 else "部分成立"
        successes = sum(int(row["recovered"]) for row in group)
        lines.append(f"| {count} | {names} | {sizes} | {condition} | {successes}/{len(group)} |")
    lines.extend(
        [
            "",
            f"三份密文合併後才還原這則明文。合併同餘式與取整數立方根共測 {full['repeats']} 次，"
            f"CPU 時間中位數為 {int(full['median_cpu_ns']) / 1_000_000:.3f} 毫秒，未計入金鑰產生與加密。",
            "",
            "較小的明文可能只需要兩份密文。把課堂例題的明文改成 $m=7$，"
            "由於 $7^3=343 < 55\\times391$，只用前兩份密文就能還原 7。",
            "",
            "[各組實測紀錄](../data/broadcast.csv)　｜　原理與例題見〔s5, p.31–32〕。",
        ]
    )
    output = REPORT / "tables" / "table01_broadcast.md"
    output.parent.mkdir(exist_ok=True)
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    figure_2()
    table_1()
