# G3.3 — Feature ablation, so sánh ở cùng mức FDR, sensitivity

**Ngày chạy:** 04/12/2026. Theo [pre-registration](G3_3_PREREG.md) (commit ab4fc23 trước khi chạy). Runner commit 52ad447.
- 500 splits mỗi hướng (seed 30000–30499). Ô chính: A = 50 cho Fogra, A = 1 cho APTEC. Lab dự đoán cố định như G3.2.
- **Tái lập:** `OMP_NUM_THREADS=1 python -I scripts/run_g33.py SRC TGT 500` cho 4 hướng, rồi `python -I scripts/summarize_g33.py`.
- Tóm tắt: `results/g33_ablation_summary.csv`, `g33_matched_summary.csv`, `g33_nominal_summary.csv`, `g33_sens_summary.csv`.

**Làm rõ so với pre-registration:** ở ranker `cmyk_gpr`, CMYK/100 đưa thẳng vào GPR (không standardize) để trùng đúng `res_gpr` của G3.2, như pre-registration cũng yêu cầu. Đặc trưng màu thì được standardize.

## Kết luận ngắn

1. **Đặc trưng màu KHÔNG phải nguồn gốc của mức cải thiện ở G3.2.** Luật đặt trước không đạt ở ô nào. Ở APTEC A = 1, **ridge trên CMYK** học từ cùng residual chuyển domain cho kết quả tốt nhất: 34,2–38,6%, hơn ridge trên đặc trưng màu 1,2–1,6 điểm %. Mức tăng ở G3.2 đến từ việc **học xếp hạng từ residual chuyển đổi của họ giấy khác bằng một regressor trơn, ít tham số**, không đến từ biểu diễn màu.
2. **Ở cùng mức FDR, cfBH hơn rõ khi ranker yếu hoặc trung bình. Khi ranker mạnh, ưu thế nhỏ.**
   - Với `res_gpr` và `res_rbf`, cfBH cho mức tiết kiệm cao nhất ở FDR ≤ 0,10 ở cả 4 hướng.
   - Với ranker mạnh (`col_ridge`) trên APTEC, ngưỡng theo normalized CP đạt ngang hoặc hơn cfBH (ở FDR ≤ 0,05 hơn 0,2–4,5 điểm; ở FDR ≤ 0,10 kém 0,4–2,1 điểm). Tuy nhiên để chọn được α của normalized CP sao cho đạt mức FDR đó thì phải biết nhãn test. cfBH đạt được mức FDR mà không cần nhãn test.
3. **Luật plug-in** (chọn ngưỡng sao cho FDP trên tập calibration ≤ q, không hiệu chỉnh) **vượt q** ở Fogra với `col_ridge`: FDR 0,097–0,133, FDP P95 tới 0,52. Đây là minh họa trực tiếp cho giá trị của bảo đảm finite-sample.
4. **Sensitivity:**
   - FDR ≤ q ở cả 288 ô. Coverage đạt danh nghĩa ở mọi N.
   - τ = 1 gần như không chọn được gì (oracle 18–26%). τ = 3 cho mức tiết kiệm 62–94% ở q = 0,10.
   - N = 20 chủ yếu cho kết quả rỗng. **N = 50 đã đủ** ở APTEC với ranker chuyển domain: 33–36% R/1588 với ngân sách 51 phép đo.

## A. Feature ablation (q = 0,10, τ = 2; chênh lệch cùng split, CI 95%)

| Hướng | N | cmyk_ridge | col_ridge | cmyk_gpr | col_gpr | col − cmyk (ridge) | col − cmyk (GPR) |
|---|---|---:|---:|---:|---:|---|---|
| F51→F52 (A=50) | 100 | 20,1% | 20,3% | 21,4% | 16,9% | +0,2 [−1,5; 1,8] | **−4,6** [−6,3; −2,8] |
| | 200 | 19,5% | 20,0% | 20,9% | 16,0% | +0,5 [−0,8; 1,9] | **−4,8** [−6,3; −3,3] |
| F52→F51 (A=50) | 100 | 33,5% | 36,1% | 32,5% | 28,0% | **+2,7** [0,9; 4,5] | **−4,5** [−6,7; −2,3] |
| | 200 | 32,7% | 34,6% | 30,8% | 27,6% | **+1,9** [0,4; 3,5] | **−3,3** [−5,1; −1,5] |
| PC10→PC11 (A=1) | 100 | **38,6%** | 37,2% | 31,7% | 33,7% | **−1,3** [−1,7; −1,0] | **+2,1** [1,3; 2,8] |
| | 200 | **36,7%** | 35,5% | 30,2% | 32,3% | **−1,2** [−1,4; −0,9] | **+2,1** [1,7; 2,5] |
| PC11→PC10 (A=1) | 100 | **36,0%** | 34,5% | 28,1% | 29,1% | **−1,6** [−1,9; −1,2] | **+1,0** [0,3; 1,7] |
| | 200 | **34,2%** | 32,8% | 27,8% | 28,5% | **−1,4** [−1,6; −1,2] | **+0,7** [0,3; 1,0] |

FDR ≤ q + 2 SE ở mọi ô (0,067–0,097). Luật "đặc trưng màu đóng góp" yêu cầu cả hai chênh lệch dương, và không đạt ở ô nào.

Ở APTEC A = 1, cả bốn ranker đều học từ residual của Fogra, và cả bốn đều vượt `res_gpr` của G3.2 (21–28%). Nghĩa là thông tin hữu ích nằm ở **dữ liệu huấn luyện chuyển domain**. Regressor ít tham số (ridge bậc 2) dùng thông tin đó tốt hơn GPR.

## B. So sánh ở cùng mức FDR (envelope: R/1588 lớn nhất trên lưới với FDR trung bình ≤ f)

| Hướng | Ranker | N | f | cfBH | naive | cpnorm | plugin | cfBH − tốt nhất |
|---|---|---|---|---:|---:|---:|---:|---:|
| F51→F52 | res_gpr | 100 / 200 | 0,10 | 21,4 / 20,9 | 9,1 / 8,5 | 9,4 / 8,7 | 17,4 / 14,8 | +4,0 / +6,1 |
| | res_rbf | 100 / 200 | 0,10 | 23,2 / 23,4 | 19,9 / 18,5 | 11,3 / 10,7 | 20,9 / 18,7 | +2,3 / +4,7 |
| | col_ridge | 100 / 200 | 0,10 | 20,3 / 20,0 | 0,5 / 0,5 | 0,9 / 0,8 | 0,0 / 4,5 | +19,4 / +15,6 |
| F52→F51 | res_gpr | 100 / 200 | 0,10 | 32,5 / 30,8 | 13,6 / 12,6 | 14,3 / 13,2 | 26,2 / 21,8 | +6,3 / +9,1 |
| | res_rbf | 100 / 200 | 0,10 | 36,4 / 36,0 | 28,6 / 26,6 | 18,6 / 17,5 | 33,5 / 30,6 | +2,9 / +5,4 |
| | col_ridge | 100 / 200 | 0,10 | 36,1 / 34,6 | 30,3 / 28,2 | 21,5 / 20,1 | 19,2 / 31,0 | +5,9 / +3,6 |
| PC10→PC11 | res_gpr | 100 / 200 | 0,10 | 27,1 / 28,3 | 0 / 0 | 4,0 / 0,7 | 1,1 / 0 | +23,1 / +27,6 |
| | col_ridge | 100 / 200 | 0,05 | 26,3 / 26,7 | 21,1 / 19,7 | **28,6 / 26,8** | 21,1 / 19,7 | −2,3 / −0,2 |
| | col_ridge | 100 / 200 | 0,10 | 37,2 / 35,5 | 21,1 / 19,7 | 35,5 / 33,3 | 21,1 / 19,7 | +1,7 / +2,1 |
| PC11→PC10 | res_gpr | 100 / 200 | 0,10 | 22,3 / 20,5 | 0 / 0 | 2,7 / 0,4 | 12,7 / 4,7 | +9,6 / +15,8 |
| | col_ridge | 100 / 200 | 0,05 | 23,1 / 25,0 | 23,1 / 21,6 | **27,6 / 25,8** | 23,1 / 21,6 | −4,5 / −0,9 |
| | col_ridge | 100 / 200 | 0,10 | 34,5 / 32,8 | 23,1 / 21,6 | 34,1 / 32,1 | 23,1 / 21,6 | +0,4 / +0,8 |

Đơn vị: % của 1588. Bảng đầy đủ (gồm `res_rbf` trên APTEC, f = 0,05, và CI bootstrap) ở `g33_matched_summary.csv`. Envelope chỉ là cấu trúc để đánh giá: nó dùng nhãn test để đặt các phương pháp lên cùng một trục FDR. Không phương pháp nào chọn tham số bằng nhãn test. CI bootstrap của envelope khá thô vì lưới rời rạc, nên chỉ đọc theo hướng định tính.

### Ở q = 0,10 danh nghĩa: cfBH so với plug-in (cùng thông tin, không có bảo đảm)

| Hướng, ranker | N | cfBH: FDR / P95 / R | plugin: FDR / P95 / R |
|---|---|---|---|
| F51→F52, col_ridge | 100 | 0,067 / 0,18 / 20,3% | **0,133** / 0,52 / 20,6% |
| | 200 | 0,075 / 0,17 / 20,0% | **0,117** / 0,40 / 18,0% |
| F52→F51, col_ridge | 100 | 0,083 / 0,17 / 36,1% | **0,114** / 0,25 / 35,4% |
| F52→F51, res_gpr | 100 | 0,084 / 0,17 / 32,5% | 0,085 / 0,18 / 26,2% |
| PC10→PC11, col_ridge | 100 | 0,092 / 0,17 / 37,2% | 0,006 / 0,01 / 21,1% |
| PC11→PC10, col_ridge | 100 | 0,091 / 0,17 / 34,5% | 0,015 / 0,02 / 23,1% |

Plug-in hoặc vượt q (Fogra), hoặc quá bảo thủ (APTEC, do lưới ngưỡng thô). cfBH ở sát q từ phía dưới trong mọi trường hợp.

## C. Sensitivity (cfBH; 500 splits; xem `g33_sens_summary.csv`)

- **FDR ≤ q ở cả 288 ô** (cao nhất 0,197 tại q = 0,20).
- **Coverage:** α = 0,10 cho 0,901–0,906, α = 0,05 cho 0,950–0,961 ở mọi N. Ở N = 20 coverage hơi dư (k = N).
- **τ:** oracle safe fraction là 18–26% với τ = 1, 62–71% với τ = 2, 82–93% với τ = 3. Với q = 0,10 và N = 100, R/1588 gần 0 ở τ = 1. Ở τ = 3, Fogra đạt 65–82% và APTEC đạt 90–93%.
- **N ở τ = 2, q = 0,10, R/1588 với col_ridge (empty):**

| Hướng | N = 20 | N = 50 | N = 100 | N = 200 |
|---|---|---|---|---|
| F51→F52 | 12,9% (78%) | 20,5% (50%) | 20,3% (41%) | 20,0% (30%) |
| F52→F51 | 23,9% (63%) | 34,3% (34%) | 36,1% (21%) | 34,6% (15%) |
| PC10→PC11 | 15,9% (72%) | 36,0% (3%) | 37,2% (0%) | 35,5% (0%) |
| PC11→PC10 | 13,4% (76%) | 33,3% (5%) | 34,5% (0%) | 32,8% (0%) |

- Ở N = 20 và q = 0,05, cfBH gần như luôn rỗng (empty 99–100%), đúng với giới hạn R_min ở G1.
- Trên APTEC, N = 50 đã cho gần hết lợi ích. Ngân sách 51 phép đo (giấy trắng + 50) mang lại 33–36% tiết kiệm tiềm năng.
- Các giá trị (q, τ) ở đây chỉ để mô tả. Bảo đảm không áp dụng nếu chọn (q, τ) sau khi nhìn kết quả.

## Hệ quả cho paper

- Đóng góp vững nhất hiện có: **cfBH cho quyết định Accept/Measure với FDR được kiểm soát mà không cần nhãn test**. Plug-in vượt q. Normalized CP chỉ ngang được cfBH nếu chọn α bằng nhãn test.
- Đóng góp "AI": **học xếp hạng độ tin cậy từ residual chuyển đổi giữa các họ vật liệu in** (không dùng nhãn của target). Ở APTEC A = 1, cách này tăng R/1588 từ 21–28% lên 34–39%. Lợi ích nằm ở dữ liệu chuyển domain, **không** ở đặc trưng màu, cũng không ở GPR.
- Không nên tuyên bố "colour-aware features" là đóng góp. Dữ liệu G3.3 phản bác điều đó ở APTEC.
- Chỉ có hai họ vật liệu, nên chuyển giao Fogra ↔ APTEC mới là một cặp kiểm chéo. Cần thêm dataset độc lập trước khi tổng quát hóa.
