# G2 — Proof of concept: kết quả Gate 2 (bản 2, sau review)

**Ngày chạy:** 03/12/2026 · **Cấu hình:** q = 0,10, τ = 2 (chấp nhận khi ΔE00 < 2), α = 0,10, N ∈ {100, 200}, A ∈ {0, 1, 50}, 30 random splits, CPU. Kiểm tra thêm 500 splits cho hai cấu hình quyết định gate.
**Cặp:** F51→F52 (coated → uncoated), PC10→PC11 (cardboard → CCNB).
**Tái lập:** `python -I -m pytest -q tests` (39 test), `python -I scripts/run_g2.py F51 F52`, `python -I scripts/run_g2.py PC10 PC11`, `python -I scripts/summarize_g2.py`, `python -I scripts/check_fdr_500.py PC10 PC11 1 poly lookup gpr`, `python -I scripts/check_fdr_500.py F51 F52 50 poly lookup rbf gpr mlp`. Nên đặt `OMP_NUM_THREADS=1` khi chạy song song.

> **Bản 2 khác bản 1 thế nào.** Bản 2 sửa 5 điểm của review trước G3 (xem cuối báo cáo). Việc tách random stream làm thay đổi các split, nên mọi con số 30-split đều thay đổi theo. Thay đổi lớn nhất: với 500 splits, F51→F52 ở A = 50 chỉ đạt **R/1588 ≈ 19,4–20,6%**, đúng sát ngưỡng 20%. Con số 23–26% ở bản 1 là do nhiễu của 30 splits.

## Kết luận

**Gate 2: đạt rõ trên PC10→PC11; F51→F52 nằm đúng tại ngưỡng.** Coverage và FDR đạt ở mọi cấu hình, không có leakage.

| Tiêu chí | F51→F52 | PC10→PC11 |
|---|---|---|
| Coverage ≈ danh nghĩa (0,900–0,901) | ✓ 0,894–0,904 | ✓ 0,893–0,907 |
| FDR ≤ q | ✓ cfBH ≤ 0,086 | ✓ cfBH ≤ 0,094 |
| R/1588 ≥ 20% | **Sát ngưỡng.** Chỉ có ở A = 50: 500 splits cho 19,4–20,6% (± 0,8), empty 21–33% | ✓ **A = 1 + GPR**: 26,2% (N = 100) và 27,4% (N = 200) với 500 splits; A = 50: 84–91% |
| Không leakage | ✓ | ✓ |
| Oracle safe fraction (test) | A=0: 4%, A=1: 18%, A=50: 62–63% | A=0: 23%, A=1: 67%, A=50: 99% |

FDR bằng 0 khi không chọn được patch nào không được tính là thành công. A = 0 (cả hai cặp) và A = 1 (F51→F52) đều có tỷ lệ empty 97–100%, nên là **fail**.

### 500 splits (seed 10000–10499, không trùng 30 split chính)

| Cặp, A | N | Model | FDR (± SE) | FDP P95 | R/1588 | Empty | Power | r_CP<τ: FDR / R | Luật thô FDR |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| PC10→PC11, A=1 | 100 | GPR | 0,086 ± 0,002 | 0,175 | **0,262** | 0,210 | — | 0,014 / 0,038 | 0,33 |
| | 100 | lookup | 0,077 ± 0,003 | 0,179 | 0,181 | 0,402 | — | 0,145 / 0,165 | 0,33 |
| | 100 | poly | 0,077 ± 0,003 | 0,175 | 0,189 | 0,400 | — | 0,145 / 0,171 | 0,33 |
| | 200 | GPR | 0,094 ± 0,002 | 0,150 | **0,274** | 0,000 | — | 0,007 / 0,017 | 0,33 |
| | 200 | lookup | 0,080 ± 0,003 | 0,166 | 0,161 | 0,340 | — | 0,143 / 0,154 | 0,33 |
| | 200 | poly | 0,080 ± 0,003 | 0,160 | 0,166 | 0,336 | — | 0,145 / 0,159 | 0,33 |
| F51→F52, A=50 | 100 | lookup | 0,077 ± 0,003 | 0,200 | 0,203 ± 0,008 | 0,332 | 0,311 | 0,097 / 0,097 | 0,24 |
| | 100 | poly | 0,073 ± 0,003 | 0,197 | 0,195 ± 0,008 | 0,326 | 0,301 | 0,097 / 0,094 | 0,24 |
| | 100 | RBF | 0,078 ± 0,003 | 0,200 | 0,205 ± 0,008 | 0,326 | 0,313 | 0,097 / 0,098 | 0,24 |
| | 100 | GPR | 0,077 ± 0,003 | 0,196 | 0,206 ± 0,008 | 0,326 | 0,315 | 0,097 / 0,100 | 0,24 |
| | 100 | MLP | 0,075 ± 0,003 | 0,197 | 0,198 ± 0,008 | 0,318 | 0,305 | 0,097 / 0,095 | 0,24 |
| | 200 | lookup | 0,081 ± 0,003 | 0,175 | 0,194 ± 0,007 | 0,232 | 0,324 | 0,100 / 0,092 | 0,24 |
| | 200 | poly | 0,082 ± 0,003 | 0,181 | 0,195 ± 0,007 | 0,220 | 0,325 | 0,104 / 0,089 | 0,24 |
| | 200 | RBF | 0,083 ± 0,003 | 0,175 | 0,198 ± 0,007 | 0,218 | 0,331 | 0,101 / 0,092 | 0,24 |
| | 200 | GPR | 0,086 ± 0,003 | 0,179 | 0,203 ± 0,007 | 0,208 | 0,338 | 0,101 / 0,094 | 0,24 |
| | 200 | MLP | 0,084 ± 0,003 | 0,179 | 0,197 ± 0,007 | 0,214 | 0,328 | 0,101 / 0,090 | 0,24 |

Chênh lệch theo cặp (cùng split) giữa GPR và lookup, PC10→PC11 A = 1: **+8,1 điểm %** [6,6; 9,5] ở N = 100 và **+11,3 điểm %** [10,2; 12,3] ở N = 200. Lợi thế này không phải do nhiễu chia tập trên cặp này. Review độc lập ra +10,4 và +12,3 trên các split của bản 1. Lợi thế chưa được kiểm chứng trên domain khác.

## Các phát hiện chính

1. **Model nền gần như không quan trọng cho độ chính xác điểm.** Vì các domain dùng chung chart, mọi model nguồn đều gần như tái tạo source lookup (ΔE00 trên target chênh nhau dưới 0,05). Tác dụng của ML nằm ở **xếp hạng độ tin cậy** μ̂ (PC10→PC11 A = 1: GPR hơn lookup 8–11 điểm % R/1588 ở cùng FDR). Đây là ứng viên cho đóng góp "AI hỗ trợ xếp hạng" ở G3.2.
2. **cfBH là quy tắc duy nhất kiểm soát được false acceptance và vẫn chọn được nhiều patch.**
   - Luật thô r̂(x) < τ có FDR 0,25–0,96 (mọi cấu hình, trừ PC10→PC11 A = 50).
   - Luật dựa trên CP radius r_CP(x) < τ (normalized, α = 0,10) có FDR 0,145 > q ở PC10→PC11 A = 1 với lookup và poly. Ở F51→F52 A = 50 luật này có FDR ≈ 0,10 nhưng R/1588 chỉ khoảng 9–10%, bằng một nửa cfBH. Global CP radius là luật được ăn cả ngã về không (một bán kính cho mọi patch).
   - Đây chưa phải so sánh ở cùng mức FDR (việc của G3.3).
3. **Normalized CP chưa hiệu quả.** Bán kính trung bình của normalized CP nhỏ hơn global ở 3/60 cấu hình (bản 1: 7/60). Ví dụ PC10→PC11 A = 1 GPR N = 200 (500 splits): global 2,80 so với normalized 3,58. Error model fit trên residual nguồn (A ≤ 1) hoặc 50 patch (A = 50) chưa phản ánh tốt độ lớn sai số trên target. Không nên tuyên bố normalized CP thu hẹp bán kính.
4. **PC10→PC11 ở A = 50 gần như tầm thường.** Oracle 99%, global CP radius đã nhỏ hơn τ, luật thô cũng có FDR 1,3%. Cặp này không cho thấy giá trị của cfBH.
5. **Tỷ lệ empty cao và FDP từng lần chạy thường vượt q.** Ở F51→F52 A = 50, 21–33% số lần chạy không chọn được gì. P95 của FDP là 0,15–0,20. Bảo đảm chỉ dành cho kỳ vọng. Ràng buộc R_min = ⌈m/(q(N+1))⌉ (143 khi N = 100, 67 khi N = 200) là nguyên nhân chính của việc chọn theo kiểu "có hoặc không".
6. **Chẩn đoán μ̂.** μ̂ không bão hòa ở A ≤ 1 (μ_max ≈ 0,9993 với GPR trên PC10). Ở PC10→PC11 A = 50, trung bình 5–10 patch có μ̂ > 1 − 1e-9 (bão hòa số). Có tới 50 cặp μ̂ liền kề cách nhau dưới 1e-8, tức là jitter cộng thêm ở bản 1 có thể đảo thứ tự những cặp này. Bản 2 dùng tie-break theo thứ tự từ điển: (V, ε) so V trước, chỉ dùng ε khi V trùng hẳn. Vì vậy jitter không bao giờ đảo thứ tự các μ̂ khác nhau. Các patch bão hòa thì được xếp ngẫu nhiên theo ε, đúng với thiết kế.

## Thiết kế (khớp audit G1 §3–5 và feedback ①–④)

- **Dữ liệu:** 4 file ICC registry, kiểm tra khi load: 1617 dòng, M1, 1588 CMYK duy nhất, 29 nhóm trùng có Lab giống hệt, cùng bộ CMYK giữa các domain. Join theo bộ CMYK, không theo SAMPLE_ID. Checksum SHA-256 có assert trong `cpc/data.py`. Nguồn gốc file FOGRA xem `data/README.md` (bản sao GitHub, đã đối chiếu với audit, chưa đối chiếu từng byte với registry).
- **Random stream** (mỗi split s): `SeedSequence(seed0 + s).spawn(3)` sinh ba generator độc lập.
  - Jitter: ε ~ U[0, 1] cho từng patch, chỉ dùng để tie-break.
  - Adaptation: A = 50 bốc 50 patch không hoàn lại từ cả chart. A = 1 là patch giấy trắng (cố định). A = 0 không bốc.
  - Calibration: mỗi A một stream riêng, hoán vị ngẫu nhiên phần còn lại. N patch đầu là calibration, phần còn lại là test (N = 100 là tiền tố của N = 200).
  - Cùng split dùng chung cho mọi model (so sánh theo cặp).
- **A = 1:** patch giấy trắng được đo, loại khỏi calibration và test, tính vào ngân sách.
- **Dự đoán:** source lookup và 4 model nguồn (poly bậc 4 ridge, thin-plate RBF, GPR ARD, MLP 64×64), fit trên nhãn nguồn. A = 1: hiệu chỉnh media-relative trong XYZ, XYZ_t = XYZ_s · W_t/W_s. A = 50: residual Lab bằng ridge bậc 2 trên 50 patch adaptation.
- **Error model** (cho u(x) và μ̂_τ): GPR trên log(ΔE00 + 0,1). Fit trên ΔE00 out-of-fold của nguồn khi A ∈ {0, 1}; trên ΔE00 cross-fit 5-fold của 50 patch adaptation khi A = 50. Không dùng nhãn calibration hay test.
- **CP:** global (s = Z) và normalized (s = Z/u), k = ⌈(N+1)(1−α)⌉.
- **cfBH:** V = 2·1{Z < τ} − μ̂, so sánh (V, ε) theo thứ tự từ điển. p_j = (1 + #{(V_i, ε_i) < (V̂_j, ε_j)})/(N+1). BH ở mức q với m = số patch test. Code assert không có cặp (V, ε) trùng.
- **Baseline (chỉ mô tả, không có bảo đảm):**
  - Luật thô r̂(x) < τ.
  - r_CP(x) < τ: chấp nhận khi toàn bộ tập dự đoán CP (α = 0,10) nằm trong dung sai, có bản global và bản normalized.
- **Hyperparameter:** đặt trước toàn bộ, không tune trên nhãn target.
- **Chống leakage:** mọi quyết định đi qua `decide()`, hàm này chỉ nhận nhãn calibration. Test xác nhận rằng thay toàn bộ nhãn test thì **mọi Accept mask** (cfBH, luật thô, r_CP global và normalized) giữ nguyên từng phần tử. Thay nhãn calibration thì mask thay đổi.

### Định nghĩa

- `oracle_safe_frac`: tỷ lệ patch test có ΔE00 < τ.
- `oracle_safe_R/1588`: số patch test an toàn chia cho 1588. Đây là mức chọn lý tưởng với 0 false accept nếu biết ground truth. **Không phải** cận trên tuyệt đối của R khi cho phép FDR > 0, vì một luật có thể chấp nhận thêm patch không an toàn.
- R/1588 tính trên cả chart. Các patch đã đo (A + N) không bao giờ được tính vào R.

### Ghi chú cách dùng (feedback ③ và ④)

- Bảo đảm coverage và FDR **chỉ đúng khi patch calibration được bốc ngẫu nhiên** từ chart. Đây là yêu cầu bắt buộc của quy trình khi áp dụng thực tế, không chỉ là thiết kế thực nghiệm.
- Cách gọi thống nhất: *potential measurement reduction on standardized reference charts*. Sai số màu báo cáo ở đây là sai số dự đoán so với giá trị tham chiếu characterization chuẩn hóa, không phải độ biến động quan sát được trong sản xuất in.

## Unit test (39 pass)

- ΔE00: khớp 34 cặp Sharma tới 4 chữ số thập phân, đối xứng, trùng với colour-science.
- Lab↔XYZ round-trip. Hiệu chỉnh giấy trắng đưa giấy nguồn về đúng giấy đích.
- Bảng k và luật rank hữu hạn: tổng xác suất bằng 1, E[R] = k(T+1)/(N+1), coverage trung bình bằng k/(N+1), khớp với liệt kê vét cạn. Coverage mô phỏng trên chart cố định. Các phân số R_min.
- BH khớp brute force, kể cả khi có ties. Đúng định nghĩa p-value. Jitter không đảo thứ tự μ̂ khác nhau (khe 1e-12). μ̂ trùng hẳn được tie-break bằng ε. Assert ties.
- FDR của cfBH mô phỏng trên tập hữu hạn ≤ q.
- Leakage: so toàn bộ Accept mask.
- Số liệu dataset, tính rời nhau của split, tính độc lập của các stream và tính tiền tố N = 100 ⊂ N = 200.

## Bảng đầy đủ (30 splits, α = 0,10; chi tiết ở `results/g2_summary.csv`)

| pair | A | N | base | oracle_safe_frac | cov_global | cov_norm | rad_global | rad_norm_mean | cfbh_FDR | cfbh_FDP_p95 | cfbh_R/1588 | cfbh_power | cfbh_empty_rate | naive_FDR | cpnorm_FDR | cpnorm_R/1588 | gate_all |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F51->F52 | 0 | 100 | lookup | 0.042 | 0.900 | 0.910 | 11.052 | 12.323 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.958 | 0.000 | 0.000 |  |
| F51->F52 | 0 | 100 | poly | 0.040 | 0.897 | 0.910 | 11.017 | 12.342 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.960 | 0.000 | 0.000 |  |
| F51->F52 | 0 | 100 | rbf | 0.042 | 0.900 | 0.911 | 11.049 | 20.114 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.958 | 0.000 | 0.000 |  |
| F51->F52 | 0 | 100 | gpr | 0.041 | 0.900 | 0.908 | 11.052 | 13.842 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.959 | 0.000 | 0.000 |  |
| F51->F52 | 0 | 100 | mlp | 0.046 | 0.899 | 0.903 | 11.028 | 12.898 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.954 | 0.000 | 0.000 |  |
| F51->F52 | 0 | 200 | lookup | 0.042 | 0.901 | 0.905 | 11.049 | 12.190 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.958 | 0.000 | 0.000 |  |
| F51->F52 | 0 | 200 | poly | 0.040 | 0.901 | 0.906 | 11.068 | 12.230 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.960 | 0.000 | 0.000 |  |
| F51->F52 | 0 | 200 | rbf | 0.042 | 0.901 | 0.902 | 11.049 | 19.492 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.958 | 0.000 | 0.000 |  |
| F51->F52 | 0 | 200 | gpr | 0.040 | 0.901 | 0.901 | 11.051 | 13.630 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.960 | 0.000 | 0.000 |  |
| F51->F52 | 0 | 200 | mlp | 0.046 | 0.901 | 0.902 | 11.054 | 12.777 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.954 | 0.000 | 0.000 |  |
| F51->F52 | 1 | 100 | lookup | 0.183 | 0.903 | 0.897 | 11.260 | 11.819 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.817 | 0.000 | 0.000 |  |
| F51->F52 | 1 | 100 | poly | 0.174 | 0.901 | 0.896 | 11.245 | 11.819 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.826 | 0.000 | 0.000 |  |
| F51->F52 | 1 | 100 | rbf | 0.183 | 0.903 | 0.897 | 11.259 | 19.073 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.815 | 0.000 | 0.000 |  |
| F51->F52 | 1 | 100 | gpr | 0.187 | 0.903 | 0.900 | 11.271 | 13.538 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.813 | 0.000 | 0.000 |  |
| F51->F52 | 1 | 100 | mlp | 0.177 | 0.902 | 0.902 | 11.229 | 12.806 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.823 | 0.000 | 0.000 |  |
| F51->F52 | 1 | 200 | lookup | 0.182 | 0.904 | 0.901 | 11.267 | 11.864 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.818 | 0.000 | 0.000 |  |
| F51->F52 | 1 | 200 | poly | 0.173 | 0.904 | 0.900 | 11.277 | 11.860 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.827 | 0.000 | 0.000 |  |
| F51->F52 | 1 | 200 | rbf | 0.182 | 0.904 | 0.899 | 11.266 | 18.907 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.816 | 0.000 | 0.000 |  |
| F51->F52 | 1 | 200 | gpr | 0.186 | 0.904 | 0.899 | 11.271 | 13.422 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.814 | 0.000 | 0.000 |  |
| F51->F52 | 1 | 200 | mlp | 0.176 | 0.904 | 0.899 | 11.244 | 12.685 | 0.015 | 0.000 | 0.001 | 0.005 | 0.967 | 0.824 | 0.000 | 0.000 |  |
| F51->F52 | 50 | 100 | lookup | 0.631 | 0.900 | 0.894 | 4.331 | 4.273 | 0.058 | 0.154 | 0.192 | 0.288 | 0.400 | 0.249 | 0.084 | 0.082 |  |
| F51->F52 | 50 | 100 | poly | 0.629 | 0.898 | 0.899 | 4.236 | 4.441 | 0.052 | 0.161 | 0.167 | 0.250 | 0.500 | 0.262 | 0.095 | 0.074 |  |
| F51->F52 | 50 | 100 | rbf | 0.631 | 0.900 | 0.894 | 4.331 | 4.271 | 0.058 | 0.150 | 0.193 | 0.289 | 0.400 | 0.249 | 0.086 | 0.081 |  |
| F51->F52 | 50 | 100 | gpr | 0.630 | 0.901 | 0.896 | 4.331 | 4.299 | 0.049 | 0.155 | 0.160 | 0.242 | 0.500 | 0.250 | 0.090 | 0.080 |  |
| F51->F52 | 50 | 100 | mlp | 0.629 | 0.898 | 0.898 | 4.289 | 4.347 | 0.049 | 0.176 | 0.170 | 0.255 | 0.500 | 0.246 | 0.114 | 0.074 |  |
| F51->F52 | 50 | 200 | lookup | 0.629 | 0.896 | 0.899 | 4.147 | 4.313 | 0.079 | 0.184 | 0.208 | 0.337 | 0.300 | 0.249 | 0.100 | 0.073 | ✓ |
| F51->F52 | 50 | 200 | poly | 0.628 | 0.894 | 0.900 | 4.135 | 4.372 | 0.064 | 0.187 | 0.160 | 0.260 | 0.400 | 0.263 | 0.100 | 0.067 |  |
| F51->F52 | 50 | 200 | rbf | 0.630 | 0.896 | 0.899 | 4.148 | 4.310 | 0.079 | 0.182 | 0.210 | 0.339 | 0.300 | 0.249 | 0.099 | 0.073 | ✓ |
| F51->F52 | 50 | 200 | gpr | 0.629 | 0.896 | 0.898 | 4.156 | 4.338 | 0.075 | 0.175 | 0.200 | 0.322 | 0.333 | 0.250 | 0.096 | 0.072 |  |
| F51->F52 | 50 | 200 | mlp | 0.627 | 0.894 | 0.898 | 4.126 | 4.283 | 0.063 | 0.181 | 0.182 | 0.300 | 0.333 | 0.247 | 0.092 | 0.066 |  |
| PC10->PC11 | 0 | 100 | lookup | 0.235 | 0.910 | 0.891 | 3.834 | 7.268 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.764 | 0.000 | 0.000 |  |
| PC10->PC11 | 0 | 100 | poly | 0.230 | 0.907 | 0.891 | 3.819 | 7.263 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.769 | 0.000 | 0.000 |  |
| PC10->PC11 | 0 | 100 | rbf | 0.235 | 0.910 | 0.902 | 3.834 | 8.014 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.766 | 0.000 | 0.000 |  |
| PC10->PC11 | 0 | 100 | gpr | 0.236 | 0.909 | 0.898 | 3.832 | 5.884 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.764 | 0.000 | 0.000 |  |
| PC10->PC11 | 0 | 100 | mlp | 0.225 | 0.905 | 0.899 | 3.831 | 7.677 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.775 | 0.867 | 0.007 |  |
| PC10->PC11 | 0 | 200 | lookup | 0.235 | 0.905 | 0.900 | 3.807 | 7.354 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.765 | 0.000 | 0.000 |  |
| PC10->PC11 | 0 | 200 | poly | 0.230 | 0.907 | 0.898 | 3.811 | 7.321 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.770 | 0.000 | 0.000 |  |
| PC10->PC11 | 0 | 200 | rbf | 0.235 | 0.905 | 0.903 | 3.808 | 7.967 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.766 | 0.000 | 0.000 |  |
| PC10->PC11 | 0 | 200 | gpr | 0.235 | 0.903 | 0.900 | 3.802 | 5.873 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.765 | 0.000 | 0.000 |  |
| PC10->PC11 | 0 | 200 | mlp | 0.225 | 0.907 | 0.902 | 3.829 | 7.727 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.776 | 0.833 | 0.006 |  |
| PC10->PC11 | 1 | 100 | lookup | 0.672 | 0.900 | 0.906 | 2.803 | 4.370 | 0.080 | 0.162 | 0.188 | 0.259 | 0.367 | 0.327 | 0.143 | 0.157 |  |
| PC10->PC11 | 1 | 100 | poly | 0.674 | 0.899 | 0.907 | 2.816 | 4.348 | 0.078 | 0.156 | 0.182 | 0.251 | 0.367 | 0.325 | 0.143 | 0.160 |  |
| PC10->PC11 | 1 | 100 | rbf | 0.674 | 0.900 | 0.897 | 2.802 | 4.946 | 0.070 | 0.165 | 0.204 | 0.278 | 0.500 | 0.322 | 0.000 | 0.000 | ✓ |
| PC10->PC11 | 1 | 100 | gpr | 0.673 | 0.900 | 0.900 | 2.813 | 3.601 | 0.082 | 0.166 | 0.253 | 0.355 | 0.233 | 0.327 | 0.013 | 0.035 | ✓ |
| PC10->PC11 | 1 | 100 | mlp | 0.663 | 0.899 | 0.902 | 2.870 | 4.386 | 0.088 | 0.174 | 0.164 | 0.227 | 0.300 | 0.336 | 0.172 | 0.145 |  |
| PC10->PC11 | 1 | 200 | lookup | 0.672 | 0.896 | 0.899 | 2.767 | 4.271 | 0.079 | 0.142 | 0.147 | 0.221 | 0.300 | 0.327 | 0.143 | 0.156 |  |
| PC10->PC11 | 1 | 200 | poly | 0.673 | 0.893 | 0.899 | 2.776 | 4.244 | 0.084 | 0.138 | 0.161 | 0.241 | 0.267 | 0.325 | 0.145 | 0.160 |  |
| PC10->PC11 | 1 | 200 | rbf | 0.674 | 0.896 | 0.895 | 2.765 | 4.869 | 0.065 | 0.168 | 0.130 | 0.192 | 0.533 | 0.323 | 0.000 | 0.000 |  |
| PC10->PC11 | 1 | 200 | gpr | 0.672 | 0.896 | 0.893 | 2.775 | 3.530 | 0.092 | 0.150 | 0.272 | 0.412 | 0.000 | 0.328 | 0.000 | 0.000 | ✓ |
| PC10->PC11 | 1 | 200 | mlp | 0.662 | 0.895 | 0.894 | 2.837 | 4.247 | 0.092 | 0.150 | 0.140 | 0.211 | 0.233 | 0.337 | 0.177 | 0.148 |  |
| PC10->PC11 | 50 | 100 | lookup | 0.987 | 0.900 | 0.904 | 0.860 | 0.934 | 0.013 | 0.025 | 0.906 | 1.000 | 0.000 | 0.013 | 0.012 | 0.880 | ✓ |
| PC10->PC11 | 50 | 100 | poly | 0.986 | 0.901 | 0.906 | 0.883 | 0.950 | 0.014 | 0.025 | 0.906 | 1.000 | 0.000 | 0.014 | 0.012 | 0.873 | ✓ |
| PC10->PC11 | 50 | 100 | rbf | 0.987 | 0.900 | 0.904 | 0.860 | 0.932 | 0.013 | 0.025 | 0.906 | 1.000 | 0.000 | 0.012 | 0.012 | 0.881 | ✓ |
| PC10->PC11 | 50 | 100 | gpr | 0.988 | 0.900 | 0.904 | 0.852 | 0.923 | 0.012 | 0.022 | 0.906 | 1.000 | 0.000 | 0.012 | 0.011 | 0.882 | ✓ |
| PC10->PC11 | 50 | 100 | mlp | 0.986 | 0.896 | 0.900 | 0.934 | 0.988 | 0.014 | 0.029 | 0.906 | 1.000 | 0.000 | 0.014 | 0.013 | 0.871 | ✓ |
| PC10->PC11 | 50 | 200 | lookup | 0.987 | 0.899 | 0.899 | 0.853 | 0.924 | 0.013 | 0.025 | 0.843 | 1.000 | 0.000 | 0.012 | 0.012 | 0.819 | ✓ |
| PC10->PC11 | 50 | 200 | poly | 0.986 | 0.897 | 0.903 | 0.859 | 0.934 | 0.014 | 0.025 | 0.843 | 1.000 | 0.000 | 0.013 | 0.012 | 0.814 | ✓ |
| PC10->PC11 | 50 | 200 | rbf | 0.988 | 0.899 | 0.900 | 0.853 | 0.921 | 0.012 | 0.025 | 0.843 | 1.000 | 0.000 | 0.012 | 0.012 | 0.821 | ✓ |
| PC10->PC11 | 50 | 200 | gpr | 0.988 | 0.898 | 0.900 | 0.848 | 0.917 | 0.012 | 0.022 | 0.843 | 1.000 | 0.000 | 0.012 | 0.011 | 0.821 | ✓ |
| PC10->PC11 | 50 | 200 | mlp | 0.986 | 0.897 | 0.900 | 0.938 | 0.977 | 0.014 | 0.028 | 0.843 | 1.000 | 0.000 | 0.014 | 0.013 | 0.811 | ✓ |

`gate_all` = coverage của cả global và normalized ≥ danh nghĩa − 3 SE, FDR cfBH ≤ q + 2 SE, và R/1588 trung bình ≥ 0,20. Bảng báo cáo đủ mọi cấu hình đã đặt trước, không chọn lọc. Với 30 splits, SE của R/1588 khoảng 0,03–0,04, nên `gate_all` ở 30 splits không đủ tin cậy cho các cấu hình sát ngưỡng. Hãy dùng bảng 500 splits ở trên.

## Đã sửa so với bản 1 (theo review)

1. Tách random stream cho jitter, adaptation và calibration (`split_streams`).
2. Thêm baseline r_CP(x) < τ (global và normalized, α = 0,10).
3. Kiểm tra μ̂ bão hòa. Chuyển sang tie-break theo thứ tự từ điển và ghi chẩn đoán μ̂ trong mỗi dòng kết quả (`mu_n_sat`, `mu_n_ties`, `mu_n_gaps_below_eps`).
4. Leakage test so toàn bộ Accept mask của mọi quy tắc.
5. Đổi `oracle_reduction` thành `oracle_safe_reduction` và ghi rõ định nghĩa.

## Bước tiếp theo (G3, chưa làm, chờ xác nhận)

- G3.1: F52→F51 và PC11→PC10.
- G3.2: ablation tách model dự đoán và model xếp hạng (random, poly, GPR, đặc trưng màu L*, C*, h, TAC, residual chuyển domain độc lập).
- G3.3: so cfBH với các baseline ở cùng mức FDR thực nghiệm.
