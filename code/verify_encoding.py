"""對照同一筆已知訊息的加密與解密結果。

沿用報告編碼實驗的函式，每次另產生臨時金鑰，只將統計數字印至終端機。
"""

import csv
import sys

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.asymmetric import rsa as library_rsa

import rsa

MESSAGE = b"000004"
REPEATS = 20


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
    rows = encoding_control()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        ["encoding", "bits", "e", "repeats", "distinct_ciphertexts", "correct_decryptions"]
    )
    writer.writerows(rows)


if __name__ == "__main__":
    main()
