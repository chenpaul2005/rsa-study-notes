"""圖 7：用 SymPy 預設方法分解本機產生的教學模數，每種長度限一小時 CPU 時間。"""

import csv
import math
import os
import random
import signal
import time
from pathlib import Path
from types import FrameType

import sympy

import rsa
from trial_division import LIMIT, RESULTS

CSV = RESULTS.with_name("laptop.csv")
SIZES = (*range(32, 81, 8), *range(96, 257, 16))
FIELDS = ["bits", "n", "sympy", "seconds", "limit_seconds", "status", "factor", "cofactor"]


def sample(bits: int) -> rsa.KeyPair:
    """與圖 1 用相同的產生方式，未刻意安排兩個質數的性質。"""
    if bits not in SIZES:
        raise ValueError("只測試預先指定的教學長度")
    return rsa.generate_keypair(bits, rng=random.Random(2026 + bits))


def measure(bits: int, limit: float) -> list:
    key = sample(bits)
    n = key.n

    # 定時器只負責喚醒檢查，依行程耗用的 CPU 秒數判定，暫停期間不計時。
    def check_time(_number: int, _frame: FrameType | None) -> None:
        remaining = limit - (time.process_time() - start)
        if remaining <= 0:
            raise TimeoutError
        # 每次只排定下一次檢查。逾時後不再排程，避免清理資源時又收到訊號。
        signal.setitimer(signal.ITIMER_REAL, min(remaining, 0.05))

    handler = signal.signal(signal.SIGALRM, check_time)
    try:
        start = time.process_time()
        signal.setitimer(signal.ITIMER_REAL, min(limit, 0.05))
        factors = sympy.factorint(n)
        seconds = time.process_time() - start
    except TimeoutError:
        seconds = time.process_time() - start
        if seconds < limit:
            raise
        factors = {}
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, handler)

    row = [bits, n, sympy.__version__, f"{seconds:.9f}", limit]
    if seconds >= limit:
        return [*row, "timeout", "", ""]
    if factors != {key.p: 1, key.q: 1}:
        raise AssertionError("未得到原本的兩個質數")
    return [*row, "ok", *sorted(factors)]


def read_rows(path: Path = CSV, limit: float = LIMIT) -> list[dict[str, str]]:
    if not path.exists() or not path.stat().st_size:
        return []
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != FIELDS:
            raise ValueError("欄位不符")
        rows = list(reader)
    for index, row in enumerate(rows):
        bits = int(row["bits"])
        n = int(row["n"])
        seconds = float(row["seconds"])
        if index >= len(SIZES) or bits != SIZES[index] or n.bit_length() != bits:
            raise ValueError("長度或順序有誤")
        if not 0 < seconds < math.inf or float(row["limit_seconds"]) != limit:
            raise ValueError("時間紀錄不符")
        if row["sympy"] != rows[0]["sympy"]:
            raise ValueError("函式庫版本不一致")
        if row["status"] == "timeout":
            if index != len(rows) - 1 or seconds < limit or row["factor"] or row["cofactor"]:
                raise ValueError("逾時資料有誤")
        elif row["status"] == "ok":
            if seconds >= limit or int(row["factor"]) * int(row["cofactor"]) != n:
                raise ValueError("分解紀錄有誤")
        else:
            raise ValueError("狀態不符")
    return rows


def run(path: Path = CSV, limit: float = LIMIT) -> None:
    if not 0 < limit <= LIMIT:
        raise ValueError("每筆最多一小時")
    rows = read_rows(path, limit)
    if len(rows) == len(SIZES) or rows and rows[-1]["status"] == "timeout":
        print("實驗已結束。")
        return
    if rows and rows[0]["sympy"] != sympy.__version__:
        raise ValueError("續跑的 SymPy 版本不符")
    for row in rows:
        if sample(int(row["bits"])).n != int(row["n"]):
            raise ValueError("續跑的模數不符")
    print(f"PID = {os.getpid()}，SymPy {sympy.__version__}，每筆上限 {limit} 秒", flush=True)
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if not file.tell():
            writer.writerow(FIELDS)
            file.flush()
        for bits in SIZES[len(rows) :]:
            print(f"開始測試 {bits} 位元", flush=True)
            result = measure(bits, limit)
            writer.writerow(result)
            file.flush()
            print(f"{bits} 位元：{result[3]} 秒，{result[5]}", flush=True)
            if result[5] == "timeout":
                break


if __name__ == "__main__":
    run()
