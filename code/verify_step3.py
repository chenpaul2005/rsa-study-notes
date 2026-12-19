"""重現第 5 章例題，並檢查圖 2 與表 1 的實測紀錄。"""

import csv

import rsa
from broadcast import combine
from small_message import DATA, REPEATS, TEXT, cube_root, exact_root


def verify_examples() -> None:
    # 第 30 頁：明文 4 的立方小於 253。
    ciphertext = rsa.encrypt(4, 253, 3)
    assert ciphertext == 64 and exact_root(ciphertext) == 4

    # 第 32 頁：三份密文都經過取餘數，合併後才得到原本的立方。
    moduli = [55, 391, 1189]
    pairs = [(n, rsa.encrypt(42, n, 3)) for n in moduli]
    assert [c for _, c in pairs] == [3, 189, 370]
    assert combine(pairs) == 74088 and exact_root(combine(pairs)) == 42
    print("通過課堂例題：64 → 4，(3, 189, 370) → 74088 → 42")

    # 對較小的明文，兩個模數的乘積就可能大於明文的立方。
    smaller = [(n, rsa.encrypt(7, n, 3)) for n in moduli[:2]]
    assert exact_root(combine(smaller[:1])) != 7
    assert exact_root(combine(smaller)) == 7
    try:
        combine([(55, 3), (65, 1)])
    except ValueError:
        pass
    else:
        raise AssertionError("模數不互質時應停止計算")

    assert exact_root(0) == 0 and exact_root(1) == 1
    for m in (2, 42, 2**682 + 1, 2**2046 + 1):
        assert cube_root(m**3 - 1) == m - 1
        assert exact_root(m**3) == m
        assert exact_root(m**3 - 1) is None and exact_root(m**3 + 1) is None
    print("通過整數立方根、兩份密文已足夠與模數不互質的測試")


def verify_data() -> None:
    with (DATA / "small_message.csv").open(encoding="utf-8", newline="") as file:
        small = list(csv.DictReader(file))
    with (DATA / "broadcast.csv").open(encoding="utf-8", newline="") as file:
        broadcast = list(csv.DictReader(file))

    for row in small + broadcast:
        assert int(row["modulus_bits"]) == 2048
        assert int(row["repeats"]) == REPEATS and int(row["median_cpu_ns"]) > 0

    # 2048 位元的模數落在 2^2047 與 2^2048 之間，分界兩側的整數皆為 683 位元。
    expected = {("text", rsa.text_to_int(TEXT).bit_length()): 1, ("last", 683): 1, ("next", 683): 0}
    for bits in range(678, 689):
        expected["min", bits] = int(bits <= 683)
        expected["max", bits] = int(bits <= 682)
    assert len(small) == len(expected)
    for row in small:
        result = expected.pop((row["sample"], int(row["message_bits"])))
        assert int(row["recovered"]) == int(row["cube_below_n"]) == result

    assert [r["recipients"] for r in broadcast] == ["A", "B", "C", "AB", "AC", "BC", "ABC"]
    for row in broadcast:
        assert int(row["message_bits"]) == 2047
        success = int(row["recipients"] == "ABC")
        assert int(row["recovered"]) == int(row["cube_below_product"]) == success
        assert (int(row["cube_bits"]) < int(row["product_bits"])) == bool(success)
    print(f"通過圖 2 的 {len(small)} 筆與表 1 的 {len(broadcast)} 筆紀錄檢查")


if __name__ == "__main__":
    verify_examples()
    verify_data()
