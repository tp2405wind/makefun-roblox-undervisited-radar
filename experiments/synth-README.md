# synth-README — Synthetic snapshot generator (`synth.py`)

Generator tạo snapshot mô phỏng theo RULES.txt ("How the snapshots are made"):
4 loại tuần (quiet/normal/viral/no-breakout), 5 archetype
(launch / steady grower / 1-day spike / fading / flat), platform drift theo
loại tuần, staying power thể hiện nhiễu qua favorites share + session length,
một vài game flat chỉ bắt đầu tăng sau snapshot (late riser), và 30 ngày sau
được mô phỏng để có ground-truth breakout (visits + 30 ngày ≥ 100.000, chỉ
game eligible). Snapshot được giữ lại chỉ khi số breakout nằm trong khoảng
của loại tuần (rejection sampling — đúng như RULES mô tả simulation thật làm).

Seed cố định, deterministic (`random.Random(seed)`; sweep dùng
`seed0 + kind_index*1000 + i`).

## Tham số đã fit từ 13 dev cases (ex1 + p01–p12)

| Tham số | Giá trị | Nguồn |
|---|---|---|
| Số game/snapshot | randint(270, 335) | dev: 269–337 |
| Tỉ lệ game established (visits ≥ 25.000) | 0.35 | RULES "~1/3"; dev: 0.33–0.37 |
| Archetype shares (eligible) theo loại tuần | xem `SHARES` trong code | phân loại dev: launch active≤4; steady raw-slope>0.07 & R²>0.6; spike max≥3×median & last-day≤0.5×max; fading slope<−0.05; còn lại flat. VD quiet: launch .13 / steady .13 / spike .08 / fading .43 / flat .23; viral: .11 / .27 / .09 / .13 / .41; nobreak: .13 / .05 / .08 / .50 / .23 |
| Breakout range | quiet 2–4, normal 4–8, viral 11–18, nobreak 0 | RULES.txt |
| Platform drift (log/ngày, cộng vào future) | quiet −0.002, normal +0.005, viral +0.030, nobreak −0.014 | log-slope của established games mỗi dev case: viral +0.019..+0.043, normal −0.006..+0.017, quiet +0.003..+0.013, nobreak −0.018..−0.011 (lấy midpoint, làm tròn) |
| Week-type shift của log-growth | quiet −0.03, normal +0.015, viral +0.01, nobreak −0.10 | fit để P(rel-slope>0.09 \| steady passer) khớp dev: quiet ~0.35, normal ~0.72, viral ~0.70, nobreak ~0.0 |
| Log-growth theo archetype (mean, sd) | steady (0.10, 0.05), launch (0.00, 0.12), spike (0.05, 0.08), fading (−0.03, 0.02), flat (0.01, 0.02) | median rel-slope dev: steady 0.098, fading −0.026, flat 0.014, launch 0.0 |
| Last-3-days level (median) | launch 264, steady 226, spike 328, fading 65, flat 79 | median last3 dev theo archetype (phân loại như trên) |
| days_since_release | launch 1–4, steady 7–60, spike 14–200, fading/flat 14–400 (log-uniform) | median/p90 dev: launch med 3, steady med 20 / p90 41, fading med 54, flat med 62 |
| Noise ngày (multiplicative lognormal) | steady 0.15, launch 0.25, spike 0.20, fading 0.30, flat 0.35 | hiệu chỉnh để phân phối R² khớp dev (eligible active≥7: median R² 0.27, 27% > 0.6) |
| Level spread | lognormal sigma 1.0 quanh median trên | dev breakout là game HIGH-level (last3 ~1000+); sigma 0.7 không tạo đủ đuôi level cao, AUC(pred BO vs non-BO) chỉ 0.674 so với dev 0.930 |
| Future: growth persistence | launch 0.30, steady 0.60, fading/flat 0.60, spike −0.25/ngày | hiệu chỉnh để số breakout rơi vào khoảng RULES; không có decay thì quiet week cũng ra 6–21 breakout (dev: 2–4) |
| Future noise | lognormal sd 0.15/ngày | đoán (xem dưới) |
| Late riser | P=0.025 với flat game, slope 0.10 từ ngày ~5 | RULES: "a few games are flat at the snapshot and start rising only within the 30 days"; dev: flat BO 6/245 ở viral (~2.4%) |
| Favorites / session | fav ~ N(0.055, 0.035) clip [0.005, 0.35]; sess ~ N(13.5, 5) clip [2, 30]; game breakout được +fav tới 0.03, +sess tới 4.0 | median dev gần như giống nhau giữa các archetype (fav ~0.05, sess ~13) nên signal nằm ở đuôi; phần boost là ĐOÁN (xem dưới) |

## Cái gì chỉ là phỏng đoán (không fit được từ dev)

- **Chiều nhân quả của favorites/session.** RULES nói staying power *gây ra*
  future tốt. Generator làm ngược: future được mô phỏng độc lập với
  fav/session, rồi game nào breakout thì được boost fav/session sau. Tương
  quan tạo ra là tương tự, nhưng cơ chế thì không. Đừng dùng generator để
  kết luận về giá trị của fav/session features.
- **Persistence (0.6 steady) và future noise (0.15).** Không quan sát được
  trực tiếp từ snapshot; chỉ hiệu chỉnh gián tiếp qua số breakout và AUC.
- **Late-riser rate/slope, spike shape, visits của game cũ** (`visits =
  sum14 × U(2,8)`, rồi rescale để ép eligibility class): phỏng đoán cho
  giống hình dạng dev, không có ground truth riêng.
- **Drift trong `_daily_series`.** Snapshot series là linear ramp có độ dốc
  nối với cùng `growth` của future (qua `a = exp(−13·g)` + jitter
  lognormal 0.35) — một lựa chọn thiết kế để rel-slope trong snapshot tương
  quan với future; hệ số jitter là đoán.

## Kiểm chứng độ khớp (sau hiệu chỉnh cuối)

| Chỉ số | Dev | Synthetic (3 mẫu/loại) |
|---|---|---|
| steady / fast | p01 18/5, p04 31/21, p07 41/30, p10 5/0 | quiet 22–33 / 6–12, normal 42–47 / 18–26, viral 51–62 / 26–34, nobreak 3–13 / 0–1 |
| BO counts (trước rejection) | quiet 2–4, normal 4–8, viral 11–18, nobreak 0 | quiet 0–3, normal 1–9, viral 10–20, nobreak 0–1 |
| AUC(prediction BO vs non-BO, steady cand.) | 0.930 | 0.773 |
| Baseline sweep 48 tuần (12/loại, bar 0.4) | 13/13 dev (100/100) | 23/48: quiet 2/12 (raw 0.17), normal 1/12 (0.23), viral 8/12 (0.42), nobreak 12/12 (1.0) |

## Giới hạn — đọc trước khi dùng số synthetic

1. **Synthetic khó hơn dev** (baseline raw 0.17–0.42 trên tuần breakout
   synthetic vs 0.49–0.79 trên dev; AUC 0.77 vs 0.93). Số pass tuyệt đối
   trên synthetic KHÔNG so được với dev hay hidden; chỉ so sánh TƯƠNG ĐỐI
   giữa các challenger trên cùng 48 tuần synthetic.
2. **Steady counts synthetic cao hơn dev ~1.3×** ở normal/viral; quiet BO
   hơi thấp (0–3 vs 2–4) nên rejection sampling phải thử nhiều lần.
3. **Game 5–6 ngày trong generator gần như không bao giờ breakout với
   pred ≥ 150k** (launch level thấp) — sweep synthetic không phân biệt được
   các challenger Finding 4 (F4-A/B/C ≡ baseline trên cả 48 tuần). Kết luận
   Finding 4 dựa vào dev + targeted injection, không dựa vào sweep.
4. **Drift (median raw slope) không khớp dev ở nobreak:** dev nobreak
   −1.18..−1.85, synthetic nobreak −0.22..+0.28. Hậu quả: challenger
   F1-D (gate theo drift < −0.5) trên synthetic ≡ bỏ gate (xem
   `finding1/FINDINGS.md`). Đây là bằng chứng drift threshold −0.5 chỉ là
   artifact của 13 dev cases, không transfer được.
5. **Synthetic ≠ hidden.** Hidden simulation có tham số thật không biết;
   generator này fit từ 13 cases với nhiều phỏng đoán. Mọi kết luận
   synthetic chỉ là plausibility/stability, không phải bằng chứng về
   hidden score.

## Sử dụng

```bash
python3 synth.py --week quiet --seed 1 --out /tmp/synth-q1.json  # + .truth.json
python3 synth.py --sweep ../main.py --n 12   # 12 snapshot/loại, bar 0.4
```
