# G3.2 — Ablation phương pháp xếp hạng (Lab dự đoán cố định)

**Ngày chạy:** 04/12/2026. Cấu hình đúng như [pre-registration](G3_2_PREREG.md), commit trước khi chạy (e85e6fb). Code commit trước khi chạy đủ (98118d3).
- 500 splits mỗi hướng (seed 20000–20499), 4 hướng, A ∈ {0, 1, 50}, N ∈ {100, 200}, q = 0,10, τ = 2.
- Lab dự đoán giống nhau cho mọi ranker: source lookup, cộng hiệu chỉnh giấy trắng ở A = 1, cộng residual ridge ở A = 50. Cùng split cho mọi ranker.

**Tái lập:** `OMP_NUM_THREADS=1 python -I scripts/run_g32.py SRC TGT 500` cho từng hướng, rồi `python -I scripts/summarize_g32.py`. Bảng đầy đủ ở `results/g32_summary.csv`.

## Kết luận

**Theo luật đã đặt trước, chưa đủ để tuyên bố đóng góp chuyên biệt cho màu in.** Luật yêu cầu ranker cải thiện ở ít nhất 3/4 hướng với **cả hai** N. Ranker `colour` đạt 3/4 ở N = 100 nhưng chỉ 2/4 ở N = 200. Kết quả là **hỗn hợp, nhưng có một tín hiệu mạnh**:

- **APTEC, A = 1:** `colour` vượt `res_gpr` rất rõ ở cả hai hướng và cả hai N: +7,2 đến +12,0 điểm %. R/1588 đạt 32,5–36,2%, empty 0%, FDR ≤ 0,093. `xd` cũng vượt nhưng ít hơn (+1,8 đến +6,0).
- **Fogra, A = 50:** `colour` không hơn ở F51→F52, và chỉ hơn ở F52→F51 khi N = 100 (+3,1). Ranker thắng ở đây là `res_rbf` (+2,5 đến +4,6, cả hai hướng, cả hai N). `xd` và `xd_adapt` kém hẳn (−7 đến −20).
- **A = 0:** không ranker nào chọn được patch (R/1588 = 0 ở mọi ô). Zero-shot vẫn không dùng được.
- **FDR ≤ q ở mọi ranker và mọi ô** (lớn nhất 0,093). Ranker `random` cũng giữ FDR nhưng gần như không chọn gì. Đây là sàn như dự kiến.

## Endpoint chính (500 splits, chênh lệch R/1588 so với `res_gpr`, cùng split, CI 95%)

| Hướng, ô chính | N | `res_gpr` R/1588 | `colour` | `xd` | `res_rbf` | `res_poly` | `xd_adapt` | `random` |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| F51→F52, A=50 | 100 | 18,7% | −0,3 [−1,9; 1,4] | −16,2 | **+2,6** [1,2; 4,1] | −0,8 | −8,9 | −18,3 |
| | 200 | 19,1% | −0,8 [−2,3; 0,6] | −16,9 | **+2,5** [1,3; 3,8] | −1,5 | −8,0 | −19,0 |
| F52→F51, A=50 | 100 | 29,4% | **+3,1** [1,0; 5,1] | −18,8 | **+4,6** [2,8; 6,4] | +1,9 [−0,0; 3,8] | −7,3 | −27,6 |
| | 200 | 30,0% | +1,8 [−0,0; 3,6] | −20,3 | **+3,0** [1,5; 4,6] | +0,1 | −8,2 | −29,3 |
| PC10→PC11, A=1 | 100 | 26,6% | **+9,7** [8,0; 11,4] | **+3,6** [1,8; 5,5] | −9,2 | −9,7 | — | −26,0 |
| | 200 | 27,7% | **+7,2** [6,1; 8,4] | **+1,8** [0,6; 3,0] | −12,8 | −11,8 | — | −27,2 |
| PC11→PC10, A=1 | 100 | 21,8% | **+12,0** [10,4; 13,5] | **+5,9** [4,1; 7,6] | −0,7 [−2,3; 0,8] | −3,2 | — | −21,5 |
| | 200 | 21,4% | **+11,1** [9,9; 12,2] | **+6,0** [4,9; 7,2] | −0,2 [−1,4; 1,1] | −3,8 | — | −21,2 |

Đậm = "cải thiện" theo luật đã đặt trước: CI không chứa 0 và FDR ≤ q + 2 SE. `xd_adapt` chỉ định nghĩa cho A = 50.

### Chi tiết của `colour` ở ô chính

| Hướng | N | FDR | FDP P95 | R/1588 | Empty | Power |
|---|---|---:|---:|---:|---:|---:|
| F51→F52, A=50 | 100 / 200 | 0,062 / 0,070 | 0,176 / 0,173 | 18,4 / 18,3% | 43 / 34% | 0,28 / 0,30 |
| F52→F51, A=50 | 100 / 200 | 0,075 / 0,081 | 0,169 / 0,154 | 32,5 / 31,8% | 26 / 20% | 0,44 / 0,47 |
| PC10→PC11, A=1 | 100 / 200 | 0,086 / 0,093 | 0,163 / 0,152 | **36,2 / 34,9%** | 0 / 0% | 0,52 / 0,54 |
| PC11→PC10, A=1 | 100 / 200 | 0,087 / 0,093 | 0,171 / 0,154 | **33,8 / 32,5%** | 0 / 0% | 0,51 / 0,53 |

## Diễn giải

1. **Ở A = 1, xếp hạng theo đặc trưng màu học từ dữ liệu chuyển domain của họ giấy khác là tốt nhất.** `colour` ở A = 1 là ridge bậc 2 trên L*, C*, a*, b*, TAC, học từ residual chuyển domain của **Fogra** để xếp hạng patch cho **APTEC** (không dùng nhãn nào của cặp đang đánh giá).
   - Nó vượt cả `xd`, là ranker học từ cùng residual đó nhưng dùng đầu vào CMYK với GPR.
   - Cách hiểu hợp lý: "vùng màu nào khó chuyển đổi" (tối, nhiều mực, chroma cao) có tính chất chung giữa các họ giấy khi biểu diễn bằng đặc trưng màu. Biểu diễn bằng CMYK thì tính chất này yếu hơn.
   - Đây là kết quả có ý nghĩa chuyên ngành nhất cho tới nay. Nó cũng sạch về leakage: chỉ dùng dữ liệu của họ giấy khác.
2. **Ở A = 50 thì 50 patch target là thông tin quan trọng nhất.** Các prior chuyển domain (`xd`, `xd_adapt`) làm hại. `colour` học trên chỉ 50 điểm thì không ổn định. RBF trơn (smoothing 1,0) trên 50 residual cho xếp hạng tốt hơn GPR một chút nhưng ổn định ở cả hai hướng Fogra.
3. **Lợi thế "GPR" ở G2 thực chất là lợi thế của residual nguồn trơn**, và nó phụ thuộc hướng. Ở A = 1, `res_rbf` gần bằng `res_gpr` trên PC11→PC10 (khớp với tính toán của bạn: −0,7 và −0,2 điểm %), nhưng kém xa trên PC10→PC11 (−9 đến −13). Không nên xây dựng novelty trên kiến trúc GPR.
4. **Normalized CP:** hẹp hơn global CP ở 10/152 ô (chủ yếu `res_rbf` ở A = 50). Với `colour` và `xd` ở A = 1, normalized CP rộng hơn global (4,2–4,8 so với 2,8–3,0). Ranker tốt cho cfBH chưa chắc tốt cho bán kính.

## Hạn chế

- Luật claim đặt trước **không đạt** (N = 200: 2/4 hướng). Kết luận "colour ranking tốt hơn" chỉ đứng vững cho APTEC ở A = 1.
- Ở A = 1, `colour` của APTEC học từ Fogra và ngược lại. Với chỉ hai họ giấy, đây là một phép kiểm chéo duy nhất, chưa phải external validation.
- Fogra ở A = 1 vẫn gần như không chọn được gì (oracle 18%). Mức tăng của `colour` ở đây (+0,3 đến +2,9) không có ý nghĩa thực tế.
- Mọi so sánh là ở cùng mức q, không phải cùng mức FDR thực nghiệm (việc của G3.3).

## Gợi ý cho bước sau (thăm dò, không thuộc pre-registration này)

- Ở A = 50: kết hợp đặc trưng màu học từ chuyển domain với 50 residual target (ví dụ prior `colour` cộng hiệu chỉnh RBF). Nếu làm, cần pre-register như một phương pháp mới.
- G3.3: so cfBH + `colour` với các baseline tại cùng mức FDR thực nghiệm.
