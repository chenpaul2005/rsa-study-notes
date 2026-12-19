"""RSA 本體：金鑰產生、加密、解密。

對應課堂第 5 章（cryptography_ch5.pdf 第 16–22 頁）。
只使用 Python 標準函式庫。模冪與模反元素都自己實作，
用來對照課堂的反覆平方法與擴展歐幾里得演算法。
僅供教學與驗算使用，請勿用這份程式處理機密資料。
"""

import random
from dataclasses import dataclass

# 產生金鑰時預設使用作業系統提供的亂數來源。
SYSTEM_RNG = random.SystemRandom()

# Miller–Rabin 測試前，先用這些小質數快速排除大部分合數。
SMALL_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47)


@dataclass(frozen=True)
class KeyPair:
    """一組 RSA 金鑰。公開的是 (n, e)，其餘都必須保密。"""

    n: int
    e: int
    d: int
    p: int
    q: int


def mod_pow(base: int, exponent: int, modulus: int) -> int:
    """用反覆平方法計算 base^exponent mod modulus。

    把指數寫成二進位，從最低位元開始看：
    位元是 1 就把目前的平方項乘進答案，然後把平方項再平方一次。
    每一步都先取餘數，所以中間的數字不會超過 modulus 的平方。
    """
    result = 1
    square = base % modulus
    while exponent > 0:
        if exponent % 2 == 1:
            result = result * square % modulus
        square = square * square % modulus
        exponent //= 2
    return result


def extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    """擴展歐幾里得演算法：回傳 (g, x, y)，滿足 a*x + b*y = g = gcd(a, b)。"""
    old_r, r = a, b
    old_x, x = 1, 0
    old_y, y = 0, 1
    while r != 0:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_x, x = x, old_x - quotient * x
        old_y, y = y, old_y - quotient * y
    return old_r, old_x, old_y


def mod_inverse(a: int, modulus: int) -> int:
    """求 a 在模 modulus 下的乘法反元素；不存在時丟出 ValueError。"""
    g, x, _ = extended_gcd(a, modulus)
    if g != 1:
        raise ValueError(f"{a} 與 {modulus} 不互質，沒有反元素")
    return x % modulus


def is_probable_prime(n: int, rounds: int = 20, rng: random.Random = SYSTEM_RNG) -> bool:
    """Miller–Rabin 質數測試。

    這不是課堂內容，只用來產生大質數。
    回傳 False 表示 n 一定是合數；回傳 True 表示 n 極可能是質數，
    誤判的機率不超過 4^(-rounds)。
    """
    if n < 2:
        return False
    for small in SMALL_PRIMES:
        if n % small == 0:
            return n == small

    # 把 n - 1 寫成 2^s * odd，其中 odd 是奇數。
    odd = n - 1
    s = 0
    while odd % 2 == 0:
        odd //= 2
        s += 1

    for _ in range(rounds):
        a = rng.randrange(2, n - 1)
        x = mod_pow(a, odd, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def random_prime(bits: int, rng: random.Random = SYSTEM_RNG) -> int:
    """隨機產生一個恰好 bits 位元的質數。"""
    while True:
        # 最高位元設為 1 以確保長度，最低位元設為 1 以確保是奇數。
        candidate = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if is_probable_prime(candidate, rng=rng):
            return candidate


def make_keypair(p: int, q: int, e: int) -> KeyPair:
    """由指定的質數 p、q 與公開指數 e 組成金鑰（課堂第 16 頁的步驟）。"""
    if p == q:
        raise ValueError("p 與 q 必須相異")
    n = p * q
    phi = (p - 1) * (q - 1)
    d = mod_inverse(e, phi)
    return KeyPair(n=n, e=e, d=d, p=p, q=q)


def generate_keypair(bits: int, e: int = 65537, rng: random.Random = SYSTEM_RNG) -> KeyPair:
    """隨機產生一組 n 恰好為 bits 位元的 RSA 金鑰。"""
    while True:
        p = random_prime(bits // 2, rng)
        q = random_prime(bits - bits // 2, rng)
        if p == q:
            continue
        phi = (p - 1) * (q - 1)
        if (p * q).bit_length() != bits:
            continue
        if extended_gcd(e, phi)[0] != 1:
            continue
        return make_keypair(p, q, e)


def encrypt(message: int, n: int, e: int) -> int:
    """加密：c = m^e mod n。這是沒有填補的「教科書 RSA」。"""
    if not 0 <= message < n:
        raise ValueError("明文必須介於 0 與 n - 1 之間")
    return mod_pow(message, e, n)


def decrypt(ciphertext: int, n: int, d: int) -> int:
    """解密：m = c^d mod n。"""
    return mod_pow(ciphertext, d, n)


def text_to_int(text: str) -> int:
    """把文字（UTF-8）轉成一個整數，作為 RSA 的明文。"""
    return int.from_bytes(text.encode("utf-8"), "big")


def int_to_text(number: int) -> str:
    """把整數轉回文字，是 text_to_int 的反向操作。"""
    length = (number.bit_length() + 7) // 8
    return number.to_bytes(length, "big").decode("utf-8")
