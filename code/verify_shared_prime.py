"""核對課堂例題、共用質數的判斷與圖 3 的每筆實驗紀錄。"""

import csv
from collections import Counter
from itertools import combinations, product
from math import comb, gcd, isclose, prod

from shared_prime import COUNT, DATA, WIDTHS, draw_seeds, expected_fraction, make_lab_keys


def verify_examples() -> None:
    # 第 1 章第 23 頁與第 3 章第 16 頁。
    assert gcd(100, 35) == 5
    any_match = 1 - prod((365 - i) / 365 for i in range(23))
    assert round(100 * any_match, 2) == 50.73
    print("通過課堂例題：gcd(100, 35) = 5，23 人中至少兩人同生日的機率約為 50.73%")

    # 窮舉三把金鑰各有四種種子的 64 種情形，檢查共用種子的金鑰比例。
    total = 0
    for seeds in product(range(4), repeat=3):
        total += sum(seeds.count(seed) > 1 for seed in seeds)
    assert total / (64 * 3) == expected_fraction(2, 3)
    assert expected_fraction(2, 1) == 0
    print("通過 64 種種子組合的窮舉檢查")

    # 先用小數字檢查相同種子出現三次，以及完全沒有共用質數的情況。
    for seeds in ([1, 1, 1, 2], [1, 2, 3, 4]):
        keys = make_lab_keys(seeds, width=3, prime_bits=32)
        for i, j in combinations(range(len(keys)), 2):
            expected = keys[i].p if seeds[i] == seeds[j] else 1
            assert gcd(keys[i].n, keys[j].n) == expected

    # 另外用兩把 2048 位元實驗金鑰驗證，與圖 3 的統計分開。
    a, b = make_lab_keys([42, 42], width=12, prime_bits=1024)
    assert a.n.bit_length() == b.n.bit_length() == 2048 and a.n != b.n
    shared = gcd(a.n, b.n)
    assert shared == a.p == b.p
    assert a.n // shared == a.q and b.n // shared == b.q
    print("通過無重複、三把共用質數及兩把 2048 位元金鑰的因數檢查")


def verify_csv() -> None:
    with DATA.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert [int(row["seed_bits"]) for row in rows] == list(WIDTHS)
    for row in rows:
        bits = int(row["seed_bits"])
        seeds = draw_seeds(bits)
        assert len(seeds) == int(row["keys"]) == COUNT
        assert all(0 <= seed < 2**bits for seed in seeds)
        assert int(row["key_bits"]) == 512
        assert int(row["pairs"]) == comb(COUNT, 2)

        # 從各個種子的出現次數直接計算，不必重跑模數的兩兩比較。
        sizes = Counter(seeds).values()
        affected = sum(size for size in sizes if size >= 2)
        assert int(row["matched_pairs"]) == sum(comb(size, 2) for size in sizes)
        assert int(row["affected_keys"]) == affected
        assert float(row["observed_fraction"]) == affected / COUNT
        assert isclose(
            float(row["expected_fraction"]), expected_fraction(bits, COUNT), abs_tol=1e-10
        )
        assert 0 < float(row["cpu_seconds"]) < 3600
    print(f"通過 {len(rows)} 批紀錄檢查，合計 {len(rows) * comb(COUNT, 2):,} 次比較")


if __name__ == "__main__":
    verify_examples()
    verify_csv()
