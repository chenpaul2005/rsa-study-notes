"""檢查 rsa.py：重現課堂例題，並測試真實長度的金鑰。

執行方式：python3 verify_rsa.py
任何一項不符合就會停在該項並顯示錯誤。
"""

import random
import time

import rsa


def check(description: str, actual: object, expected: object) -> None:
    """比對計算結果與預期值，並印出一行結果。"""
    if actual != expected:
        raise AssertionError(f"{description}：得到 {actual}，預期 {expected}")
    print(f"  通過  {description} = {actual}")


def verify_class_example() -> None:
    """課堂例題：p = 11、q = 23、e = 3（投影片第 20–22 頁）。"""
    print("課堂例題 p=11, q=23, e=3")
    key = rsa.make_keypair(11, 23, 3)
    check("n", key.n, 253)
    check("d", key.d, 147)

    ciphertext = rsa.encrypt(26, key.n, key.e)
    check("26 加密", ciphertext, 119)
    check("119 解密", rsa.decrypt(ciphertext, key.n, key.d), 26)

    # 反覆平方表：119^(2^j) mod 253，j = 0..7。
    squares = [rsa.mod_pow(119, 2**j, 253) for j in range(8)]
    check("反覆平方表", squares, [119, 246, 49, 124, 196, 213, 82, 146])

    # 與 n 不互質的明文也能正確還原（投影片第 21 頁）。
    check("11 加密", rsa.encrypt(11, key.n, key.e), 66)
    check("66 解密", rsa.decrypt(66, key.n, key.d), 11)


def verify_other_examples() -> None:
    """投影片第 24 頁，以及作業 3 第 4–6 題。"""
    print("課堂例題 p=11, q=17, e=7")
    key = rsa.make_keypair(11, 17, 7)
    check("n", key.n, 187)
    check("d", key.d, 23)
    check("42 加密", rsa.encrypt(42, key.n, key.e), 15)
    check("15 解密", rsa.decrypt(15, key.n, key.d), 42)

    print("作業 3：p=5, q=11, e=3")
    key = rsa.make_keypair(5, 11, 3)
    check("n", key.n, 55)
    check("d", key.d, 27)
    check("7 加密", rsa.encrypt(7, key.n, key.e), 13)
    check("13 解密", rsa.decrypt(13, key.n, key.d), 7)


def verify_building_blocks() -> None:
    """自己寫的模冪、模反元素、質數測試，分別與可信的結果比對。"""
    print("基本函式")
    rng = random.Random(2026)

    for _ in range(2000):
        modulus = rng.getrandbits(512) + 2
        base = rng.getrandbits(512)
        exponent = rng.getrandbits(512)
        if rsa.mod_pow(base, exponent, modulus) != pow(base, exponent, modulus):
            raise AssertionError("mod_pow 與內建 pow 的結果不同")
    print("  通過  mod_pow 與內建 pow 比對 2000 組 512 位元的隨機輸入")

    check("擴展歐幾里得 (123, 321)", rsa.extended_gcd(123, 321), (3, 47, -18))
    check("11 在模 26 下的反元素", rsa.mod_inverse(11, 26), 19)
    check("7 在模 20 下的反元素", rsa.mod_inverse(7, 20), 3)

    # 與試除法比對 20000 以內的所有整數。
    def is_prime_by_trial(n: int) -> bool:
        return n >= 2 and all(n % f for f in range(2, int(n**0.5) + 1))

    for n in range(20000):
        if rsa.is_probable_prime(n) != is_prime_by_trial(n):
            raise AssertionError(f"質數測試在 {n} 判斷錯誤")
    print("  通過  質數測試與試除法比對 0 到 19999")

    # 卡麥克爾數會騙過費馬測試，但不該騙過 Miller–Rabin。
    for carmichael in (561, 41041, 825265, 321197185):
        check(f"卡麥克爾數 {carmichael} 判為合數", rsa.is_probable_prime(carmichael), False)

    check("2^127 - 1 是質數", rsa.is_probable_prime(2**127 - 1), True)
    check("2^128 + 1 是合數", rsa.is_probable_prime(2**128 + 1), False)


def verify_real_keys() -> None:
    """產生真實長度的金鑰，確認加解密可以還原，並記錄所需時間。"""
    print("真實長度的金鑰")
    message = rsa.text_to_int("誤用 RSA 的代價")
    for bits in (512, 1024, 2048):
        start = time.perf_counter()
        key = rsa.generate_keypair(bits)
        keygen_seconds = time.perf_counter() - start

        if key.n.bit_length() != bits:
            raise AssertionError(f"n 應為 {bits} 位元，實際為 {key.n.bit_length()}")
        if key.e * key.d % ((key.p - 1) * (key.q - 1)) != 1:
            raise AssertionError("e*d 在模 phi(n) 下不等於 1")

        start = time.perf_counter()
        ciphertext = rsa.encrypt(message, key.n, key.e)
        encrypt_seconds = time.perf_counter() - start

        start = time.perf_counter()
        recovered = rsa.decrypt(ciphertext, key.n, key.d)
        decrypt_seconds = time.perf_counter() - start

        if rsa.int_to_text(recovered) != "誤用 RSA 的代價":
            raise AssertionError(f"{bits} 位元金鑰解密後與原文不同")
        print(
            f"  通過  {bits} 位元：產生金鑰 {keygen_seconds:.2f} 秒，"
            f"加密 {encrypt_seconds * 1000:.2f} 毫秒，解密 {decrypt_seconds * 1000:.1f} 毫秒"
        )


def main() -> None:
    verify_class_example()
    verify_other_examples()
    verify_building_blocks()
    verify_real_keys()
    print("全部通過")


if __name__ == "__main__":
    main()
