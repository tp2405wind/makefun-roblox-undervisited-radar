# Threshold origins — 6 thresholds of the Roblox Radar baseline

Verifier: independent review, 2026-12-05. Entry: submission `01a244bc-…`,
commit `6a3c772`, `replay-codex/main.py` (read-only; never modified here).
Dev set: 13 public cases only (ex1 + p01–p12). **Statistical limit: n=13
cases, 68 breakouts in p01–p12 (+1 in ex1).** Every "win" below is a dev-set
win; hidden has 17 different simulated weeks. Do not overfit.

Two different codes share these numbers, and they are NOT the same
thresholds. Keep the two columns apart in every row below:

- **Worker C v6** (`model_v6.py`, `model_v3.py`): slope = **log-slope** of
  `log(daily+1)` over the non-zero tail (units: fractional growth/day);
  R² on that log fit; projection `exp(s)` with drift-shrink.
- **Replay entry** (`replay-codex/main.py`): steady slope = **raw linear
  slope** of `daily_visits` (units: visits/day); R² on the raw fit;
  `relative_slope` = log-slope of `log1p` over released days only,
  unshrunk, no drift adjustment; growth capped, then
  `future = level * Σ(1+growth)^d`.

## Summary table

| Ngưỡng | Vị trí trong entry code | Ai đặt | Căn cứ dữ liệu | Verdict |
|---|---|---|---|---|
| 0.07 (slope) | `main.py`: `slope > 0.07` trong steady test | Worker C v5/v6 đặt 0.07 cho **log-slope**; Codex replay mang số này sang **raw slope** mà không đổi đơn vị | V6: grid tốt nhất (100đ; 0.08/0.7 → 92đ, 0.06/0.5 → 52đ). Replay: các biến thể raw-slope 0/1/5 cho kết quả **y hệt** nhau | **SAI ĐƠN VỊ trong entry (mis-transplant); có căn cứ trong v6** — xem §1 |
| 0.6 (R²) | `main.py`: `r_squared > 0.6` trong steady test | Worker C v5/v6 (log-R²); Codex replay dùng lại số này cho raw-R² | V6: 0.6 tốt nhất trong grid. Replay: nới 0.5 không đổi gì; siết 0.7 mất 1 case (92đ). R² mới là bộ lọc steady thật sự (320 vs 1072 game khi bỏ R²) | **Có căn cứ (v6) / bằng chứng yếu hơn trong replay** — xem §2 |
| 0.09 (fast) | `main.py`: `fast_count += relative_slope > 0.09`; gate `fast_count < 3 → []` | **Codex replay, attempt 5** (Worker C không có; gate v6 chỉ là `steady < 3`) | Dev: tuần breakout fast = 5–40, tuần no-breakout fast = 0,0,0. Vùng làm việc 0.07–0.10 cho cùng kết quả; 0.12 làm mất p01/p02 (76đ) | **Có căn cứ trên dev, nhưng là plateau hẹp, n=12** — xem §3 |
| 0.12 (growth cap) | `main.py`: `growth = min(0.12, max(0, relative_slope))` | Worker C v6 `s_cap=0.12` (v5: 0.18, v3: 0.14); Codex replay dùng lại số này cho relative-slope | V6 grid: 0.12 vs 0.15 hòa điểm (100đ cả hai), 0.15 hơn về mean raw (0.7210 vs 0.6862). Replay: 0.10 → 100đ/0.7074, 0.15 → 100đ/0.7131, 0.09 → 76đ | **Heuristic chưa kiểm chứng đầy đủ — điểm hòa, không tối ưu duy nhất** — xem §4 |
| 150000 (prediction) | `main.py`: `if prediction >= 150_000` | Worker C v6 `thresh=150000` (v5/v3: 100000); Codex replay giữ nguyên số | V6 grid: 150k thắng 120k về điểm ở s_cap=0.12 (100 vs 92đ) nhưng hòa ở 0.15. Replay: **180k tốt hơn 150k** cả điểm (100đ) lẫn mean raw (0.7336 vs 0.7051); 100k → 92đ, 250k → 76đ | **Có căn cứ so với 120k, nhưng không tối ưu ngay cả trên dev** — xem §5 |
| 200000 (launch score) | `main.py`: `if score >= 200_000` với `score = last3·(1+8·fav)·session·velocity·tier` | **Codex replay** (không có trong Worker C; v6 dùng `new_thresh=1200` trên thang điểm khác ~87× nhỏ hơn) | Không có grid nào trong replay. Launch picks trên dev: chỉ 5 pick / 13 case, 1 breakout. Tắt launch hẳn vẫn 100đ, mean raw còn nhỉnh hơn (0.7091 vs 0.7051) | **Heuristic chưa kiểm chứng** — xem §6 |

Baseline tái hiện: `eval_fast.py --baseline` → 13/13, 100/100, mean raw
0.7051 (ex1 1.0000, p01 0.6131, p02 0.6131, p03 0.5531, p04 0.5087,
p05 0.4935, p06 0.5399, p07 0.5806, p08 0.7859, p09 0.4787, p10–p12 1.0000).

## §1 — 0.07 (slope): số đúng, đơn vị sai

V6 (log-slope) — tỉ lệ breakout theo định nghĩa `analyze()` trên
2325 game eligible p01–p12 (68 breakout):

| Định nghĩa steady | n | breakout | tỉ lệ |
|---|---|---|---|
| log-slope > 0.08, R² > 0.7 (docstring v3) | 206 | 39 | 18.9% |
| log-slope > 0.07, R² > 0.6 (code v5/v6) | 228 | 40 | 17.5% |
| log-slope > 0.06, R² > 0.5 (grid alt v5) | 274 | 40 | 14.6% |
| log-slope > 0.07, R² > 0.7 | 220 | 40 | 18.2% |
| log-slope > 0.08, R² > 0.6 | 213 | 39 | 18.3% |

Đối chiếu các archetype khác (proxy, xem lưu ý cuối §1): fading
(slope < 0) 0.3%, flat (|slope| ≤ 0.02) 1.1%, new nz ≤ 3: 5.4%,
new + fav ≥ 0.06: 10.4%. Hướng phân tách là thật, nhưng **con số
20.7% trong docstring v3 / SESSION.md không tái hiện được**: gần nhất
là 18.9% (0.08/0.7, p01–p12) và 19.3% (kèm ex1). Các con số khác cũng
lệch nhẹ: fading 0.2% → 0.3%, flat 0.8% → 1.1%, launch fav-lift 11.1%
→ 10.4–10.5%. Lưu ý: định nghĩa fading/flat/spike/noisy chỉ tồn tại
trong prose, không có trong code, nên phần chênh lệch này có thể do
proxy của verifier khác định nghĩa gốc — không kết luận Worker C sai,
chỉ kết luận **20.7% không truy được tới một công thức trong code**.

V6 grid (thresh 150k, s_cap 0.12): (0.07, 0.6) → 100đ / mean raw 0.6862;
(0.08, 0.7) → 92đ / 0.6750; (0.06, 0.5) → 52đ / 0.4537; (0.07, 0.5) →
68đ; (0.08, 0.6) → 92đ. Trong v6, 0.07/0.6 là điểm tốt nhất của grid —
có căn cứ.

Replay (raw slope) — vấn đề ở đây. Raw slope có đơn vị visits/day,
median 0.22, p90 48.1 trên game active ≥ 7; 1072/1959 game active ≥ 7
vượt 0.07. Tỉ lệ breakout của steady theo định nghĩa replay chỉ còn
12.8% (n=320, 41 BO) so với 17.5% của định nghĩa log v6 (n=228, 40 BO).
Biến thể một-ngưỡng trên entry (chạy bằng `eval_fast.py`, mỗi biến thể
chỉ đổi đúng một hằng số):

| raw-slope thay cho 0.07 | điểm dev | mean raw |
|---|---|---|
| 0 (bỏ hẳn) | 100 | 0.7051 |
| 1 visit/day | 100 | 0.7051 |
| 5 visits/day | 100 | 0.7051 |

**Ngưỡng slope trong entry không làm gì cả** — mọi game steady vượt
được R² > 0.6 + prediction ≥ 150k đều đã có raw slope > 5. Bộ lọc
steady thật sự là R², không phải slope. Số 0.07 được mang từ v6 sang
mà không chuyển đơn vị (log-slope 0.07 ≈ tăng trưởng 7%/ngày; raw
slope 0.07 visits/day ≈ đứng yên). Entry vẫn đạt 100đ vì các bộ lọc
khác gánh, nhưng ngưỡng này là dead code về mặt thực chất — nếu một
bản sửa sau này đổi R² hoặc prediction, slope 0.07 sẽ không bảo vệ gì.

## §2 — 0.6 (R²): bộ lọc thật sự, nhưng bằng chứng trong replay mỏng hơn v6

- V6 grid (xem §1): R² = 0.6 là một phần của điểm tốt nhất; nới xuống
  0.5 (cùng slope 0.07) tụt xuống 68đ, siết lên 0.7 tụt xuống 92đ.
- Replay, R² tính trên fit tuyến tính của **daily thô** (không phải log):
  bỏ R² → steady tăng 320 → 1072 game; tỉ lệ breakout rơi từ 12.8%
  xuống 4.5%. R² là thành phần duy nhất khiến định nghĩa steady của
  replay có sức phân tách.
- Biến thể một-ngưỡng trên entry: R² > 0.5 → 100đ / 0.7051 (**y hệt
  baseline** — không có game nào trong dải 0.5–0.6 vượt được các lọc
  còn lại); R² > 0.7 → 92đ / 0.6578 (mất 1 case).
- Verdict: 0.6 có căn cứ từ grid v6; trong replay nó nằm ở mép của một
  plateau (0.5–0.6 cho cùng kết quả dev), nên độ tin cậy thấp hơn con
  số v6 gợi ý. Đây là ngưỡng đáng giữ, nhưng không phải ngưỡng được
  "đo" chính xác trong entry.

## §3 — 0.09 (fast_count): phát minh của replay, tách đúng trên dev, plateau hẹp

Bối cảnh: attempt 4 của Codex đạt 7/13; diagnostic cho thấy tuần
no-breakout có 5, 6, 9 steady-grower **theo định nghĩa replay** (đã
tái hiện đúng: p10 = 5, p11 = 6, p12 = 9) — gate `steady < 3` của v6
vô dụng vì định nghĩa steady của replay lỏng hơn (v6 log-steady ở 3
tuần này chỉ là 1, 1, 0). Attempt 5 thêm `fast_count` (số steady có
relative log-slope > 0.09) và yêu cầu ≥ 3.

Số fast_count theo case (định nghĩa replay):

| case | \|T\| | steady | fast @0.07 | @0.08 | @0.09 | @0.10 | @0.12 |
|---|---|---|---|---|---|---|---|
| ex1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| p01 | 2 | 18 | 9 | 7 | 5 | 4 | 0 |
| p02 | 2 | 23 | 12 | 12 | 11 | 8 | 0 |
| p03 | 3 | 27 | 17 | 11 | 8 | 4 | 2 |
| p04 | 5 | 31 | 24 | 23 | 21 | 18 | 8 |
| p05 | 4 | 23 | 21 | 20 | 18 | 17 | 15 |
| p06 | 7 | 27 | 23 | 22 | 21 | 17 | 11 |
| p07 | 15 | 41 | 33 | 32 | 30 | 29 | 24 |
| p08 | 14 | 53 | 41 | 39 | 36 | 35 | 29 |
| p09 | 16 | 57 | 43 | 41 | 40 | 40 | 34 |
| p10 | 0 | 5 | 1 | 1 | 0 | 0 | 0 |
| p11 | 0 | 6 | 1 | 0 | 0 | 0 | 0 |
| p12 | 0 | 9 | 0 | 0 | 0 | 0 | 0 |

- Ở 0.09: tuần breakout fast ≥ 5, tuần no-breakout fast = 0 — tách
  hoàn toàn. Gate `fast < 3 → []` do đó đúng trên cả 3 tuần no-breakout.
- Vùng làm việc: 0.07, 0.08, 0.10 cho kết quả entry **y hệt**
  baseline (100đ / 0.7051); 0.12 làm rỗng nhầm p01/p02 (fast = 0, 0)
  → 10/13, 76đ. Vậy 0.09 không phải knife-edge, nhưng cũng không phải
  số được tối ưu — nó nằm giữa một plateau 0.07–0.10 mà mọi điểm đều
  cho cùng kết quả dev. Với n = 12 tuần practice, khoảng cách tách
  (min breakout fast = 5 vs max no-breakout fast = 0, tại ngưỡng đếm
  ≥ 3) là bằng chứng tốt nhưng không định lượng được độ bền trên hidden
  (hidden có 6 quiet week 2–4 BO — đúng vùng fast thấp nhất, p01/p02
  chỉ có 5/11 fast ở 0.09; một tuần quiet yếu hơn một chút là có thể
  rơi dưới 3).

## §4 — 0.12 (growth cap): điểm hòa, không phải số tối ưu duy nhất

Grid v6 đầy đủ (`model_v6.py` chạy lại; base new_max=2, new_thresh=1200):

| thresh | s_cap 0.10 | 0.12 | 0.15 | 0.18 |
|---|---|---|---|---|
| 120k | 92đ / 0.6871 | 92đ / 0.6816 | 84đ / 0.6962 | 84đ / 0.6901 |
| 150k | 92đ / 0.6918 | **100đ / 0.6862** | **100đ / 0.7210** | **100đ / 0.7126** |
| 180k | 68đ / 0.6561 | 84đ / 0.6829 | 100đ / 0.7299 | 100đ / 0.7276 |
| 200k | 68đ / 0.6363 | 84đ / 0.6962 | 100đ / 0.7434 | 100đ / 0.7410 |

- Grid gốc của v6 chỉ thử thresh {120k, 150k} × s_cap {0.12, 0.15}:
  150k thắng 120k về điểm ở 0.12, nhưng 0.12 vs 0.15 **hòa điểm**
  (100đ cả hai) và 0.15 hơn hẳn về mean raw. Lựa chọn 0.12 là
  "điểm đầu tiên đạt 100đ", không phải điểm tối ưu.
- Replay, biến thể một-ngưỡng: growth cap 0.15 → 100đ / 0.7131
  (nhỉnh hơn baseline 0.7051); 0.10 → 100đ / 0.7074; 0.09 → 76đ.
  Plateau 0.10–0.15 đều đạt 100đ. Ngoài ra cap trong replay áp lên
  `relative_slope` thô (không shrink về drift như v6), nên 0.12 ở hai
  chỗ không cùng ý nghĩa thống kê.
- Verdict: heuristic có lưới đỡ một phần (0.12 không tệ), nhưng không
  có bằng chứng nào phân biệt 0.12 với 0.10 hay 0.15 — và trên mean raw
  thì 0.15 còn tốt hơn. Đừng viện 0.12 như một hằng số đã đo chính xác.

## §5 — 150000 (prediction): thắng 120k, thua 180k ngay trên dev

- V5 grid: thresh 150k → 76đ (10/13) vs 100k → 68đ, 80k → 68đ (ở
  s_cap 0.12) — 150k tốt nhất trong grid v5.
- V6 grid (bảng §4): 150k/0.12 = 100đ; 120k/0.12 = 92đ. Nhưng ở
  s_cap 0.15 thì 120k cũng 100đ, và 180k/200k (ngoài grid gốc) cũng
  100đ với mean raw cao hơn. Điểm (points) bão hòa nên không phân
  biệt được các cấu hình 100đ — phải nhìn mean raw.
- Replay, phân phối prediction của 321 game steady (p01–p12 + ex1;
  42 breakout trong số đó):

| pred ≥ | n | breakout | tỉ lệ | breakout còn lại dưới ngưỡng |
|---|---|---|---|---|
| 100k | 99 | 40 | 40.4% | 2 |
| 120k | 80 | 37 | 46.2% | 5 |
| 150k | 58 | 33 | 56.9% | 9 |
| 180k | 45 | 30 | 66.7% | 12 |
| 200k | 39 | 28 | 71.8% | 14 |
| 250k | 25 | 20 | 80.0% | 22 |

  Median prediction của steady chỉ 40,152; p75 = 118,965 — tức 150k
  nằm ở ~p80 của phân phối, là một điểm precision/recall hợp lý
  (56.9% precision, bắt 33/42 breakout steady), không phải điểm duy
  nhất.
- Biến thể một-ngưỡng trên entry: 120k → 100đ / 0.6766 (kém baseline);
  **180k → 100đ / 0.7336 (hơn baseline +0.0285)**, cải thiện p03
  0.5531 → 0.7654 và p05 0.4935 → 0.6367; 100k → 92đ; 250k → 76đ.
  150k không tối ưu ngay cả trên dev (n=13 — chênh lệch này có thể
  là nhiễu, không nên đổi ngưỡng chỉ vì nó; xem Finding 8).
- Verdict: có căn cứ so với 120k (thắng về điểm trong grid v6), nhưng
  "150000" không phải đáp án đo được — 180k tốt hơn trên cùng dev set
  theo mean raw.

## §6 — 200000 (launch score): heuristic chưa kiểm chứng, thang điểm khác v6

Đây là ngưỡng duy nhất **không có tương đương số học trong Worker C**.
V6 xếp launch bằng `nscore = last3_mean · (1+8·fav) · min(sess,15)/15`
và lọc `nscore ≥ 1200` (grid thử 800/1200/1800 — cả ba đều 100đ ở
new_max=2; 1200 không phân biệt được với 800 hay 1800 về điểm).
Replay xếp launch bằng
`score = last3_SUM · (1+8·fav) · session · velocity · tier`:

- `last3` trong replay là **tổng** 3 ngày, trong v6 là **trung bình**
  (×3); nhân thêm `session` ≈ 12–20 (v6 nhân `min(sess,15)/15` ≈
  0.8–1.0); nhân thêm `velocity` (~0.5–2) và `tier` (1.0–1.2).
- Tỉ lệ thang đo thực đo trên 86 game launch-eligible
  (nz ≤ 4, fav ≥ 0.06, sess ≥ 12; 9 breakout): median replay-score
  40,474 vs median v6-nscore 465 → **~87×**. Tức 200,000 replay ≈
  ~2,300 theo thang v6 — cao hơn cả mức grid tối đa 1800 của v6.
  Không thể viện grid v6 để biện minh cho 200,000.

Phân phối launch-score (86 game, 9 BO) — thang replay:

| replay score ≥ | n | BO | tỉ lệ |
|---|---|---|---|
| 50k | 38 | 7 | 18.4% |
| 100k | 17 | 4 | 23.5% |
| 150k | 7 | 1 | 14.3% |
| 200k | 6 | 1 | 16.7% |
| 250k | 3 | 1 | 33.3% |
| 300k | 1 | 0 | 0.0% |

Cùng 86 game đó theo thang v6:

| v6 nscore ≥ | n | BO | tỉ lệ |
|---|---|---|---|
| 800 | 27 | 3 | 11.1% |
| 1200 | 13 | 2 | 15.4% |
| 1800 | 5 | 1 | 20.0% |
| 3000 | 3 | 0 | 0.0% |

Tỉ lệ breakout gần như phẳng theo ngưỡng (14–33%, n nhỏ) — ngưỡng
này chủ yếu quyết định **số lượng** launch được nhận, không tách
được breakout khỏi non-breakout. Trên dev, baseline chỉ phát ra
**5 launch pick / 13 case, 1 breakout** (g75302, hạng 7/7 ở p06).
Biến thể một-ngưỡng: 50k → 100đ / 0.6795; 100k → 100đ / 0.6906;
300k → 100đ / 0.7091; **tắt launch hẳn → 100đ / 0.7091** (hơn
baseline 0.7051: bỏ launch giúp p03 +0.084 và p05 +0.060, chỉ mất
p06 −0.092). Launch tier đóng góp ròng ≈ 0 trên dev.

Verdict: heuristic chưa kiểm chứng — không grid, không tách biệt,
đóng góp đo được ≈ 0. Giữ hay bỏ đều không đổi điểm dev; quyết định
nên dựa trên hidden (launch là lottery theo đúng mô tả RULES), không
phải trên 5 pick này.

## Kết luận chung

- Có căn cứ thật: **0.6 (R²)**, **0.09 (fast, trong plateau)**,
  **150k (thắng 120k)** — nhưng cả ba đều có caveat (plateau / không
  tối ưu duy nhất / số gốc không tái hiện đúng).
- Heuristic: **0.12** (hòa điểm với 0.15, mean raw còn kém hơn),
  **200k** (không grid, đóng góp ≈ 0).
- Sai đơn vị: **0.07 slope trong entry** — số lấy từ log-slope của v6,
  áp lên raw slope, và thực nghiệm cho thấy nó không ảnh hưởng gì tới
  kết quả entry (0/1/5 y hệt nhau). Đây là điểm yếu về mặt truy nguồn
  gốc rõ nhất, dù không làm mất điểm dev.

## Cách tái hiện

- Grid v6/v5/v3: `cd ~/workspace/make-fun/technical/roblox-radar &&
  python3 model_v6.py` (python3 hệ thống, có numpy; python3.13 của
  uv không có numpy) và script mở rộng trong `/tmp/verify/origins2.py`
  (không lưu vào repo).
- Phân phối archetype / fast / prediction / launch:
  `/tmp/verify/origins1.py`, `origins3.py`, `origins4.py` (scratch).
- Biến thể một-ngưỡng trên entry: copy `replay-codex/main.py`, thay
  đúng một hằng số, chạy `python3 experiments/eval_fast.py <variant>`.
  Các file biến thể là scratch trong `/tmp/verify/variants/` (không
  commit); bảng kết quả đầy đủ ở §1–§6 trên.
