"""用產生時的質數與圖 1 的資料核對圖 7，不重跑長時間的分解。"""

import csv
import random
import signal
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import sympy

import rsa
from laptop import CSV, RESULTS, SIZES, measure, read_rows, run


def verify_timeout() -> None:
    # 模擬逾時後，函式庫花超過一個檢查週期才釋放資源的情形。
    def slow_cleanup(_n: int) -> None:
        try:
            while True:
                pass
        finally:
            time.sleep(0.12)

    handler = signal.getsignal(signal.SIGALRM)
    with patch("laptop.sympy.factorint", slow_cleanup):
        result = measure(32, 0.08)
    assert result[5:] == ["timeout", "", ""] and float(result[3]) >= 0.08
    assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
    assert signal.getsignal(signal.SIGALRM) == handler
    print("通過逾時後延遲清理的檢查")


def verify() -> None:
    verify_timeout()
    assert sympy.factorint(221) == {13: 1, 17: 1}
    assert sympy.factorint(49) == {7: 2}
    rows = read_rows()
    assert rows and (rows[-1]["status"] == "timeout" or len(rows) == len(SIZES))
    with RESULTS.open(encoding="utf-8", newline="") as file:
        baseline = {int(r["bits"]): r for r in csv.DictReader(file)}
    seen = set()
    for row in rows:
        bits = int(row["bits"])
        key = rsa.generate_keypair(bits, rng=random.Random(2026 + bits))
        assert int(row["n"]) == key.p * key.q == key.n
        assert key.p != key.q and sympy.isprime(key.p) and sympy.isprime(key.q)
        if bits in baseline:
            assert row["n"] == baseline[bits]["n"]
            seen.add(bits)
        if row["status"] == "ok":
            assert [int(row["factor"]), int(row["cofactor"])] == sorted((key.p, key.q))
        else:
            assert row["factor"] == row["cofactor"] == ""
    assert seen == set(baseline)
    print(f"通過 {len(rows)} 筆紀錄，其中 {len(seen)} 筆模數與圖 1 相同")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "copy.csv"
        content = CSV.read_bytes()
        path.write_bytes(content)
        run(path)
        assert path.read_bytes() == content
        path.write_bytes(content + content.splitlines(keepends=True)[1])
        try:
            read_rows(path)
        except ValueError:
            pass
        else:
            raise AssertionError("結束後不應接受多餘的資料")
    print("通過續跑與多餘資料檢查")


if __name__ == "__main__":
    verify()
