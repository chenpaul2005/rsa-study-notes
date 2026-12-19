"""附錄的固定算例與隨機編碼對照。只使用本機臨時產生的教學金鑰。"""

import csv
from fractions import Fraction
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.asymmetric import rsa as library_rsa

import rsa

CSV = Path(__file__).resolve().parents[1] / "data" / "encoding.csv"
MESSAGE = b"000004"
REPEATS = 20
FIELDS = ["encoding", "bits", "e", "repeats", "distinct_ciphertexts", "correct_decryptions"]


def verify_small_d() -> None:
    # 第 5 章第 33 頁的充分條件。從已知的兩個小質數核對手算結果。
    key = rsa.make_keypair(107, 101, 7067)
    phi = (key.p - 1) * (key.q - 1)
    assert key.q < key.p < 2 * key.q
    assert 1 < key.e < phi and key.d == 3 and (3 * key.d) ** 4 < key.n
    assert key.n == 10807 and phi == 10600 and key.e * key.d - 1 == 2 * phi
    a, b = key.e, key.n
    for digit in (0, 1, 1, 1, 8):
        quotient, remainder = divmod(a, b)
        assert quotient == digit
        a, b = b, remainder
    assert 1 / (1 + 1 / (1 + Fraction(1, 1))) == Fraction(2, 3)
    assert key.n - phi + 1 == 208 and 208**2 - 4 * key.n == 36
    assert rsa.decrypt(rsa.encrypt(26, key.n, key.e), key.n, key.d) == 26
    print("附錄甲：連分數、私鑰指數、兩個質數及解密結果均相符")


def encoding_control() -> list[list]:
    # 同一把公鑰、同一串六個字元，僅改變編碼。整串轉換，以保留開頭的 0。
    private = library_rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = private.public_key()
    numbers = public.public_numbers()
    d = private.private_numbers().d
    message = int.from_bytes(MESSAGE, "big")
    oaep = padding.OAEP(
        mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None
    )
    direct = [rsa.encrypt(message, numbers.n, numbers.e) for _ in range(REPEATS)]
    encoded = [public.encrypt(MESSAGE, oaep) for _ in range(REPEATS)]
    plain_ok = sum(pow(c, d, numbers.n) == message for c in direct)
    oaep_ok = sum(private.decrypt(c, oaep) == MESSAGE for c in encoded)
    assert plain_ok == oaep_ok == REPEATS
    assert len(set(direct)) == 1 and len(set(encoded)) > 1
    # 只保留筆數，不儲存臨時金鑰、密文或隨機種子。
    return [
        ["textbook", public.key_size, numbers.e, REPEATS, len(set(direct)), plain_ok],
        ["OAEP-SHA256", public.key_size, numbers.e, REPEATS, len(set(encoded)), oaep_ok],
    ]


def main() -> None:
    verify_small_d()
    rows = encoding_control()
    for row in rows:
        print(f"{row[0]}：共 {row[4]} 種密文，正確解密 {row[5]} 次")
    if CSV.exists():
        with CSV.open(encoding="utf-8", newline="") as file:
            recorded = list(csv.reader(file))
        assert recorded == [FIELDS, *[list(map(str, row)) for row in rows]]
        print("重新實驗的統計與既有紀錄一致，保留原檔")
    else:
        with CSV.open("x", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(FIELDS)
            writer.writerows(rows)


if __name__ == "__main__":
    main()
