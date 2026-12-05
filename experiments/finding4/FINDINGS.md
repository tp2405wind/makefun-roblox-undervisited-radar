# Finding 4 — Missing Candidate Group (active 5–6 ngày): verdict CONFIRMED

**Khoảng trống:** baseline steady cần `active >= 7`, launch cần `active <= 4` →
game có active 5–6 ngày **không bao giờ được xét** ở tier nào.

Challengers (file độc lập, còn lại = baseline y hệt):
- `f4a_active5.py` — mở steady tier xuống `active >= 5`, giữ nguyên
  slope>0.07, R²>0.6, prediction ≥ 150.000 (merged ranking với steady).
- `f4b_midtier.py` — tier trung gian cho active 5–6: R² ≥ 0.7, prediction
  ≥ 200.000 (cao hơn), xếp **sau** steady, trước launch.
- `f4c_active5_r2strict.py` — mở xuống `active >= 5` nhưng R² nghiêm ngặt
  hơn cho tier 5–6: R² ≥ 0.75 (R² ≥ 0.6 giữ nguyên cho active ≥ 7).
  Đây là đúng đề xuất "R² nghiêm ngặt hơn (0.75)" trong task.

## (a) Kiểm chứng trên 13 dev cases — khoảng trống có thật, hại đúng 1 game

- Eligible game có active 5–6: **70 game** (p01: 3, p02: 5, p03: 6, p04: 5,
  p05: 3, p06: 8, p07: 6, p08: 3, p09: 9, p10: 9, p11: 7, p12: 6).
- Trong đó là **breakout thật: 1 game** (1/70; 1/69 tổng BO).
- Bỏ qua điều kiện active, **43/70 game pass test steady** (slope>0.07,
  R²>0.6). Nhưng đa số là false steady: raw slope của game trẻ bị thổi phồng
  bởi leading zeros (9 số 0 rồi mới tăng), trong khi rel-slope (log-slope
  trên released days, thước đo tăng trưởng thật) ≤ 0 ở hầu hết — prediction
  của chúng chỉ 2.5k–87k. Đây là lý do không thể mở tier một cách mù quáng:
  test raw-slope/R² không đáng tin ở game 5–6 ngày, chính prediction (dựa
  trên rel-slope) mới là bộ lọc thật.
- **Game duy nhất bị hại: p06 `g13643`.**

  | Field | Giá trị |
  |---|---|
  | active / days_since_release | 5 / 5 |
  | daily_visits | (5 ngày tăng steady, xem input p06) |
  | raw slope / R² | 109.3 / 0.71 |
  | rel-slope (log, released days) | 0.107 (> 0.09 = fast) |
  | prediction (công thức baseline) | **348.084** |
  | favorites rate / session | 12.1% / 26.6 phút |
  | visits tại snapshot / outcome 30 ngày | 5.271 / **117.618 (BO)** |

  Nó mạnh trên **mọi trục**: slope, R², rel-slope, fav, session, prediction
  cao thứ nhì p06. Trong 43 game 5–6 ngày pass slope/R², nó là game **duy
  nhất** có prediction ≥ 150.000 (cao thứ hai chỉ 87.721). Baseline bỏ qua
  nó hoàn toàn.

## (b) Synthetic targeted: clone g13643 vào tuần breakout p04

Background p04 (5 BO, baseline 0.5087 một mình); inject clone của g13643
với id mới `g90002`, truth = 5 BO p04 + clone:

| Candidate | Score (truth 6 BO) | Clone được pick? | Rank |
|---|---|---|---|
| baseline | 0.4539 | Không | — |
| f4a_active5 | **0.6238** | Có | 2 |
| f4b_midtier | 0.5710 | Có | 5 |
| f4c (R² 0.75) | 0.4539 | Không | — |

(Baseline 0.4539 < 0.5087 p04-alone vì truth tăng lên 6 BO làm mẫu số lớn
hơn trong khi clone bị miss — đúng cơ chế của nDCG.)

## (c) Challenger trên dev (`eval_fast.py`)

| Challenger | Dev points | Mean raw | Thay đổi |
|---|---|---|---|
| baseline | 100/100 | 0.7051 | — |
| f4a_active5 | 100/100 | **0.7112** | p06 0.5399→**0.6188**: g13643 pick ở **rank 2**, TP 3→4, 8 picks |
| f4b_midtier | 100/100 | 0.7056 | p06 0.5399→0.5462: g13643 rank 6, đẩy launch `g75302` (cũng là BO) ra khỏi list → TP không đổi |
| f4c (R² 0.75) | 100/100 | 0.7051 | **identical với baseline** — g13643 có R² = 0.71 < 0.75 nên vẫn bị loại |

- **F4-A là pick mới duy nhất trên cả 13 cases: chỉ g13643.** Không case
  nào khác thay đổi (không thêm FP nào). Side effect: ở p06, steady_count
  27→32 làm cap tăng 7→10 (picks 7→8) — trên dev side effect này có lợi,
  nhưng về nguyên tắc việc mở tier làm phồng steady_count và có thể thêm FP
  ở tuần khác; trên dev không xảy ra.
- **F4-B yếu hơn F4-A** ở chính case duy nhất này: xếp mid-tier sau steady
  đẩy g13643 xuống rank 6, và vì cap 7, nó chiếm chỗ của 1 launch BO
  (g75302) thay vì chiếm chỗ của 1 false pick. Merged ranking (F4-A) tốt
  hơn tier tách biệt khi prediction của mid-tier game cao (348k, cao thứ
  nhì p06).
- **F4-C (R² ≥ 0.75) bị refuted như một fix:** R² của case thật duy nhất là
  0.71. Ngưỡng R² 0.75 được chọn mà không nhìn vào case cần cứu. (Lưu ý:
  một bản draft F4-C đầu tiên đã tăng R² lên 0.75 cho **mọi** steady tier
  chứ không chỉ tier 5–6 — bản đó cho 84/100, p01 0 pick (0.0000) — đã bỏ;
  bản đúng trong thư mục chỉ siết R² ở tier 5–6.)
- Synthetic sweep 48 tuần: F4-A/B/C **identical với baseline (23/48)** —
  generator của tôi gần như không sinh ra game 5–6 ngày breakout với
  pred ≥ 150k (launch level thấp), nên sweep không phân biệt được các
  challenger này. Xem giới hạn trong `synth-README.md`. Kết luận dựa vào
  dev + injection, không dựa vào sweep.

## Verdict: CONFIRMED

- **Khoảng trống 5–6 ngày có thật:** 70 game eligible rơi vào đó, 43 pass
  test steady nếu bỏ điều kiện active.
- **Có hại, nhưng hại đúng 1 game trên dev:** p06 g13643 — breakout thật,
  mạnh trên mọi signal, prediction 348k, baseline miss hoàn toàn. Đó là
  1/69 BO (1,5%), 1/13 cases.
- **Fix F4-A hiệu quả và không tốn gì trên dev:** 100/100 điểm, mean raw
  +0.006, p06 +0.079, không thêm FP nào; injection synthetic +0.17
  (0.454→0.624). F4-B cũng fix được nhưng yếu hơn do thứ hạng; F4-C
  (R² 0.75) không fix được case thật.
- **Caveat:** bằng chứng chỉ là n=1 case. Giá trị kỳ vọng trên hidden là
  nhỏ (nếu ~1,5% BO là game 5–6 ngày đủ mạnh thì mỗi hidden test kỳ vọng
  thêm < 0,1 pick đúng), nhưng chi phí đo được trên dev bằng 0 và cơ chế
  (cùng công thức prediction, cùng ngưỡng 150k) là sound — không phải tune
  noise mà là lấp một lỗ logic trong phân tier theo tuổi. Đây là challenger
  duy nhất trong 3 finding có cải thiện đo được trên dev mà không trade-off
  điểm nào. Khuyến nghị: F4-A đáng adopt nhất trong các challenger đã test
  (quyết định cuối thuộc về Lam; nếu adopt thì phải rebuild trong recorded
  session, không submit code từ turn review này).
