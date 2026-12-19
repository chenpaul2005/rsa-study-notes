"""試除法基準實驗（第 5 章投影片第 10、36 頁）。

執行 python3 trial_division.py，逐筆寫入 data/trial_division.csv。
再次執行會略過已完成的位元數，遇到逾時紀錄就停止。
在 macOS 上可用 kill -STOP PID 暫停、kill -CONT PID 繼續。
"""

import csv
import os
import random
import time
from itertools import count
from math import isqrt
from pathlib import Path
from typing import Optional

import rsa

RESULTS = Path(__file__).resolve().parents[1] / "data" / "trial_division.csv"
LIMIT = 3600
FIELDS = ["bits", "n", "seconds", "limit_seconds", "status", "factor", "cofactor"]


def trial_division(n: int, limit: float = LIMIT) -> tuple[Optional[int], float]:
    """回傳最小質因數與 CPU 秒數。質數回傳本身，逾時則回傳 None。"""
    if n < 2 or limit <= 0:
        raise ValueError("n 必須至少為 2，時間上限必須為正數")

    start = time.process_time()
    if n % 2 == 0:
        return 2, time.process_time() - start

    # 合數必有質因數不大於其平方根。直接試所有奇數，省去建立質數表的步驟。
    stop = isqrt(n) + 1
    # 每試完一批才讀取時鐘，避免每次取餘數都多花一次計時的成本。
    width = 2 * 32_768
    for first in range(3, stop, width):
        for divisor in range(first, min(first + width, stop), 2):
            if n % divisor == 0:
                elapsed = time.process_time() - start
                return (divisor if elapsed < limit else None), elapsed
        elapsed = time.process_time() - start
        if elapsed >= limit:
            return None, elapsed
    return n, time.process_time() - start


def run(path: Path = RESULTS, limit: float = LIMIT) -> None:
    """從 32 位元開始，每次增加 8 位元，直到某一筆逾時。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    bits = 32
    if path.exists() and path.stat().st_size:
        with path.open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames != FIELDS:
                raise ValueError("CSV 欄位與實驗格式不符")
            for row in reader:
                if int(row["bits"]) != bits or float(row["limit_seconds"]) != limit:
                    raise ValueError("位元數或時間上限與實驗設定不符")
                if row["status"] == "timeout":
                    print(f"{bits} 位元已逾時，實驗結束。")
                    return
                product = int(row["factor"]) * int(row["cofactor"])
                if row["status"] != "ok" or product != int(row["n"]):
                    raise ValueError(f"{bits} 位元的紀錄有誤")
                bits += 8

    print(f"PID = {os.getpid()}，每筆上限 {limit} 秒", flush=True)
    with path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        if file.tell() == 0:
            writer.writerow(FIELDS)
            file.flush()
        for size in count(bits, 8):
            # 每種長度各用固定種子，方便重現與續跑。這些金鑰只供實驗使用。
            key = rsa.generate_keypair(size, rng=random.Random(2026 + size))
            print(f"開始測試 {size} 位元，n = {key.n}", flush=True)
            factor, seconds = trial_division(key.n, limit)
            if factor is None:
                writer.writerow([size, key.n, f"{seconds:.6f}", limit, "timeout", "", ""])
                file.flush()
                print(f"  {seconds:.6f} 秒仍未完成，停止實驗。", flush=True)
                break

            # 只把 n 交給試除法。計時結束後才拿原本的兩個質數核對。
            cofactor = key.n // factor
            if (factor, cofactor) != tuple(sorted((key.p, key.q))):
                raise AssertionError(f"{size} 位元的分解結果與原金鑰不符")
            writer.writerow([size, key.n, f"{seconds:.6f}", limit, "ok", factor, cofactor])
            file.flush()
            print(f"  {factor} × {cofactor}，耗時 {seconds:.6f} 秒", flush=True)


if __name__ == "__main__":
    run()
