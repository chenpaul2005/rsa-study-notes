"""第 5 章第 30 頁：教科書 RSA 的小明文實驗，只用本機產生的實驗金鑰。"""

import csv
import random
import time
from pathlib import Path
from statistics import median
from typing import Optional

import rsa

DATA = Path(__file__).resolve().parents[1] / "data"
TEXT = "這是一則沒有填補的短訊息。"
REPEATS = 21


def lab_modulus(index: int) -> int:
    """固定亂數種子以便重現實驗，兩項實驗共用第一個模數。"""
    return rsa.generate_keypair(2048, e=3, rng=random.Random(2026 + index)).n


def cube_root(value: int) -> int:
    """用二分搜尋找出立方不超過 value 的最大整數，避免浮點數的誤差。"""
    if value < 0:
        raise ValueError("本實驗只使用非負整數")
    low = 0
    high = 1 << ((value.bit_length() + 2) // 3)
    while high - low > 1:
        mid = (low + high) // 2
        if mid**3 <= value:
            low = mid
        else:
            high = mid
    return low


def exact_root(value: int) -> Optional[int]:
    """只有完全立方數才能用這個方法還原明文。"""
    root = cube_root(value)
    return root if root**3 == value else None


def main() -> None:
    n = lab_modulus(0)
    # 取模後數值不變的條件是 m³ < n。用相鄰的兩個整數檢查分界。
    last = cube_root(n - 1)
    cases = [("text", rsa.text_to_int(TEXT)), ("last", last), ("next", last + 1)]
    for bits in range(last.bit_length() - 5, last.bit_length() + 6):
        cases.append(("min", 1 << (bits - 1)))
        cases.append(("max", (1 << bits) - 1))

    DATA.mkdir(exist_ok=True)
    with (DATA / "small_message.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "sample",
                "modulus_bits",
                "message_bits",
                "cube_below_n",
                "recovered",
                "repeats",
                "median_cpu_ns",
            ]
        )
        for sample, message in cases:
            ciphertext = rsa.encrypt(message, n, 3)
            times = []
            for _ in range(REPEATS):
                start = time.process_time_ns()
                recovered = exact_root(ciphertext)
                times.append(time.process_time_ns() - start)

            success = recovered == message
            if success != (message**3 < n):
                raise AssertionError(f"{sample} 的還原結果與條件不符")
            if sample == "text":
                if recovered is None or rsa.int_to_text(recovered) != TEXT:
                    raise AssertionError("中文明文未正確還原")
                print(f"還原明文：{rsa.int_to_text(recovered)}")
            writer.writerow(
                [
                    sample,
                    n.bit_length(),
                    message.bit_length(),
                    int(message**3 < n),
                    int(success),
                    REPEATS,
                    median(times),
                ]
            )
    print(f"完成 {len(cases)} 筆測試，最大可還原明文為 {last.bit_length()} 位元。")


if __name__ == "__main__":
    main()
