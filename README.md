# RSA 攻擊實驗：程式、紀錄與互動導讀

本頁收錄密碼學期末報告〈誤用 RSA 的代價：以程式實作常見的 RSA 攻擊〉的全文，以及報告使用的全部程式：課堂例題驗算、八組攻擊與計量實驗、編碼對照，還有實測紀錄（`data/`）、圖表（`figures/`）與表格原始檔（`tables/`）。教師可直接下載執行：先以驗算程式核對 `data/` 中的每一筆紀錄，不必重新計時；要重新量測時，各實驗程式會略過已保存的資料點繼續。

## 目錄結構

- `期末報告.md`　報告全文（Markdown）
- `密碼學期末報告_誤用RSA的代價.pdf`　繳交至 TronClass 的報告 PDF（由 `期末報告.md` 轉製）
- `code/`　實驗、驗算與繪圖程式（Python）
- `data/`　十一份實測紀錄（CSV），報告表格與圖形的來源
- `figures/`　報告的八張圖（PNG，可由 `code/` 的繪圖程式自 `data/` 重建）
- `tables/`　報告的三張主要表格（Markdown，可由 `code/render_*.py` 自 `data/` 重建）
- `RSA互動導讀.html`　可離線閱讀的互動導讀（閱讀不需安裝 Python）
- `README.md`　本頁

各程式以自身位置（`code/` 的上兩層）尋找 `data/` 與 `figures/`，因此可在任何目錄執行；複製時請保留 `code/`、`data/`、`figures/` 三層結構。

## 驗算課堂例題與編碼對照

[下載程式與互動導讀（ZIP）](https://github.com/chenpaul2005/rsa-study-notes/archive/refs/heads/main.zip)，解壓縮後用瀏覽器開啟 [RSA互動導讀.html](./RSA互動導讀.html)。

| 想核對的內容 | 導讀位置 | 可直接觀察的結果 |
| --- | --- | --- |
| 講義第 5 章的兩筆例題 | 第 01 節 | 切換明文，對照 `26 → 119 → 26` 與 `11 → 66 → 11` |
| 程式檢查了哪些數值 | 第 04 節 | 展開各題，對照預期密文、反覆平方表與解密結果 |
| 重複加密與解密的紀錄 | 第 07 節 | 分別計算相異密文數與正確解密次數 |

第 07 節保留原實驗每組 20 次的統計。按下示範按鈕，瀏覽器會透過 Web Crypto 產生一組臨時金鑰，另做兩次 RSAES-OAEP 加解密。這兩次不計入原紀錄。若瀏覽器限制本機檔案使用 Web Crypto，仍可閱讀原有統計。

在解壓縮後的資料夾開啟終端機，執行下列指令。

```sh
python3 code/verify_rsa.py
```

- [rsa.py](./code/rsa.py) 實作課堂所用的模冪、反元素、金鑰產生與加解密。
- [verify_rsa.py](./code/verify_rsa.py) 先逐筆核對講義例題，再比較自寫模冪與 Python 內建的 `pow`，最後用新產生的金鑰檢查文字能否完整還原。

這部分僅使用 Python 標準函式庫，已用 Python 3.9.6 測試。若有一項不符，程式會停在該項；所有項目通過後，最後一行會顯示「全部通過」。每次執行都會重新產生測試用金鑰，所需時間會隨執行環境與輸入而變動。

[verify_encoding.py](./code/verify_encoding.py) 沿用原實驗的編碼對照函式，獨立執行後直接印出統計。這部分另需 `cryptography` 套件；原始紀錄及本次核對均使用 49.0.0 版。

```sh
python3 code/verify_encoding.py
```

| 加密方式 | 加密次數 | 原紀錄中的相異密文數 | 正確解密次數 |
| --- | ---: | ---: | ---: |
| 直接計算模冪 | 20 | 1 | 20 |
| RSAES-OAEP（SHA-256） | 20 | 20 | 20 |

程式每次都產生新的臨時金鑰，兩組共用該組金鑰及六個字元 `000004`。輸出最後兩欄分別是相異密文數和正確解密次數。程式不寫入檔案，也不會顯示金鑰。

## 攻擊與計量實驗

下表依報告章節列出實驗程式、驗算程式與對應圖表。驗算程式讀取 `data/` 已保存的實測紀錄，核對數值、時間與結構；多數在數分鐘內完成，少數會重算若干項目，可能費時數分鐘。繪圖程式由 `data/` 重建 `figures/`。

| 報告位置 | 實驗程式 | 驗算程式 | 圖表程式 | 另需套件 |
| --- | --- | --- | --- | --- |
| §2　RSA 基礎 | [rsa.py](./code/rsa.py) | [verify_rsa.py](./code/verify_rsa.py) | — | 標準函式庫 |
| §3、圖 1 | [trial_division.py](./code/trial_division.py) | [verify_trial_division.py](./code/verify_trial_division.py) | [plot_trial_division.py](./code/plot_trial_division.py) | matplotlib |
| §4–5、圖 2、表 1 | [small_message.py](./code/small_message.py)、[broadcast.py](./code/broadcast.py) | [verify_step3.py](./code/verify_step3.py) | [render_step3.py](./code/render_step3.py) | matplotlib |
| §6.1、圖 3 | [shared_prime.py](./code/shared_prime.py) | [verify_shared_prime.py](./code/verify_shared_prime.py) | [plot_shared_prime.py](./code/plot_shared_prime.py) | matplotlib |
| §6.2、圖 4 | [shared_prime_scale.py](./code/shared_prime_scale.py) | [verify_shared_prime_scale.py](./code/verify_shared_prime_scale.py) | [plot_shared_prime_scale.py](./code/plot_shared_prime_scale.py) | matplotlib |
| §7.1–7.2、圖 5、表 2 | [pollard_p1.py](./code/pollard_p1.py) | [verify_pollard_p1.py](./code/verify_pollard_p1.py) | [render_step5.py](./code/render_step5.py) | matplotlib |
| §7.3、圖 6 | [pollard_difficulty.py](./code/pollard_difficulty.py) | [verify_pollard_difficulty.py](./code/verify_pollard_difficulty.py) | [plot_pollard_difficulty.py](./code/plot_pollard_difficulty.py) | matplotlib |
| §8、圖 7 | [laptop.py](./code/laptop.py) | [verify_laptop.py](./code/verify_laptop.py) | [plot_laptop.py](./code/plot_laptop.py) | sympy、matplotlib |
| §9、圖 8、表 3 | [comparison.py](./code/comparison.py) | [verify_comparison.py](./code/verify_comparison.py) | [render_step8.py](./code/render_step8.py) | matplotlib |
| 附錄乙 | [appendices.py](./code/appendices.py) | 同一程式執行後以印出的統計核對 | — | cryptography |

除另需套件外僅使用標準函式庫。報告錄製環境為 Apple M4 Max、Python 3.14.6、Matplotlib 3.11.0、SymPy 1.14.0、gmpy2 2.2.2 與 cryptography 49.0.0；其中 gmpy2 未由本Repository任何程式匯入。

## 重新量測（選作，耗時）

實驗程式會附加寫入 `data/*.csv`；長時間實驗略過已保存的資料點。要保留原紀錄時，先複製整個資料夾再於副本重測。原環境的參考時間：

- `trial_division.py`：72 位元一筆約 27 分鐘；80 位元一筆在上限一小時逾時。
- `shared_prime_scale.py`：十萬把金鑰兩兩比較約 31 分鐘。
- `pollard_difficulty.py`：最大界限一筆約 22 分鐘；全系列約 30 分鐘。
- `laptop.py`：208 位元一筆約 4.6 分鐘；224 位元一筆逾時（需 sympy）。
- `comparison.py`：五種方法各 21 批。

## AI 使用說明

Claude Code 協助撰寫課堂例題的 Python 程式與驗算項目。OpenAI Codex（Astra）撰寫實驗、驗算與繪圖程式、編碼對照程式，製作互動導讀、整理公開檔案、撰寫本頁並執行測試。報告另列出各項工作的分工。

> 程式中的教科書 RSA 僅供課堂對照。請勿用來保護機密資料。導讀的 OAEP 示範由瀏覽器獨立執行。
