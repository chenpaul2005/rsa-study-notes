"""實驗 A：用自行產生的 RSA 金鑰，觀察共用質數的比例。

執行 python3 shared_prime.py。每批獨立比較 1,000 把金鑰，不跨批比較。
固定亂數種子只為了重現課堂實驗，這些金鑰不可用於實際通訊。
"""

import csv
import math
import random
import time
from collections import Counter
from pathlib import Path

import rsa

DATA = Path(__file__).resolve().parents[1] / "data" / "shared_prime.csv"
COUNT = 1000
WIDTHS = range(7, 21)
E = 65537


def expected_fraction(bits: int, count: int) -> float:
    """固定一把金鑰，其餘每把都避開相同種子的機率為 (1 - 2⁻ᵇ) 的 count-1 次方。"""
    return 1 - (1 - 1 / (2**bits)) ** (count - 1)


def draw_seeds(bits: int) -> list[int]:
    """每把金鑰獨立抽一次，允許重複抽到同一個種子。"""
    rng = random.Random(2026 + bits)
    return [rng.getrandbits(bits) for _ in range(COUNT)]


def lab_prime(bits: int, rng: random.Random) -> int:
    """讓兩個質數的最高兩位都是 1，確保相乘後的位元數恰好加倍。"""
    while True:
        p = rsa.random_prime(bits, rng)
        if p >> (bits - 2) == 3 and (p - 1) % E != 0:
            return p


def make_lab_keys(seeds: list[int], width: int, prime_bits: int = 256) -> list[rsa.KeyPair]:
    """只限制 p 的種子長度。q 由另一個亂數序列依序產生。"""
    q_rng = random.Random(f"q-{width}")
    prime_by_seed = {}
    keys = []
    for seed in seeds:
        # 同一批中，相同的種子一定對應同一個 p，只需產生一次。
        if seed not in prime_by_seed:
            prime_by_seed[seed] = lab_prime(prime_bits, random.Random(f"p-{width}-{seed}"))
        q = lab_prime(prime_bits, q_rng)
        keys.append(rsa.make_keypair(prime_by_seed[seed], q, E))

    # 除了刻意重複使用的 p，不允許其他質數重複，否則無法單獨觀察種子的影響。
    primes = set(prime_by_seed.values()) | {key.q for key in keys}
    if len(primes) != len(prime_by_seed) + len(keys):
        raise AssertionError("實驗出現非預期的重複質數")
    return keys


def run_batch(width: int) -> tuple[int, int, float]:
    seeds = draw_seeds(width)
    keys = make_lab_keys(seeds, width)
    moduli = [key.n for key in keys]
    if len(set(moduli)) != COUNT or any(n.bit_length() != 512 for n in moduli):
        raise AssertionError("每批必須有 1,000 個相異的 512 位元模數")

    # 計時範圍內只使用模數。若三把金鑰共用一個質數，會有三對，但每把只算一次。
    found = {}
    matched_pairs = 0
    start = time.process_time()
    for i in range(COUNT):
        for j in range(i):
            factor = math.gcd(moduli[i], moduli[j])
            if factor > 1:
                found[i] = found[j] = factor
                matched_pairs += 1
    seconds = time.process_time() - start

    # 用原始種子和已知質數逐把核對，不能只比對總數。
    frequencies = Counter(seeds)
    expected = {i: keys[i].p for i, seed in enumerate(seeds) if frequencies[seed] > 1}
    if found != expected:
        raise AssertionError(f"{width} 位元的共用質數與生成紀錄不符")
    return len(found), matched_pairs, seconds


def main() -> None:
    DATA.parent.mkdir(exist_ok=True)
    done = set()
    if DATA.exists():
        with DATA.open(encoding="utf-8", newline="") as file:
            done = {int(row["seed_bits"]) for row in csv.DictReader(file)}

    with DATA.open("a", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        if file.tell() == 0:
            writer.writerow(
                [
                    "seed_bits",
                    "key_bits",
                    "keys",
                    "pairs",
                    "matched_pairs",
                    "affected_keys",
                    "observed_fraction",
                    "expected_fraction",
                    "cpu_seconds",
                ]
            )
        for bits in WIDTHS:
            if bits in done:
                continue
            affected, matches, seconds = run_batch(bits)
            theory = expected_fraction(bits, COUNT)
            writer.writerow(
                [
                    bits,
                    512,
                    COUNT,
                    math.comb(COUNT, 2),
                    matches,
                    affected,
                    affected / COUNT,
                    f"{theory:.10f}",
                    f"{seconds:.6f}",
                ]
            )
            file.flush()
            print(
                f"{bits} 位元：{affected}/{COUNT} 把共用質數，預期 {theory:.2%}，"
                f"兩兩比較耗時 {seconds:.3f} 秒",
                flush=True,
            )


if __name__ == "__main__":
    main()
