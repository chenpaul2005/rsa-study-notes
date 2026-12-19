"""實驗 B：比較同一批自製小型金鑰的兩兩 GCD 與批次 GCD。

執行 python3 shared_prime_scale.py。每完成一個測量就寫入 CSV。
在 macOS 上可用 kill -STOP PID 暫停、kill -CONT PID 繼續。
"""

import csv
import math
import os
import random
import time
from collections import Counter
from pathlib import Path

from shared_prime import make_lab_keys

DATA = Path(__file__).resolve().parents[1] / "data" / "shared_prime_scale.csv"
SIZES = (1000, 3000, 10000, 30000, 100000)
WIDTH = 16
BITS = 128
LIMIT = 3600
METHODS = ("batch", "pairwise")
FIELDS = [
    "keys",
    "key_bits",
    "seed_bits",
    "method",
    "gcd_calls",
    "affected_keys",
    "cpu_seconds",
    "limit_seconds",
    "status",
]


def draw_seeds(count: int) -> list[int]:
    """沿用實驗 A 的抽樣方式，各個規模都取同一序列的前幾筆。"""
    rng = random.Random(2026 + WIDTH)
    return [rng.getrandbits(WIDTH) for _ in range(count)]


def expected_indices(seeds: list[int]) -> set[int]:
    """種子重複的金鑰編號，僅在計時以外用於驗算。"""
    counts = Counter(seeds)
    return {i for i, seed in enumerate(seeds) if counts[seed] > 1}


def pairwise(moduli: list[int], deadline: float) -> set[int]:
    """逐對比較，每一對只算一次。"""
    found = set()
    for i, n in enumerate(moduli):
        if time.process_time() >= deadline:
            raise TimeoutError
        for j in range(i):
            if math.gcd(n, moduli[j]) > 1:
                found.add(i)
                found.add(j)
    return found


def batch(moduli: list[int], deadline: float) -> set[int]:
    """由乘積樹與餘數樹找出有共用質數的金鑰編號。"""
    # 先將相鄰的模數兩兩相乘。若個數為奇數，最後一個直接帶到上一層。
    levels = [moduli]
    while len(levels[-1]) > 1:
        if time.process_time() >= deadline:
            raise TimeoutError
        row = levels[-1]
        levels.append([math.prod(row[i : i + 2]) for i in range(0, len(row), 2)])

    # 樹根是總乘積 P。子節點的平方整除父節點的平方，故可逐層取餘數。
    remainders = levels[-1]
    for row in reversed(levels[:-1]):
        children = []
        for i, value in enumerate(row):
            if i % 256 == 0 and time.process_time() >= deadline:
                raise TimeoutError
            children.append(remainders[i // 2] % (value * value))
        remainders = children

    # 到達葉節點時，(P mod n²) / n 等於 (P / n) mod n。
    found = set()
    for i, n in enumerate(moduli):
        if math.gcd(n, remainders[i] // n) > 1:
            found.add(i)
    return found


def read_rows(path: Path, sizes: tuple[int, ...], limit: float) -> list[dict[str, str]]:
    """只接續同一組參數、順序正確的紀錄。"""
    if not path.exists() or not path.stat().st_size:
        return []
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != FIELDS:
            raise ValueError("CSV 欄位不符")
        rows = list(reader)
    plan = [(size, method) for size in sizes for method in METHODS]
    if [(int(r["keys"]), r["method"]) for r in rows] != plan[: len(rows)]:
        raise ValueError("實驗順序錯誤或有重複紀錄")
    for i, row in enumerate(rows):
        if (
            int(row["key_bits"]) != BITS
            or int(row["seed_bits"]) != WIDTH
            or float(row["limit_seconds"]) != limit
        ):
            raise ValueError("金鑰長度、種子長度或時間上限不符")
        seconds = float(row["cpu_seconds"])
        if row["status"] == "timeout":
            if i != len(rows) - 1 or seconds < limit or row["affected_keys"] or row["gcd_calls"]:
                raise ValueError("逾時紀錄有誤")
            continue
        size = int(row["keys"])
        calls = size if row["method"] == "batch" else math.comb(size, 2)
        if (
            row["status"] != "ok"
            or not 0 < seconds < limit
            or int(row["gcd_calls"]) != calls
            or int(row["affected_keys"]) != len(expected_indices(draw_seeds(size)))
        ):
            raise ValueError("測量紀錄與實驗設定不符")
    return rows


def run(path: Path = DATA, sizes: tuple[int, ...] = SIZES, limit: float = LIMIT) -> None:
    rows = read_rows(path, sizes, limit)
    if len(rows) == 2 * len(sizes) or (rows and rows[-1]["status"] == "timeout"):
        print("已完成或已達時間上限。")
        return
    print(f"PID = {os.getpid()}，產生 {max(sizes):,} 把實驗金鑰。", flush=True)
    seeds = draw_seeds(max(sizes))
    keys = make_lab_keys(seeds, WIDTH, prime_bits=BITS // 2)
    numbers = [key.n for key in keys]
    if len(set(numbers)) != max(sizes) or any(n.bit_length() != BITS for n in numbers):
        raise AssertionError("模數重複或位元數不符")

    done = {(int(row["keys"]), row["method"]) for row in rows}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        if file.tell() == 0:
            writer.writerow(FIELDS)
            file.flush()
        for size in sizes:
            moduli = numbers[:size]
            expected = expected_indices(seeds[:size])
            # 兩種方法都要與相同的生成紀錄逐一核對，不能只比較總數。
            for method in METHODS:
                if (size, method) in done:
                    continue
                test = batch if method == "batch" else pairwise
                calls = size if method == "batch" else math.comb(size, 2)
                print(f"開始 {size:,} 把，{method}，上限 {limit} CPU 秒", flush=True)
                start = time.process_time()
                try:
                    found = test(moduli, start + limit)
                    seconds = time.process_time() - start
                    if seconds >= limit:
                        raise TimeoutError
                except TimeoutError:
                    seconds = time.process_time() - start
                    writer.writerow(
                        [size, BITS, WIDTH, method, "", "", f"{seconds:.6f}", limit, "timeout"]
                    )
                    file.flush()
                    print(f"逾時，停止增加規模。耗時 {seconds:.6f} 秒", flush=True)
                    return
                if found != expected:
                    raise AssertionError(f"{method} 找到的金鑰編號與原始種子不符")
                writer.writerow(
                    [size, BITS, WIDTH, method, calls, len(found), f"{seconds:.6f}", limit, "ok"]
                )
                file.flush()
                print(
                    f"通過 {len(found):,} 把共用質數的金鑰核對，耗時 {seconds:.6f} 秒", flush=True
                )


if __name__ == "__main__":
    run()
