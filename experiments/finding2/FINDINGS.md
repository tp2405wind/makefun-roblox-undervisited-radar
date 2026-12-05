# Finding 2 — Prediction Threshold 150.000: verdict CONFIRMED (không có căn cứ duy nhất; nhưng không có ngưỡng nào tốt hơn một cách robust)

**Câu hỏi:** mục tiêu chính thức là vượt 100.000 visits, baseline yêu cầu
prediction ≥ 150.000. 150.000 từ đâu, và ngưỡng nào tốt hơn?

Challengers (`finding2/thresh_<N>.py`): copy y hệt `main.py`, chỉ đổi đúng
1 hằng số `150_000` → N ∈ {100000, 120000, 130000, 150000, 180000, 200000}.

## (a) Truy nguồn — 150.000 thắng một grid 2 điểm, rồi được mang nguyên sang baseline

- `train_v4.py` (ridge): grid `thresh ∈ {100000, 150000}`.
- `model_v6.py` (two-tier + gate, tiền thân trực tiếp của shipped `main.py`):
  grid `thresh ∈ {120000, 150000}` × `s_cap ∈ {0.12, 0.15}` ×
  `new_max ∈ {0,1,2,3}` × `new_thresh ∈ {800,1200,1800}`. Chạy lại bằng
  python3.12 (cần numpy) với cùng evaluator nDCG của nó, chỉ đổi thresh
  (các tham số khác = base):

  | thresh (v6) | passed | dev points | mean raw |
  |---|---|---|---|
  | 100.000 | 11/13 | 84 | 0.6659 (fail p05, p06) |
  | 120.000 | 12/13 | 92 | 0.6816 (fail p05) |
  | 130.000 | 12/13 | 92 | 0.6756 |
  | **150.000** | **13/13** | **100** | **0.6862** |
  | 180.000 | 11/13 | 84 | 0.6829 |
  | 200.000 | 11/13 | 84 | 0.6962 |

- **150.000 chưa bao giờ được so với 130.000 / 180.000 / 200.000 trong quá
  trình làm gốc** — nó thắng grid 2 điểm {120k, 150k} rồi được freeze vào
  v6, rồi mang nguyên sang shipped `main.py` (đã thay đổi công thức launch
  score, thêm rollover veto và week-type cap, nhưng giữ nguyên 150.000 mà
  không re-grid). Không có phân tích precision/recall hay phân phối nào đứng
  sau con số này trong SESSION.md / evaluation.md — chỉ có "giữ ≥150.000".

## (b) Sensitivity trên shipped baseline (`eval_fast.py`, official checker)

| thresh | Dev points | Mean raw | Thay đổi theo case vs 150k |
|---|---|---|---|
| 100.000 | 92/100 (12/13) | 0.6690 | p02 FAIL 0.3904 < 0.4 (thêm false picks); p04 0.51→0.60 |
| 120.000 | 100/100 | 0.6766 | p01 0.61→0.47, p02 0.61→0.47, p04 0.51→0.56, p05 0.49→0.45, p06 0.54→0.45 |
| 130.000 | 100/100 | 0.6766 | **identical picks với 120k mọi case** |
| **150.000** | **100/100** | **0.7051** | baseline |
| 180.000 | 100/100 | **0.7336** | p03 0.55→0.77, p05 0.49→0.64, p06 0.54→0.55; p07/p09 không đổi |
| 200.000 | 100/100 | 0.7285 | như 180k, nhưng p09 0.48→0.41 (mất 1 TP) |

- **120k–200k đều 100/100 điểm dev.** Chỉ 100k là thua điểm (92). Trên thang
  điểm dev, ngưỡng không phân biệt được 120k/130k/150k/180k/200k.
- Trên mean raw thì **180k tốt nhất (0.7336)**, rồi 200k (0.7285), 150k
  (0.7051), 120k (0.6766). Nhưng xem (c): đây là hiệu ứng cắt false pick ở
  tuần quiet/normal, không phải tìm thêm true pick.

## (c) Precision / recall và phân phối prediction

Full picks (steady + launch, 13 cases, tổng BO = 69):

| thresh | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| 100.000 | 31 | 34 | 38 | 0.477 | 0.449 | 0.463 |
| 120.000 | 30 | 32 | 39 | 0.484 | 0.435 | 0.458 |
| 130.000 | 30 | 32 | 39 | 0.484 | 0.435 | 0.458 |
| 150.000 | 30 | 26 | 39 | 0.536 | 0.435 | 0.480 |
| 180.000 | 30 | 16 | 39 | 0.652 | 0.435 | 0.522 |
| 200.000 | 29 | 14 | 40 | 0.674 | 0.420 | 0.518 |

- **TP phẳng 30 từ 120k đến 180k.** Ngưỡng trên dev chỉ cắt false pick, không
  thêm true pick nào. Lý do: cap 4/7/10 đã bind — các BO có prediction thấp
  nằm dưới lát cắt của cap nên không bao giờ được pick dù hạ ngưỡng. Vai trò
  thật của ngưỡng là **floor khi cap chưa bind** (vd p01: chỉ 1 steady
  ≥150k, cap 4; hạ xuống 120k thêm 2 false pick, score 0.61→0.47).
- Phân phối prediction của steady candidates (pool p01–p09 + ex1):

  | | n | min | p25 | median | p75 | max |
  |---|---|---|---|---|---|---|
  | True BO | 42 | 14.009 | 163.496 | 245.965 | 327.266 | 489.554 |
  | Non-BO | 279 | 537 | 14.291 | 32.305 | 83.332 | 471.482 |

  AUC(pred BO vs non-BO) = **0.933** — prediction tách tốt ở tổng thể, nhưng
  đuôi chồng lấn lớn: **9/42 BO < 150k** (5 < 120k, 2 < 100k — cả 2 đều ở
  p09), **25/279 non-BO ≥ 150k**. Không có ngưỡng nào tách sạch; mọi ngưỡng
  đều là trade-off FP/FN trên đuôi chồng lấn này.
- Ngưỡng 150k không phải "calibrated probability cutoff": nó là 1.5× mục tiêu
  100k, và hiệu quả của nó đến từ việc nó trùng với vùng mà FP bắt đầu dày
  đặc hơn TP ở phía dưới (non-BO ≥100k: 59, ≥120k: 43, ≥150k: 25, ≥180k: 15).

## Synthetic đảo ngược thứ hạng dev

Sweep 48 tuần synthetic (`synth.py --sweep`, bar 0.4):

| thresh | Tổng | quiet raw | normal raw | viral pass / raw |
|---|---|---|---|---|
| 100.000 | 23/48 | 0.238 | 0.218 | 8/12 / 0.520 |
| 120.000 | 23/48 | 0.216 | 0.220 | 8/12 / 0.509 |
| 150.000 | 23/48 | 0.169 | 0.230 | 8/12 / 0.416 |
| 180.000 | 17/48 | 0.134 | 0.169 | **3/12** / 0.323 |
| 200.000 | 14/48 | 0.119 | 0.140 | **1/12** / 0.295 |

- Trên synthetic, 100k/120k có raw cao hơn 150k ở quiet/viral, và **180k/
  200k sụt mạnh ở viral** (mất TP thật). Thứ hạng dev (180k > 150k > 120k)
  đảo ngược hoàn toàn. Hidden có 6/15 tuần breakout là viral — chính loại
  tuần mà ngưỡng cao gây hại nhất trên synthetic.
- Lưu ý: synthetic khó hơn dev (baseline raw 0.17–0.42 vs dev 0.49–0.79),
  nên đây không phải bằng chứng 120k tốt hơn cho hidden — nó chỉ chứng minh
  **lợi thế dev của 180k không robust** và có thể là noise của n=13.

## Verdict: CONFIRMED (150k thiếu căn cứ duy nhất) — nhưng không có ngưỡng thay thế

- **Phần "không có căn cứ" là CONFIRMED:** 150.000 thắng một grid 2 điểm
  {120k, 150k} ở v6, chưa từng được so với 130k/180k/200k trước khi freeze;
  trên shipped baseline, mọi ngưỡng 120k–200k đều cho 100/100 điểm dev, và
  180k còn có mean raw dev cao hơn (0.7336 vs 0.7051).
- **Phần "hạ ngưỡng sẽ tốt hơn" là REFUTED trên dev:** 100k mất 1 case
  (92/100, p02 fail), 120k/130k giảm mean raw (0.6766 vs 0.7051) vì thêm
  false pick ở tuần quiet. TP không tăng khi hạ ngưỡng (cap đã bind).
- **Phần "tăng lên 180k" cũng không đứng vững:** lợi thế mean raw dev
  (+0.029) đảo ngược trên synthetic (viral 8/12 → 3/12). Với n=13, không
  phân biệt được "180k thật sự tốt hơn" với "180k gặp may ở 2–3 case quiet".
- **Khuyến nghị:** giữ 150.000. Đây là trường hợp điển hình của overfitting
  risk: mọi ngưỡng 120k–200k đều tie điểm dev, mọi khác biệt còn lại đều
  trong noise, và synthetic cảnh báo cả hai hướng (hạ → thêm FP quiet;
  tăng → mất TP viral). Đổi ngưỡng chỉ dựa trên 13 cases là tune noise.
