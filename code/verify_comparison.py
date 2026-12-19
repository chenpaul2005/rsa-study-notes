"""檢查圖 8 的輸入、結果與續跑。較大的試除法不重測。"""

import math
from pathlib import Path
from tempfile import TemporaryDirectory

from comparison import BOUND, CSV, METHODS, SIZES, TRIAL_MAX, examples, read_rows, run, target
from trial_division import trial_division
from verify_step3 import verify_examples


def verify() -> None:
    verify_examples()
    assert trial_division(221)[0] == 13
    rows = read_rows()
    exponent = math.lcm(*range(1, BOUND + 1))
    for bits in SIZES:
        group = [r for r in rows if int(r["bits"]) == bits]
        expected = [*METHODS, "trial"] if bits <= TRIAL_MAX else list(METHODS)
        assert [r["method"] for r in group] == expected
        key = target(bits)
        assert {int(r["n"]) for r in group} == {key.n}
        assert key.e == 3 and math.gcd(key.e, (key.p - 1) * (key.q - 1)) == 1
        assert exponent % (key.p - 1) == 0 and pow(2, exponent, key.q) != 1
        assert math.gcd(pow(2, exponent, key.n) - 1, key.n) == key.p
        tasks = examples(key)
        for name, (op, answer) in tasks.items():
            assert op() == answer
            if name == "root":
                assert answer**3 < key.n <= (answer + 1) ** 3
            elif name == "broadcast":
                assert answer.bit_length() == bits - 1 and answer**3 > key.n
            else:
                assert answer == key.p and key.n // answer == key.q
        if bits <= 48:
            assert trial_division(key.n)[0] == min(key.p, key.q)
        print(f"{bits} 位元：模數相同，四組條件與結果均正確")

    with TemporaryDirectory() as folder:
        path = Path(folder) / "test.csv"
        original = CSV.read_bytes()
        path.write_bytes(original)
        run(path)
        assert path.read_bytes() == original
        lines = original.splitlines(keepends=True)
        path.write_bytes(b"".join(lines[:3]))
        assert read_rows(path) == rows[:2]
        path.write_bytes(lines[0] + lines[1] + lines[3])
        try:
            read_rows(path)
        except ValueError:
            pass
        else:
            raise AssertionError("應拒絕中途缺列的紀錄")
    print(f"{len(rows)} 筆資料通過檢查，重新啟動未改寫既有紀錄")


if __name__ == "__main__":
    verify()
