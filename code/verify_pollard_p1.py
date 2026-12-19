"""核對第 5 章 Pollard p−1 例題、圖 5 和表 2。"""

import csv
import math
from collections import Counter

import rsa
from pollard_p1 import BOUND, DATA, GROUPS, TRIALS, lab_key, pollard_step


def verify_examples() -> None:
    # 第 38、41、42 頁：核對最小公倍數、模冪、最大公因數和商。
    for n, bound, exponent, residue, p, q in [
        (299, 4, 12, 209, 13, 23),
        (1241143, 13, 360360, 861526, 547, 2269),
    ]:
        assert math.lcm(*range(1, bound + 1)) == exponent
        assert rsa.mod_pow(2, exponent, n) == pow(2, exponent, n) == residue
        assert pollard_step(n, bound) == p and n == p * q
        print(f"通過例題：B = {bound}，M = {exponent}，餘數 {residue}，{n} = {p} × {q}")
    assert 360360 % 256 != 0

    # 第 40 頁：即使提高 B，也有可能同時得到兩個因數而使 g = n。
    assert pollard_step(299, 2) == 1
    assert pollard_step(299, 11) == 299
    assert pollard_step(299, 2, base=13) == 13
    print("通過 g = 1、g = n 及底數已含公因數的檢查")


def verify_result(row: dict[str, str], key: rsa.KeyPair) -> None:
    """用內建 pow 分別計算模 p、模 q 的餘數，獨立核對記錄的 g。"""
    assert int(row["bits"]) == key.n.bit_length() == 1024
    assert int(row["base"]) == 2 and float(row["cpu_seconds"]) > 0
    exponent = math.lcm(*range(1, int(row["bound"]) + 1))
    has_p = pow(2, exponent, key.p) == 1
    has_q = pow(2, exponent, key.q) == 1
    expected = {(False, False): "1", (True, False): "p", (False, True): "q", (True, True): "n"}
    assert row["gcd_result"] == expected[has_p, has_q]
    assert int(row["success"]) == int(has_p != has_q)


def verify_csv() -> None:
    with (DATA / "pollard_groups.csv").open(encoding="utf-8", newline="") as file:
        groups = list(csv.DictReader(file))
    with (DATA / "pollard_bounds.csv").open(encoding="utf-8", newline="") as file:
        sweep = list(csv.DictReader(file))

    assert [(r["group"], int(r["trial"])) for r in groups] == [
        (group, i) for group in GROUPS for i in range(1, TRIALS + 1)
    ]
    moduli = set()
    for row in groups:
        group = row["group"]
        key, factors = lab_key(group, int(row["trial"]))
        assert key.n not in moduli and int(row["bound"]) == BOUND
        moduli.add(key.n)
        if group == "control":
            assert not row["largest_prime"] and not row["largest_prime_power"]
        else:
            counts = Counter(factors)
            repeats = {p: k for p, k in counts.items() if k > 1}
            assert repeats == {"distinct": {}, "repeat67": {67: 2}, "repeat71": {71: 2}}[group]
            assert math.prod(factors) == key.p - 1
            assert all(rsa.is_probable_prime(p) for p in counts)
            assert int(row["largest_prime"]) == max(counts) <= BOUND
            assert int(row["largest_prime_power"]) == max(p**k for p, k in counts.items())
        verify_result(row, key)
    print(f"通過表 2 的 {len(groups)} 把相異金鑰與完整質數冪檢查")

    key, factors = lab_key("repeat71", 1)
    bounds = [int(row["bound"]) for row in sweep]
    assert bounds == sorted({2, max(factors), *range(500, 6001, 500), *range(5036, 5047)})
    for row in sweep:
        assert row["group"] == "repeat71" and int(row["trial"]) == 1
        assert int(row["largest_prime"]) == max(factors)
        assert int(row["largest_prime_power"]) == 71**2
        verify_result(row, key)
    print(f"通過圖 5 的 {len(sweep)} 筆界限紀錄")


if __name__ == "__main__":
    verify_examples()
    verify_csv()
