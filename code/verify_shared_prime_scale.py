"""檢查圖 4 的例題、金鑰編號與 CSV，不重跑大規模的計時實驗。"""

import math
from collections import Counter

from shared_prime import make_lab_keys
from shared_prime_scale import (
    BITS,
    DATA,
    LIMIT,
    SIZES,
    WIDTH,
    batch,
    draw_seeds,
    pairwise,
    read_rows,
)


def verify_examples() -> None:
    # 第 1 章第 23 頁的例題，再測只有一把、沒有重複及同一質數出現三次的情況。
    assert math.gcd(100, 35) == 5
    for numbers, expected in [
        ([15], set()),
        ([15, 77, 221], set()),
        ([15, 21, 33, 221, 437], {0, 1, 2}),
        ([15, 21, 33, 221, 323], {0, 1, 2, 3, 4}),
    ]:
        assert pairwise(numbers, math.inf) == batch(numbers, math.inf) == expected
    print("通過課堂例題、奇數個節點及不同共用情形的檢查")

    # 取第一批金鑰，以原本的質數直接核對兩種方法找到的所有編號。
    seeds = draw_seeds(SIZES[0])
    keys = make_lab_keys(seeds, WIDTH, prime_bits=BITS // 2)
    counts = Counter(key.p for key in keys)
    expected = {i for i, key in enumerate(keys) if counts[key.p] > 1}
    moduli = [key.n for key in keys]
    assert pairwise(moduli, math.inf) == batch(moduli, math.inf) == expected
    assert len(expected) == 12
    print("第一批兩種方法找到的 12 把金鑰編號完全相同")


def verify_csv() -> None:
    rows = read_rows(DATA, SIZES, LIMIT)
    assert rows and (len(rows) == 2 * len(SIZES) or rows[-1]["status"] == "timeout")
    seeds = draw_seeds(max(SIZES))
    for row in rows:
        if row["status"] == "timeout":
            print("最後一筆逾時，無分解結果")
            continue
        size = int(row["keys"])
        # 從總數扣除只出現一次的種子，獨立核對受影響的金鑰數。
        singletons = sum(value == 1 for value in Counter(seeds[:size]).values())
        assert int(row["affected_keys"]) == size - singletons
        calls = size * (size - 1) // 2 if row["method"] == "pairwise" else size
        assert int(row["gcd_calls"]) == calls
        print(f"{size:,} 把，{row['method']}：{calls:,} 次 GCD，{size - singletons:,} 把共用質數")


if __name__ == "__main__":
    verify_examples()
    verify_csv()
