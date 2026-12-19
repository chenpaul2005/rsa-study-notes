"""第 5 章第 31–32 頁：三位收件者用不同的實驗金鑰加密同一個整數。"""

import csv
import random
import time
from itertools import combinations
from math import gcd, prod
from statistics import median

import rsa
from small_message import DATA, REPEATS, exact_root, lab_modulus


def combine(pairs: list[tuple[int, int]]) -> int:
    """用中國剩餘定理合併各組（模數，餘數），求出介於 0 與 N-1 之間的解。"""
    if len(pairs) == 1:
        return pairs[0][1]
    product = prod(n for n, _ in pairs)
    total = 0
    for n, remainder in pairs:
        # 乘上反元素後，係數除以自己的模數餘 1，除以其他模數都餘 0。
        part = product // n
        total += remainder * part * rsa.mod_inverse(part, n)
    return total % product


def main() -> None:
    moduli = [lab_modulus(i) for i in range(3)]
    if any(gcd(a, b) != 1 for a, b in combinations(moduli, 2)):
        raise ValueError("三個模數必須兩兩互質")

    # 固定一個 2047 位元的明文，讓它小於每個模數，但立方大於任兩個模數的乘積。
    message = (1 << 2046) | random.Random(42).getrandbits(2046)
    pairs = [(n, rsa.encrypt(message, n, 3)) for n in moduli]
    DATA.mkdir(exist_ok=True)
    with (DATA / "broadcast.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "recipients",
                "modulus_bits",
                "message_bits",
                "cube_bits",
                "product_bits",
                "cube_below_product",
                "recovered",
                "repeats",
                "median_cpu_ns",
            ]
        )
        for count in (1, 2, 3):
            for group in combinations(range(3), count):
                names = "".join("ABC"[i] for i in group)
                selected = [pairs[i] for i in group]
                product = prod(n for n, _ in selected)
                times = []
                for _ in range(REPEATS):
                    start = time.process_time_ns()
                    combined = combine(selected)
                    recovered = exact_root(combined)
                    times.append(time.process_time_ns() - start)

                success = recovered == message
                below = message**3 < product
                if combined != message**3 % product or success != below:
                    raise AssertionError(f"收件者 {names} 的同餘式或還原結果有誤")
                writer.writerow(
                    [
                        names,
                        moduli[0].bit_length(),
                        message.bit_length(),
                        (message**3).bit_length(),
                        product.bit_length(),
                        int(below),
                        int(success),
                        REPEATS,
                        median(times),
                    ]
                )
                print(f"{names}：{'成功' if success else '未能'}還原明文")


if __name__ == "__main__":
    main()
