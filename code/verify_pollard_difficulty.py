"""核對圖 6 的資料，不必重跑完整的計時實驗。"""

import math

from pollard_difficulty import DATA, LEVELS, LIMIT, lab_key, measure, prime_powers, saved_rows
from pollard_p1 import pollard_step


def verify_examples() -> None:
    # 先以小界限確認質數冪的乘積等於第 5 章第 38 頁的最小公倍數。
    for bound in (2, 3, 4, 8, 13, 25, 49, 1021, 5000, 5041, 6000):
        assert math.prod(prime_powers(bound)) == math.lcm(*range(1, bound + 1))
    for n, bound, expected in [(299, 4, 13), (1241143, 13, 547), (299, 2, 1), (299, 11, 299)]:
        factor, _, _ = measure(n, bound, LIMIT)
        assert factor == pollard_step(n, bound) == expected
    print("通過最小公倍數、課堂例題及兩種未取得因數的情形")


def verify_csv() -> None:
    rows = saved_rows(DATA, LIMIT)
    assert rows and (len(rows) == len(LEVELS) or rows[-1]["status"] == "timeout")
    moduli = set()
    for row in rows:
        key, factors = lab_key(int(row["level"]))
        bound = int(row["bound"])
        assert key.n.bit_length() == 1024 and key.n not in moduli
        moduli.add(key.n)
        assert math.prod(factors) == key.p - 1
        assert len(factors) == len(set(factors)) and max(factors) == bound
        assert all(f < 1000 or f == bound for f in factors)
        assert all(all(f % i for i in range(2, math.isqrt(f) + 1)) for f in factors)
        if row["status"] == "timeout":
            print(f"B = {bound:,} 已達時間上限")
            continue

        # 驗算時已知 p、q，可用費馬小定理把指數分別對 p−1 和 q−1 取餘數。
        # 主實驗只知道 n，不能採用這種驗算方式。
        mod_p = mod_q = 1
        count = 0
        for count, power in enumerate(prime_powers(bound), 1):
            mod_p = mod_p * power % (key.p - 1)
            mod_q = mod_q * power % (key.q - 1)
        assert count == int(row["prime_count"])
        assert mod_p == 0
        expected = "n" if pow(2, mod_q, key.q) == 1 else "p"
        assert row["gcd_result"] == expected
        print(f"通過 B = {bound:,} 的金鑰、質數冪個數與分解結果檢查")


if __name__ == "__main__":
    verify_examples()
    verify_csv()
