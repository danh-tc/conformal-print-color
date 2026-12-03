# G3.1 — Chiều chuyển đổi ngược: F52→F51 và PC11→PC10

**Ngày chạy:** 03/12/2026. Cấu hình đúng như [pre-registration](G3_1_PREREG.md), commit trước khi chạy: q = 0,10, τ = 2, α = 0,10, N ∈ {100, 200}, A ∈ {0, 1, 50}, 5 model, 30 splits. Hai cấu hình kiểm chứng 500 splits đã đặt trước: F52→F51 A = 50 và PC11→PC10 A = 1. Code và hyperparameter giống G2 bản 2. Fit được dùng lại giữa các N, kết quả G2 tái lập đúng tới sai số 1e-15.
**Tái lập:** `python -I scripts/run_g2.py F52 F51`, `python -I scripts/run_g2.py PC11 PC10`, `python -I scripts/check_fdr_500.py F52 F51 50 poly lookup rbf gpr mlp`, `python -I scripts/check_fdr_500.py PC11 PC10 1 poly lookup rbf gpr mlp`, `python -I scripts/summarize_g2.py`.
Hai cặp đảo chiều kiểm tra độ ổn định theo chiều chuyển đổi, **không phải** external validation trên dataset mới.

## Trả lời ba câu hỏi

**1. Hiệu quả của cfBH có phụ thuộc chiều chuyển đổi không? Có, và khá rõ.**

| Cấu hình (500 splits) | Chiều thuận (G2) | Chiều ngược (G3.1) |
|---|---|---|
| Fogra, A = 50: R/1588 | F51→F52: 19,4–20,6% (oracle 62%) | **F52→F51: 29,2–31,4%** (oracle 70%) |
| APTEC, A = 1, GPR: R/1588 | PC10→PC11: 26,2 / 27,4% (oracle 67%) | **PC11→PC10: 22,3 / 20,5%** (oracle 64%) |

FDR ≤ q ở mọi cấu hình của cả hai chiều. Coverage 0,890–0,911 (danh nghĩa 0,900–0,901). Mức tiết kiệm đi theo oracle safe fraction của từng chiều, nên chiều "dễ" hơn cho kết quả tốt hơn. Ở A = 0 cả hai cặp và ở A = 1 trên Fogra, kết quả vẫn là fail (empty 87–100%).

**2. Lợi thế xếp hạng của GPR có lặp lại không? Có ở A = 1, nhưng nhỏ hơn nhiều. Không có ở A = 50.**

| Chênh lệch R/1588, GPR − lookup, cùng split (500 splits, CI 95%) | N = 100 | N = 200 |
|---|---|---|
| PC10→PC11, A = 1 (G2) | +8,1 [6,6; 9,5] | +11,3 [10,2; 12,3] |
| PC11→PC10, A = 1 | **+3,3 [1,6; 4,9]** | **+3,4 [2,1; 4,7]** |
| F52→F51, A = 50 | +0,3 [−0,6; 1,2] | +0,6 [−0,1; 1,2] |

- Ở PC11→PC10 A = 1, RBF gần bằng GPR (21,7 / 20,9%). Poly và MLP kém nhất (12,5–16,1%). Lợi thế có vẻ đến từ việc residual out-of-fold trên nguồn trơn (GPR, RBF), chứ không riêng GPR. G3.2 cần tách bạch điều này.
- Ở A = 50 thì không kỳ vọng có khác biệt: error model ở A = 50 fit trên 50 patch target, giống nhau cho mọi model nền.

**3. cfBH có tiếp tục vượt baseline CP không? Có, ở cả hai cặp.**

| 500 splits, GPR | cfBH: FDR / R/1588 | r_CP,norm < τ: FDR / R/1588 | Chênh lệch R (CI 95%) |
|---|---|---|---|
| F52→F51, A=50, N=100 | 0,082 / 0,314 | 0,081 / 0,149 | +16,5 [14,9; 18,1] |
| F52→F51, A=50, N=200 | 0,089 / 0,309 | 0,083 / 0,140 | +16,9 [15,6; 18,2] |
| PC11→PC10, A=1, N=100 | 0,089 / 0,223 | 0,010 / 0,024 | +19,9 [18,5; 21,4] |
| PC11→PC10, A=1, N=200 | 0,092 / 0,205 | 0,002 / 0,004 | +20,1 [19,0; 21,1] |

- Ở F52→F51 hai quy tắc có FDR gần bằng nhau (khoảng 0,08). Ở mức đó cfBH chọn được gấp đôi số patch. Đây là so sánh gần nhất với "cùng mức FDR" mà ta có cho tới nay.
- Ở PC11→PC10 A = 1 với lookup, poly, MLP, quy tắc r_CP,norm < τ có FDR 0,137–0,158, vượt q. Ở PC11→PC10 A = 0, MLP có r_CP,norm chấp nhận vài patch và tất cả đều sai (FDR = 1).
- Global CP radius là luật được ăn cả ngã về không: không chọn gì ở A ≤ 1 và trên Fogra.
- Luật thô r̂ < τ có FDR 0,20–0,96, trừ APTEC ở A = 50 (oracle 99%).

## Phát hiện thêm

- **Normalized CP hẹp hơn global CP ở 0/60 cấu hình** của chiều ngược (G2: 3/60). Error model vẫn chưa phản ánh đúng độ lớn sai số target. Không nên dùng normalized CP làm điểm nhấn.
- **Tỷ lệ empty vẫn đáng kể:** F52→F51 A = 50 có 12–24%. PC11→PC10 A = 1 với GPR có 0–12%, với lookup và poly có 43–54%.
- FDP P95 là 0,155–0,180. Bảo đảm chỉ dành cho kỳ vọng.

## Kết luận G3.1

- Cấu hình đạt R/1588 ≥ 20% với FDR ≤ q giờ có trên **cả bốn hướng** (500 splits).
  - Fogra, A = 50: chiều thuận sát ngưỡng (khoảng 20%), chiều ngược rõ ràng (khoảng 30%).
  - APTEC, A = 1, chỉ với model xếp hạng trơn (GPR hoặc RBF): chiều thuận 26–27%, chiều ngược 20,5–22,3% (sát ngưỡng).
- Đóng góp vững nhất qua bốn hướng là cfBH so với các quy tắc dựa trên CP radius: tiết kiệm nhiều hơn khoảng 17–20 điểm % ở FDR tương đương hoặc thấp hơn.
- "AI giúp xếp hạng" lặp lại theo chiều (dấu dương, CI không chứa 0), nhưng độ lớn giảm từ 8–11 xuống 3 điểm %, và RBF gần bằng GPR. Đây là giả thuyết cho G3.2, chưa phải kết luận.

## Bảng đầy đủ

`results/g2_summary.csv` (30 splits, cả bốn hướng). Dữ liệu gốc: `results/g2_runs_F52_F51.csv`, `results/g2_runs_PC11_PC10.csv`, `results/g2_fdr500_F52_F51_A50.csv`, `results/g2_fdr500_PC11_PC10_A1.csv`.
