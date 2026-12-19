"""從兩份實驗紀錄產生圖 5 和表 2，不重新產生金鑰或計時。"""

import csv
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPORT = Path(__file__).resolve().parents[1]
DATA = REPORT / "data"


def figure_5() -> None:
    with (DATA / "pollard_bounds.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    results = {int(row["bound"]): int(row["success"]) for row in rows}
    prime = int(rows[0]["largest_prime"])
    power = int(rows[0]["largest_prime_power"])
    first = min(b for b in results if results[b])
    overview = [2, *range(500, 6001, 500)]
    detail = list(range(power - 5, power + 6))

    ink, blue, orange = "#172E42", "#006C82", "#AC460C"
    plt.rcParams["font.sans-serif"] = [
        "PingFang TC",
        "Noto Sans CJK TC",
        "Microsoft JhengHei",
        "Heiti TC",
        "DejaVu Sans",
    ]
    fig, axes = plt.subplots(2, 1, figsize=(8, 5.5))
    fig.subplots_adjust(left=0.15, right=0.96, top=0.74, bottom=0.19, hspace=0.98)
    fig.text(
        0.035, 0.91, "圖 5　界限 B 對 Pollard p−1 分解結果的影響", color=ink, size=16, weight=600
    )
    fig.text(
        0.035,
        0.839,
        f"固定同一個 {rows[0]['bits']} 位元模數與底數 a = {rows[0]['base']}。"
        f"p − 1 的最大質因數為 {prime:,}，最大質數冪為 71² = {power:,}。",
        color=ink,
        size=10,
    )
    for ax, bounds, title in [
        (axes[0], overview, "界限 B 從 2 增至 6,000"),
        (axes[1], detail, "分界附近逐一測試"),
    ]:
        ax.set_title(title, loc="left", color=ink, weight=600, size=11, pad=7)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, colors=ink, labelsize=9.5)
        ax.grid(axis="y", linewidth=0.8, color="#DCE4E8")
        ax.set_axisbelow(True)
        ax.set_ylim(-0.55, 1.55)
        ax.set_yticks([0, 1], ["未找到", "找到因數"])
        ax.set_xticks(bounds, [f"{b:,}" for b in bounds])
        for outcome, marker, color in [(0, "x", orange), (1, "o", blue)]:
            x = [b for b in bounds if results[b] == outcome]
            ax.scatter(x, [outcome] * len(x), marker=marker, color=color, s=65, linewidths=1.8)

    axes[1].axvspan(first - 0.45, first + 0.45, color="#E4EEF2", lw=0, zorder=-1)
    axes[1].set_xlabel("界限 B", color=ink, size=10, labelpad=8)
    fig.text(
        0.035,
        0.04,
        f"B = {prime:,} 時已涵蓋所有質因數。這次將 B 從 {first - 1:,} 增至 {first:,}，才找到因數。",
        color="#475E6D",
        size=10,
    )
    output = REPORT / "figures" / "fig05_pollard_p1.png"
    output.parent.mkdir(exist_ok=True)
    fig.savefig(output, dpi=300)
    plt.close(fig)


def table_2() -> None:
    with (DATA / "pollard_groups.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    labels = {
        "distinct": "質因數皆不重複",
        "repeat67": "只有 67 重複，$67^2=4489$",
        "repeat71": "只有 71 重複，$71^2=5041$",
        "control": "一般產生的對照組",
    }
    lines = [
        "# 表 2　質因數重複出現時，Pollard $p-1$ 的分解結果",
        "",
        f"每把金鑰的模數為 {rows[0]['bits']} 位元，固定底數 $a={rows[0]['base']}$、"
        f"界限 $B={rows[0]['bound']}$。每把只測一輪，找到非平凡因數（$1 < g < n$）才計為成功。",
        "",
        "| $p-1$ 的組成 | 完整質數冪皆不超過 $B$ | 成功數／總數 | 成功率 | CPU 時間中位數 |",
        "| --- | :---: | ---: | ---: | ---: |",
    ]
    for name, label in labels.items():
        group = [row for row in rows if row["group"] == name]
        total = len(group)
        wins = sum(int(row["success"]) for row in group)
        ms = median(float(row["cpu_seconds"]) * 1000 for row in group)
        covered = "未預設"
        if name != "control":
            covered = (
                "是"
                if all(int(row["largest_prime_power"]) <= int(row["bound"]) for row in group)
                else "否"
            )
        lines.append(
            f"| {label} | {covered} | {wins}/{total} | {wins / total:.0%} | {ms:.2f} 毫秒 |"
        )
    lines.extend(
        [
            "",
            "前 3 組的 $p-1$ 都只含小於 5,000 的質因數。令 $M=\\mathrm{lcm}(1,\\ldots,5000)$。"
            "第 2 組的 $67^2$ 整除 $M$，第 3 組的 $71^2$ 則無法整除 $M$。"
            "兩組都有重複的質因數，差別在於 $M$ 是否包含完整的質數冪。",
            "",
            "對照組未限制 $p-1$ 的組成。表中成功率只描述這批金鑰在指定條件下的結果。"
            "計時包含計算最小公倍數、模冪及最大公因數，未計入金鑰產生與驗算。",
            "",
            "[逐筆紀錄](../data/pollard_groups.csv)　｜　[圖 5](../figures/fig05_pollard_p1.png)"
            "　｜　原理與例題見〔s5, p.37–42〕。",
        ]
    )
    output = REPORT / "tables" / "table02_pollard_p1.md"
    output.parent.mkdir(exist_ok=True)
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    figure_5()
    table_2()
