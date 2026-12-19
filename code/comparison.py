"""圖 8 的配對比較。每種長度共用一個刻意設計的教學模數，不接受外部金鑰。"""

import csv
import math
import os
import random
import time
from collections.abc import Callable
from itertools import combinations
from pathlib import Path
from statistics import median

import rsa
from broadcast import combine
from pollard_p1 import BOUND, pollard_step, small_primes
from small_message import DATA, REPEATS, cube_root, exact_root
from trial_division import LIMIT, trial_division

CSV = DATA / "comparison.csv"
SIZES = (32, 40, 48, 56, 64, 72, 128, 256, 512, 1024, 2048)
TRIAL_MAX = 72
METHODS = ("root", "broadcast", "shared", "pollard")
FIELDS = ["bits", "n", "method", "repeats", "per_repeat", "cpu_seconds", "limit_seconds", "status"]


def target(bits: int) -> rsa.KeyPair:
    """只選會出現講義第 39 頁非平凡因數的例子，不用來估計成功率。"""
    half = bits // 2
    rng = random.Random(f"comparison-{bits}")
    exponent = math.lcm(*range(1, BOUND + 1))
    primes = small_primes()
    # 小模數直接檢查整除條件。大模數沿用表 2 的相異質因數組。
    while True:
        if bits <= TRIAL_MAX:
            p = rsa.random_prime(half, rng)
            if exponent % (p - 1):
                continue
        else:
            rng.shuffle(primes)
            product = 2
            for prime in primes:
                if prime != 3:
                    product *= prime
                if product.bit_length() >= half:
                    break
            p = product + 1
            if p.bit_length() != half or p % 3 != 2 or not rsa.is_probable_prime(p, rng=rng):
                continue
        if p % 3 == 2 and p >> (half - 2) == 3:
            break

    while True:
        q = rsa.random_prime(half, rng)
        if q % 3 == 2 and (p * q).bit_length() == bits and pow(2, exponent, q) != 1:
            return rsa.make_keypair(p, q, 3)


def examples(key: rsa.KeyPair) -> dict[str, tuple[Callable[[], int | None], int]]:
    """給每種方法各自需要的資料。明文和額外的模數不計入執行時間。"""
    n = key.n
    bits = n.bit_length()
    rng = random.Random(f"additional-{bits}")
    # 第一個明文取恰好能還原的最大值。第二個明文須合併三份密文才能還原。
    short = cube_root(n - 1)
    cipher = rsa.encrypt(short, n, 3)
    long = (1 << (bits - 2)) | rng.getrandbits(bits - 2)
    moduli = [n]
    while len(moduli) < 3:
        other = rsa.generate_keypair(bits, e=3, rng=rng).n
        if all(math.gcd(other, m) == 1 for m in moduli):
            moduli.append(other)
    assert all(a * b < long**3 for a, b in combinations(moduli, 2))
    assert long**3 < math.prod(moduli)
    pairs = [(m, rsa.encrypt(long, m, 3)) for m in moduli]
    # 共用質數的另一把金鑰獨立於廣播組。
    while True:
        r = rsa.random_prime(bits // 2, rng)
        shared = key.p * r
        if r % 3 == 2 and shared.bit_length() == bits and math.gcd(r, math.prod(moduli)) == 1:
            break
    return {
        "root": (lambda: exact_root(cipher), short),
        "broadcast": (lambda: exact_root(combine(pairs)), long),
        "shared": (lambda: math.gcd(n, shared), key.p),
        "pollard": (lambda: pollard_step(n, BOUND), key.p),
    }


def measure(
    method: str, operation: Callable[[], int | None], expected: int, bits: int
) -> tuple[int, float]:
    # 對極短的運算整批計時，降低時鐘解析度造成的誤差。
    count = {"shared": 500, "root": 50, "broadcast": 10 if bits <= 256 else 1, "pollard": 1}[method]
    times = []
    for _ in range(REPEATS):
        start = time.process_time_ns()
        for _ in range(count):
            result = operation()
        times.append((time.process_time_ns() - start) / count)
        if result != expected:
            raise AssertionError(f"{bits} 位元的 {method} 結果與輸入不符")
    return count, median(times) / 1e9


def read_rows(path: Path = CSV) -> list[dict[str, str]]:
    if not path.exists() or not path.stat().st_size:
        return []
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != FIELDS:
            raise ValueError("欄位不符")
        rows = list(reader)
    index = 0
    stopped = False
    for bits in SIZES:
        if index == len(rows):
            break
        n = int(rows[index]["n"])
        methods = METHODS if stopped or bits > TRIAL_MAX else (*METHODS, "trial")
        for method in methods:
            if index == len(rows):
                return rows
            row = rows[index]
            seconds = float(row["cpu_seconds"])
            if (int(row["bits"]), int(row["n"]), row["method"]) != (
                bits,
                n,
                method,
            ) or n.bit_length() != bits:
                raise ValueError("長度、模數或方法不符")
            if int(row["limit_seconds"]) != LIMIT or not 0 < seconds < math.inf:
                raise ValueError("時間紀錄有誤")
            timed_out = seconds >= LIMIT
            if row["status"] != ("timeout" if timed_out else "ok") or (
                timed_out and method != "trial"
            ):
                raise ValueError("狀態有誤")
            if (
                int(row["repeats"]) != (1 if method == "trial" else REPEATS)
                or int(row["per_repeat"]) < 1
            ):
                raise ValueError("重複次數有誤")
            stopped |= timed_out
            index += 1
    if index != len(rows):
        raise ValueError("超出規劃範圍")
    return rows


def run(path: Path = CSV) -> None:
    rows = read_rows(path)
    saved = {(int(r["bits"]), r["method"]): int(r["n"]) for r in rows}
    stopped = any(r["status"] == "timeout" for r in rows)
    print(f"PID = {os.getpid()}，每筆上限 {LIMIT} 秒", flush=True)
    with path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        if not file.tell():
            writer.writerow(FIELDS)
        for bits in SIZES:
            methods = METHODS if stopped or bits > TRIAL_MAX else (*METHODS, "trial")
            pending = [m for m in methods if (bits, m) not in saved]
            if not pending:
                continue
            key = target(bits)
            if saved.get((bits, "root"), key.n) != key.n:
                raise ValueError("續跑時的模數不一致")
            tasks = examples(key) if pending != ["trial"] else {}
            for method in pending:
                print(f"{bits} 位元，{method}", flush=True)
                status = "ok"
                if method == "trial":
                    repeats = count = 1
                    factor, seconds = trial_division(key.n)
                    if factor is None:
                        status = "timeout"
                        stopped = True
                    elif factor != min(key.p, key.q):
                        raise AssertionError("試除結果不符")
                else:
                    repeats = REPEATS
                    count, seconds = measure(method, *tasks[method], bits)
                writer.writerow(
                    [bits, key.n, method, repeats, count, f"{seconds:.12f}", LIMIT, status]
                )
                file.flush()
                print(f"  {seconds:.9g} 秒，{status}", flush=True)


if __name__ == "__main__":
    run()
