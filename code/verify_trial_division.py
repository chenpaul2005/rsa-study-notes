"""檢查課堂例題與圖 1 的實驗紀錄，不重跑耗時的試除法。"""

import csv
import random

import rsa
from trial_division import LIMIT, RESULTS, trial_division


def main() -> None:
    # 第 5 章第 36 頁的 221 = 13 × 17，另測偶數、質數與平方數。
    for n, expected in [(221, 13), (253, 11), (14, 2), (97, 97), (49, 7), (65539**2, 65539)]:
        factor, _ = trial_division(n)
        if factor != expected:
            raise AssertionError(f"{n} 的最小質因數應為 {expected}，實際為 {factor}")
    print("通過課堂例題與邊界測試")

    with RESULTS.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if not rows:
        raise AssertionError("沒有實驗紀錄")
    for index, row in enumerate(rows):
        bits = 32 + 8 * index
        key = rsa.generate_keypair(bits, rng=random.Random(2026 + bits))
        if int(row["bits"]) != bits or int(row["n"]) != key.n or key.n.bit_length() != bits:
            raise AssertionError(f"第 {index + 1} 筆的位元數或模數不符")
        seconds = float(row["seconds"])
        if float(row["limit_seconds"]) != LIMIT or not seconds > 0:
            raise AssertionError(f"{bits} 位元的計時有誤")
        if row["status"] == "timeout":
            if index != len(rows) - 1 or seconds < LIMIT or row["factor"] or row["cofactor"]:
                raise AssertionError("逾時紀錄應為最後一筆，且不得填入因數")
            print(f"通過 {bits} 位元的逾時紀錄檢查")
        else:
            if row["status"] != "ok" or seconds >= LIMIT:
                raise AssertionError(f"{bits} 位元的完成狀態有誤")
            p, q = int(row["factor"]), int(row["cofactor"])
            if p * q != key.n or [p, q] != sorted([key.p, key.q]):
                raise AssertionError(f"{bits} 位元的因數有誤")
            print(f"通過 {bits} 位元的分解結果檢查")


if __name__ == "__main__":
    main()
