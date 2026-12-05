# Finding 1 — Snapshot Gate: verdict CONFIRMED (risk is real; no tested remedy dominates)

**Gate hiện tại** (`main.py`): `len(games) >= 100 and (steady_count < 3 or fast_count < 3)
→ []`, với `steady_count` = game eligible có active≥7, raw-slope>0.07, R²>0.6;
`fast_count` = trong số đó có relative-slope (log1p trên released days) > 0.09.

Challengers (file độc lập, chỉ đổi gate; còn lại = baseline y hệt):
- `f1a_nogate.py` — bỏ gate hẳn.
- `f1b_andgate.py` — gate chỉ khi `steady_count < 3 AND fast_count < 3`.
- `f1c_fast1.py` — gate chỉ khi `fast_count < 1` (nới 3 → 1).
- `f1d_driftgate.py` — gate chỉ khi `(steady<3 or fast<3) AND drift < −0.5`,
  drift = median raw slope của game có ≥7 active days.

## (a) Gate trên 13 dev cases — không kích hoạt oan lần nào, nhưng…

| Case | Loại tuần (BO) | steady | fast | Gate? | Baseline |
|---|---|---|---|---|---|
| ex1 | example (1) | 1 | 1 | không (n=2 < 100) | 1.0000 |
| p01–p03 | quiet (2, 2, 3) | 18, 23, 27 | 5, 11, 8 | không | pass |
| p04–p06 | normal (5, 4, 7) | 31, 23, 27 | 21, 18, 21 | không | pass |
| p07–p09 | viral (15, 14, 16) | 41, 53, 57 | 30, 36, 40 | không | pass |
| p10–p12 | no-breakout (0) | 5, 6, 9 | 0, 0, 0 | **CÓ, đúng** | 1.0000 ([] đúng) |

- Gate kích hoạt đúng ở cả 3 tuần no-breakout, và không kích hoạt ở tuần nào
  có breakout. Trên dev, gate không loại oan snapshot tốt nào.
- **Nhưng:** prong `steady_count < 3` KHÔNG BAO GIỜ kích hoạt trên dev —
  tuần no-breakout có steady = 5/6/9, tuần breakout ≥ 18. Gate thực chất chỉ
  là `fast_count < 3`. Margin mỏng nhất: breakout week fast tối thiểu 5
  (p01) vs no-breakout fast = 0.
- **Justification gốc không còn đúng với định nghĩa hiện tại.**
  SESSION.md / evaluation.md nói "tuần no-breakout có 0–1 steady; tuần có
  breakout ≥ 7". Đó là định nghĩa **v6** (log-slope trên non-zero tail, từ
  `model_v3.analyze`): chạy lại `model_v6.py` cho steady = 1/1/0 ở p10–12
  và 9–43 ở tuần breakout. Với định nghĩa **của shipped `main.py`**
  (raw slope>0.07, R²>0.6 trên cả 14 ngày) thì là 5/6/9 vs 18–57. Gate được
  justify bằng một con số của định nghĩa khác — cần ghi nhận, dù trên dev
  nó vẫn tách đúng nhờ prong fast_count.

## (b) Tính ổn định

**Subsample (giữ toàn bộ BO, drop ngẫu nhiên game non-BO, 20 seeds):**
p01 là tuần mong manh nhất (fast=5).

| Case / keep-rate | baseline trả [] oan | f1c_fast1 | f1d_driftgate |
|---|---|---|---|
| p01 @ 70% | 4/20 | 0/20 | 0/20 |
| p01 @ 50% | 12/20 | 1/20 | 0/20 |
| p01 @ 30% | 7/20 | — | — |
| p03 @ 70% / 50% | 0/20 / 1/20 | 0/20 / 0/20 | 0/20 / 0/20 |
| p02, p06 @ 70/50/30% | 0/20 | 0/20 | 0/20 |

- p01 @ 30% không đơn điệu (7/20 < 12/20) vì khi drop nhiều, `len(games)`
  đôi khi < 100 → điều kiện `len>=100` bypass gate → gate không kích hoạt.
  Bản thân điều kiện này tạo ra discontinuity: snapshot 99 game không bị
  gate, snapshot 100 game thì bị.
- **Junk-add (thêm 50/100/200 game junk từ p10–12 vào p01):** gate không bao
  giờ lật (steady/fast chỉ tăng khi thêm game), score giữ 0.613 (pick thêm ở
  +100/+200 là 1 false pick thứ 2, nDCG [BO,X] = 0.613 không đổi). Gate miễn
  nhiễm với junk dilution, nhưng dễ tổn thương trước sparsity — one-sided.

**Synthetic 1-strong-breakout (ghép 1 game BO mạnh vào background no-breakout,
truth = chỉ game đó):** donor g45301 (p01, steady BO, pred 223.168, nhưng
rel-slope = **0.0786 < 0.09 → không được tính là "fast"**).

| Background | baseline | f1a | f1b | f1c | f1d |
|---|---|---|---|---|---|
| p10 + g45301 | 0.00 ([]) | 0.61 (2 picks) | 0.61 | 0.00 ([]) | 0.00 ([]) |
| p12 + g45301 | 0.00 ([]) | 0.61 (2 picks) | 0.61 | 0.00 ([]) | 0.00 ([]) |

- Chỉ bỏ gate hẳn (hoặc AND-gate, tương đương no-gate trên mọi test) mới cứu
  được case này. F1-C/F1-D **không** cứu được: donor không phải fast grower,
  và drift của background vẫn rất âm (−1.85 ở p12).
- Donor active-5 g13643 vào cùng background: ngay cả F1-A cũng 0.00 với 1
  false pick — bỏ gate không sửa được Finding 4 (game đó không phải
  candidate dù gate mở).

## (c) Challenger trên dev + synthetic

Dev (`eval_fast.py`, 13 cases):

| Challenger | Dev points | Mean raw | p10 / p11 / p12 |
|---|---|---|---|
| baseline | 100/100 | 0.7051 | 1 / 1 / 1 |
| f1a_nogate | 84/100 | 0.5513 | 0 (leak g81721, steady pred 219.947) / 1 / 0 (leak g9153, launch active 3, fav 10.7%, sess 20.8) |
| f1b_andgate | 84/100 | 0.5513 | 0 / 1 / 0 (giống hệt no-gate: steady no-BO đều ≥3 nên AND không bao giờ kích hoạt) |
| f1c_fast1 | 100/100 | 0.7051 | 1 / 1 / 1 |
| f1d_driftgate | 100/100 | 0.7051 | 1 / 1 / 1 |

Synthetic sweep (48 tuần mới, 12/loại, bar 0.4 — xem `synth-README.md`):

| Challenger | Tổng | quiet | normal | viral | nobreak |
|---|---|---|---|---|---|
| baseline | 23/48 | 2/12 | 1/12 | 8/12 | **12/12** |
| f1a / f1b | 18/48 | 2/12 | 1/12 | 8/12 | 7/12 (leak 5/12) |
| f1c_fast1 | 21/48 | 2/12 | 1/12 | 8/12 | 10/12 (leak 2/12; synthetic nobreak fast = 0–2) |
| f1d_driftgate | 18/48 | 2/12 | 1/12 | 8/12 | 7/12 (≡ no-gate) |

- **F1-D là negative result rõ ràng:** threshold drift −0.5 nằm trong khoảng
  trống của dev (breakout weeks ≥ −0.32, no-breakout ≤ −1.18) nhưng drift
  synthetic nobreak là −0.22..+0.28 — không tuần nào < −0.5 — nên F1-D ≡ bỏ
  gate trên synthetic. Ngưỡng −0.5 là artifact của 13 dev cases, không
  transfer được. Không nên dùng.
- F1-C là nới lỏng duy nhất giữ được 100/100 dev và giảm wrongful gating khi
  thin (subsample p01 @50%: 12/20 → 1/20), nhưng nó vẫn fail case 1-strong-BO
  và leak 2/12 synthetic nobreak weeks.

## Verdict: CONFIRMED (với nuance)

- **Cơ chế loại oan là có thật, đã chứng minh:** gate kích hoạt oan khi
  snapshot bị thin (p01 subsample 50% → [] oan 12/20 lần) và khi snapshot
  chỉ có 1 breakout mạnh nhưng không đủ 3 fast growers (injection → 0.00
  trong khi bỏ gate được 0.61). Trên dev thì chưa từng xảy ra vì tuần
  breakout quiet nhất vẫn có fast=5.
- **Nhưng không có challenger nào dominate:** bỏ gate / AND-gate cứu được
  case cực đoan nhưng mất 16 điểm dev (p10+p12 leak) và 5/12 synthetic
  nobreak; F1-C/F1-D giữ 100/100 dev nhưng không cứu được case cực đoan,
  F1-D lại không transfer sang synthetic.
- **Khuyến nghị:** giữ gate hiện tại. Hidden có 6 tuần quiet (2–4 BO, không
  phải 1 BO) và dev quiet weeks có fast ≥ 5 — margin của gate trên phân phối
  đã thấy là thật, còn case 1-BO-trong-background-no-breakout thì không nằm
  trong phân loại tuần của RULES (mọi tuần hidden đều là quiet/normal/viral/
  no-breakout với số BO trong khoảng). F1-C là mitigation rẻ duy nhất
  (cùng điểm dev, gate yếu hơn) nhưng lợi ích cho hidden chưa chứng minh
  được — quyết định thuộc về Lam, không nên đổi chỉ dựa trên bằng chứng này.
