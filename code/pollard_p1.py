"""第 5 章第 37–42 頁：以自製的實驗金鑰比較 Pollard p−1 的三種計算結果。"""

import csv
import math
import random
import time
from collections import Counter
from pathlib import Path

import rsa

DATA = Path(__file__).resolve().parents[1] / "data"
BOUND = 5000
TRIALS = 10
GROUPS = ("distinct", "repeat67", "repeat71", "control")


def pollard_step(n: int, bound: int, base: int = 2) -> int:
    """按講義做一輪，回傳最大公因數 g。只有 1 < g < n 才算成功。"""
    if bound < 2 or not 2 <= base < n:
        raise ValueError("界限 B 至少為 2，底數 a 須滿足 2 ≤ a < n")
    g = math.gcd(base, n)
    if g > 1:
        return g
    exponent = math.lcm(*range(1, bound + 1))
    residue = rsa.mod_pow(base, exponent, n)
    return math.gcd(residue - 1, n)


def small_primes() -> list[int]:
    """用試除法列出候選奇質數。67 與 71 留給指定的重複因數。"""
    primes = []
    for candidate in range(3, BOUND + 1, 2):
        if candidate in (67, 71):
            continue
        if all(candidate % d for d in range(3, math.isqrt(candidate) + 1, 2)):
            primes.append(candidate)
    return primes


def lab_key(group: str, trial: int) -> tuple[rsa.KeyPair, list[int]]:
    """回傳一把 1024 位元實驗金鑰及已知的 p−1 質因數。對照組不預設分解形式。"""
    rng = random.Random(f"step5-{group}-{trial}")
    if group == "control":
        return rsa.generate_keypair(1024, rng=rng), []

    # 固定 2 和指定的平方項，其餘質因數都不重複。亂數種子只供重現實驗。
    fixed = {"distinct": [2], "repeat67": [2, 67, 67], "repeat71": [2, 71, 71]}
    choices = small_primes()
    while True:
        factors = fixed[group].copy()
        product = math.prod(factors)
        rng.shuffle(choices)
        for prime in choices:
            factors.append(prime)
            product *= prime
            if product.bit_length() >= 512:
                break
        p = product + 1
        # 取最高兩位都是 1 的 512 位元候選值，方便配出 1024 位元的模數。
        if p >> 510 == 3 and rsa.is_probable_prime(p, rng=rng):
            break

    while True:
        q = rsa.random_prime(512, rng)
        if p != q and (p * q).bit_length() == 1024 and (q - 1) % 65537 != 0:
            return rsa.make_keypair(p, q, 65537), factors


FIELDS = [
    "group",
    "trial",
    "bits",
    "base",
    "bound",
    "largest_prime",
    "largest_prime_power",
    "gcd_result",
    "success",
    "cpu_seconds",
]


def measure(key: rsa.KeyPair, factors: list[int], bound: int) -> list:
    """只計算一輪所需的 CPU 時間。計時後才用已知的 p、q 核對結果。"""
    start = time.process_time()
    g = pollard_step(key.n, bound)
    seconds = time.process_time() - start

    outcomes = {1: "1", key.p: "p", key.q: "q", key.n: "n"}
    if g not in outcomes:
        raise AssertionError("最大公因數與原本的質因數不符")
    # 對照組未分解 p−1，兩欄留白。受控組則把相同底數合併成完整質數冪。
    powers = [prime**count for prime, count in Counter(factors).items()]
    return [
        key.n.bit_length(),
        2,
        bound,
        max(factors, default=""),
        max(powers, default=""),
        outcomes[g],
        int(1 < g < key.n),
        f"{seconds:.6f}",
    ]


def main() -> None:
    DATA.mkdir(exist_ok=True)
    with (DATA / "pollard_groups.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(FIELDS)
        for group in GROUPS:
            for trial in range(1, TRIALS + 1):
                key, factors = lab_key(group, trial)
                writer.writerow([group, trial, *measure(key, factors, BOUND)])
            file.flush()
            print(f"表 2：完成 {group} 組的 {TRIALS} 把金鑰", flush=True)

    # 圖 5 事先固定為含 71² 這一組的第一把金鑰，改變 B 時不更換金鑰或底數。
    key, factors = lab_key("repeat71", 1)
    bounds = {2, max(factors), *range(500, 6001, 500), *range(5036, 5047)}
    with (DATA / "pollard_bounds.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(FIELDS)
        for bound in sorted(bounds):
            writer.writerow(["repeat71", 1, *measure(key, factors, bound)])
    print(f"圖 5：完成 {len(bounds)} 個界限的測試")


if __name__ == "__main__":
    main()
