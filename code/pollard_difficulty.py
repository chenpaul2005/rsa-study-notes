"""圖 6：固定 1024 位元模數的長度，改變 p−1 的最大質因數。

只使用自行產生的實驗金鑰。執行 python3 pollard_difficulty.py 可接續已完成的資料點。
在 macOS 上用 kill -STOP PID 暫停、kill -CONT PID 繼續。暫停期間不計入 CPU 時間。
"""

import csv
import math
import os
import random
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Optional

import rsa

DATA = Path(__file__).resolve().parents[1] / "data" / "pollard_difficulty.csv"
LEVELS = range(10, 29, 2)
LIMIT = 3600
FIELDS = [
    "level",
    "largest_prime",
    "bound",
    "bits",
    "base",
    "prime_count",
    "gcd_result",
    "cpu_seconds",
    "limit_seconds",
    "status",
]


def largest_prime(level: int) -> int:
    """從 2 的指定次方往下找第一個質數，以此作為實驗界限。"""
    for candidate in range(2**level - 1, 2, -2):
        if all(candidate % d for d in range(3, math.isqrt(candidate) + 1, 2)):
            return candidate
    raise ValueError("找不到指定範圍的質數")


def lab_key(level: int) -> tuple[rsa.KeyPair, list[int]]:
    """令 p−1 為相異質數的乘積，最大質因數以外的質因數都小於 1,000。"""
    rng = random.Random(f"step6-{level}")
    largest = largest_prime(level)
    choices = [p for p in range(3, 1000, 2) if all(p % d for d in range(3, math.isqrt(p) + 1, 2))]
    while True:
        factors = [2, largest]
        product = 2 * largest
        rng.shuffle(choices)
        for prime in choices:
            factors.append(prime)
            product *= prime
            if product.bit_length() >= 512:
                break
        p = product + 1
        if p >> 510 == 3 and rsa.is_probable_prime(p, rng=rng):
            break
    while True:
        q = rsa.random_prime(512, rng)
        if p != q and (p * q).bit_length() == 1024 and (q - 1) % 65537:
            return rsa.make_keypair(p, q, 65537), factors


def prime_powers(bound: int) -> Iterator[int]:
    """依序列出每個質數不超過 B 的最大冪，全部相乘即為 lcm(1,…,B)。"""
    # 用篩法排除合數，避免把 1 到 B 的整數全部傳給 math.lcm。
    sieve = bytearray(b"\x01") * (bound + 1)
    for p in range(2, math.isqrt(bound) + 1):
        if sieve[p]:
            count = (bound - p * p) // p + 1
            sieve[p * p :: p] = bytes(count)
    for prime in range(2, bound + 1):
        if sieve[prime]:
            power = prime
            while power * prime <= bound:
                power *= prime
            yield power


def measure(n: int, bound: int, limit: float) -> tuple[Optional[int], int, float]:
    """固定底數 2，回傳最大公因數、已處理的質數個數與 CPU 秒數。逾時回傳 None。"""
    start = time.process_time()
    residue = 2
    g = math.gcd(residue, n)
    count = 0
    if g == 1:
        # 第 5 章第 38 頁。利用 (a^u)^v = a^(uv)，不必把整個指數存成一個大整數。
        for count, power in enumerate(prime_powers(bound), 1):
            residue = rsa.mod_pow(residue, power, n)
            if count % 256 == 0 and time.process_time() - start >= limit:
                return None, count, time.process_time() - start
        g = math.gcd(residue - 1, n)
    elapsed = time.process_time() - start
    return (g if elapsed < limit else None), count, elapsed


def saved_rows(path: Path, limit: float) -> list[dict[str, str]]:
    """確認舊紀錄是同一組設定，避免混用不同上限或重複寫入。"""
    if not path.exists() or not path.stat().st_size:
        return []
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != FIELDS:
            raise ValueError("CSV 欄位與實驗設定不符")
        rows = list(reader)
    if [int(row["level"]) for row in rows] != list(LEVELS[: len(rows)]):
        raise ValueError("資料點重複或順序有誤")
    for index, row in enumerate(rows):
        bound = largest_prime(int(row["level"]))
        if not (
            int(row["largest_prime"]) == int(row["bound"]) == bound
            and row["bits"] == "1024"
            and row["base"] == "2"
            and float(row["limit_seconds"]) == limit
        ):
            raise ValueError("已存紀錄與實驗設定不符")
        seconds = float(row["cpu_seconds"])
        if row["status"] == "timeout":
            if index != len(rows) - 1 or seconds < limit or row["gcd_result"]:
                raise ValueError("逾時紀錄有誤")
        elif not (
            0 < seconds < limit
            and (row["status"], row["gcd_result"])
            in {("ok", "p"), ("ok", "q"), ("failed", "1"), ("failed", "n")}
        ):
            raise ValueError("已存紀錄的分解結果或時間有誤")
    return rows


def run(path: Path = DATA, limit: float = LIMIT) -> None:
    rows = saved_rows(path, limit)
    if rows and rows[-1]["status"] == "timeout":
        print("最後一筆已逾時，停止增加界限。")
        return
    print(f"PID = {os.getpid()}，每筆上限 {limit} CPU 秒", flush=True)
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        if file.tell() == 0:
            writer.writerow(FIELDS)
            file.flush()
        for level in LEVELS[len(rows) :]:
            key, factors = lab_key(level)
            bound = max(factors)
            if math.prod(factors) != key.p - 1 or len(set(factors)) != len(factors):
                raise AssertionError("p−1 不符合實驗設計")
            print(f"開始測試 2^{level} 附近的 B = {bound:,}", flush=True)
            g, count, seconds = measure(key.n, bound, limit)
            # 計時結束後，才以原金鑰核對最大公因數和商。
            if g is None:
                status, result = "timeout", ""
            elif g in (1, key.n):
                status, result = "failed", "1" if g == 1 else "n"
            else:
                if {g, key.n // g} != {key.p, key.q}:
                    raise AssertionError("分解結果與原金鑰不符")
                status, result = "ok", "p" if g == key.p else "q"
            writer.writerow(
                [
                    level,
                    bound,
                    bound,
                    key.n.bit_length(),
                    2,
                    count,
                    result,
                    f"{seconds:.6f}",
                    limit,
                    status,
                ]
            )
            file.flush()
            print(f"  {status}，耗時 {seconds:.6f} 秒", flush=True)
            if status == "timeout":
                break


if __name__ == "__main__":
    run()
