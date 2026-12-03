# G2 — Proof of concept: kết quả Gate 2

**Ngày chạy:** 03/12/2026 · **Cấu hình:** q = 0,10, τ = 2 (chấp nhận khi ΔE00 < 2), α = 0,10, N ∈ {100, 200}, A ∈ {0, 1, 50}, 30 random splits, CPU.
**Cặp:** F51→F52 (coated → uncoated), PC10→PC11 (cardboard → CCNB).
**Tái lập:** `python -I -m pytest -q tests` (36 test), `python -I scripts/run_g2.py F51 F52`, `python -I scripts/run_g2.py PC10 PC11`, `python -I scripts/summarize_g2.py`, `python -I scripts/check_fdr_500.py`.

## Kết luận

**Gate 2: ĐẠT trên cả hai target, theo đúng tiêu chí đã chốt, nhưng có điều kiện.**

| Tiêu chí | F51→F52 | PC10→PC11 |
|---|---|---|
| Coverage ≈ danh nghĩa | ✓ mọi cấu hình (0,895–0,913 so với 0,901) | ✓ (0,887–0,914) |
| FDR ≤ q | ✓ mọi cấu hình (cfBH ≤ 0,086) | ✓ (cfBH ≤ 0,111 ở 30 splits; 500 splits cho 0,086 và 0,094) |
| R/1588 ≥ 20% (trung bình) | ✓ chỉ ở **A = 50**: 23–26% | ✓ **A = 1 + GPR**: 27% (500 splits); A = 50: 84–91% |
| Không leakage | ✓ | ✓ |
| Oracle safe fraction | A=0: 4%, A=1: 18%, A=50: 64% | A=0: 23%, A=1: 67%, A=50: 99% |
| Empty-selection rate ở cấu hình đạt | 17–33% | A=1 GPR: 0–23%; A=50: 0% |

Đạt theo tiêu chí, nhưng có các điểm yếu sau. Nên đọc trước khi chốt hướng paper.

1. **Model nền gần như không quan trọng.** Vì các domain dùng chung chart, mọi model nguồn (poly, RBF, GPR, MLP) đều gần như tái tạo source lookup, nên ΔE00 trên target chênh nhau dưới 0,05. ML chỉ có tác dụng qua error model μ̂ (xếp hạng patch an toàn). Paper không nên tuyên bố rằng ML cải thiện độ chính xác điểm.
2. **Luật ngưỡng thô không kiểm soát được rủi ro.** Luật r̂(x) < τ (không calibrate) có FDR 0,23–0,96 và chấp nhận 56–94% chart ở mọi cấu hình, trừ PC10→PC11 với A = 50. cfBH giữ FDR ≤ q ở cùng dữ liệu. Đây là bằng chứng mạnh nhất cho C3 hiện có.
3. **PC10→PC11 ở A = 50 gần như tầm thường.** Residual correction bậc 2 trên 50 patch đưa oracle lên 98,8%, nên luật thô cũng chỉ có FDR 1,2%. Cặp này không cho thấy giá trị của cfBH ở A = 50. F51→F52 ở A = 50 (oracle 64%) mới là trường hợp có thông tin.
4. **A = 1 trên PC10→PC11 chỉ đạt với GPR**, và cơ chế chưa rõ. μ̂ ở A ≤ 1 học từ residual out-of-fold *trên domain nguồn*, nên về nguyên tắc không biết gì về sai số do đổi giấy. Với 500 splits, lookup và poly chỉ còn R/1588 = 15–17% (ở 30 splits là 18–21%). GPR được 27% có thể do ngẫu nhiên. Cần kiểm tra trên cặp đảo chiều trước khi dựa vào.
5. **Tỷ lệ không chọn được patch nào cao.** Ở F51→F52 với A = 50, 17–33% số lần chạy có R = 0, và R/1588 có SD khoảng 0,17–0,21. Con số trung bình 23–26% che đi việc kết quả phân bố hai đỉnh (hoặc chọn nhiều, hoặc không chọn gì). Ràng buộc R_min = ⌈m/(q(N+1))⌉ (143 khi N = 100, 67 khi N = 200) là nguyên nhân chính.
6. **FDP từng lần chạy vượt q khá thường xuyên.** P95 của FDP là 0,14–0,21 ở các cấu hình có chọn. Cần nói rõ rằng bảo đảm chỉ dành cho kỳ vọng (FDR), không phải cho từng lần chạy.
7. **A = 0 không chọn được gì** (empty 100%) trên cả hai cặp, đúng như cảnh báo ở G1.

## Thiết kế (khớp audit G1 §3–5 và feedback ①–④)

- **Dữ liệu:** 4 file ICC registry, kiểm tra khi load: 1617 dòng, M1, 1588 CMYK duy nhất, 29 nhóm trùng có Lab giống hệt, cùng bộ CMYK giữa các domain. Join theo bộ CMYK, không theo SAMPLE_ID. Checksum SHA-256 có assert trong `cpc/data.py`. Nguồn gốc file FOGRA xem `data/README.md` (bản sao GitHub, đã đối chiếu với audit, chưa đối chiếu từng byte với registry).
- **Chia dữ liệu** (mỗi split, cố định trước khi dùng nhãn target): jitter ε ~ U[0, 1e-8] cho từng patch, sau đó hoán vị ngẫu nhiên.
  - A = 0: N calibration, 1588 − N test.
  - A = 1: patch giấy trắng (CMYK 0,0,0,0) được đo, loại khỏi calibration và test, tính vào ngân sách. Pool còn 1587.
  - A = 50: 50 adaptation, N calibration, phần còn lại là test.
  - Cùng hoán vị dùng chung cho mọi model (so sánh theo cặp).
- **Dự đoán:** source lookup và 4 model nguồn (poly bậc 4 ridge, thin-plate RBF, GPR ARD, MLP 64×64), fit trên nhãn nguồn. A = 1: hiệu chỉnh media-relative trong XYZ, XYZ_t = XYZ_s · W_t/W_s. A = 50: residual Lab bằng ridge bậc 2 trên 50 patch adaptation.
- **Error model** (cho u(x) và μ̂_τ): GPR trên log(ΔE00 + 0,1). Fit trên ΔE00 out-of-fold của nguồn khi A ∈ {0, 1}; trên ΔE00 cross-fit 5-fold của 50 patch adaptation khi A = 50. Không dùng nhãn calibration hay test.
- **CP:** global (s = Z) và normalized (s = Z/u), k = ⌈(N+1)(1−α)⌉.
- **cfBH:** V = 2·1{Z < τ} − μ̂ + ε, p_j = (1 + #{V_i < V̂_j})/(N+1), BH ở mức q với m = số patch test. Code assert không có ties.
- **Hyperparameter:** đặt trước toàn bộ, không tune trên nhãn target.
- **Chống leakage:** quyết định (bán kính, tập chọn, luật thô) chỉ dùng nhãn calibration. Có test xác nhận rằng thay nhãn test thì quyết định không đổi.

### Ghi chú cách dùng (feedback ③ và ④)

- Bảo đảm coverage và FDR **chỉ đúng khi patch calibration được bốc ngẫu nhiên** từ chart. Đây là yêu cầu bắt buộc của quy trình khi áp dụng thực tế, không chỉ là thiết kế thực nghiệm.
- Cách gọi thống nhất: *potential measurement reduction on standardized reference charts*. Sai số màu báo cáo ở đây là sai số dự đoán so với giá trị tham chiếu characterization chuẩn hóa, không phải độ biến động quan sát được trong sản xuất in.
- R/1588 tính trên cả chart. Các patch đã đo (A + N) không bao giờ được tính vào R.

## Unit test (36 pass)

ΔE00 khớp 34 cặp Sharma tới 4 chữ số thập phân, đối xứng, và trùng với colour-science. Lab↔XYZ round-trip. Hiệu chỉnh giấy trắng đưa giấy nguồn về đúng giấy đích. Bảng k và luật rank hữu hạn: tổng xác suất bằng 1, E[R] = k(T+1)/(N+1), coverage trung bình bằng k/(N+1), khớp với liệt kê vét cạn. Coverage mô phỏng trên chart cố định. Các phân số R_min. BH khớp brute force, kể cả khi có ties. Đúng định nghĩa p-value. Assert ties. FDR của cfBH mô phỏng trên tập hữu hạn ≤ q. Không phụ thuộc nhãn test. Số liệu dataset và tính rời nhau của các split.

## Kiểm tra thêm 500 splits (PC10→PC11, A = 1, seed 10000–10499, không trùng 30 split chính)

| N | Model | FDR (± SE) | FDP P95 | R/1588 | Empty | Power | FDR luật thô |
|---|---|---:|---:|---:|---:|---:|---:|
| 100 | GPR | 0,086 ± 0,003 | 0,174 | 0,270 | 0,230 | 0,374 | 0,327 |
| 100 | lookup | 0,071 ± 0,003 | 0,176 | 0,166 | 0,448 | 0,226 | 0,326 |
| 100 | poly | 0,071 ± 0,003 | 0,176 | 0,173 | 0,452 | 0,235 | 0,324 |
| 200 | GPR | 0,094 ± 0,002 | 0,156 | 0,274 | 0,000 | 0,413 | 0,327 |
| 200 | lookup | 0,076 ± 0,003 | 0,159 | 0,151 | 0,348 | 0,224 | 0,326 |
| 200 | poly | 0,078 ± 0,003 | 0,163 | 0,159 | 0,340 | 0,235 | 0,324 |

FDR 0,111 của GPR ở N = 200 với 30 splits là nhiễu Monte Carlo: với 500 splits chỉ còn 0,094 ± 0,002.

## Bảng đầy đủ (30 splits, α = 0,10; chi tiết ở `results/g2_summary.csv`)

| pair | A | N | base | oracle_safe_frac | cov_global | cov_norm | cfbh_FDR | cfbh_FDP_p95 | cfbh_R/1588 | cfbh_power | cfbh_empty_rate | naive_FDR | gate_all |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F51->F52 | 0 | 100 | lookup | 0.042 | 0.907 | 0.901 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.958 |  |
| F51->F52 | 0 | 100 | poly | 0.040 | 0.904 | 0.903 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.960 |  |
| F51->F52 | 0 | 100 | rbf | 0.042 | 0.907 | 0.909 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.958 |  |
| F51->F52 | 0 | 100 | gpr | 0.040 | 0.907 | 0.903 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.960 |  |
| F51->F52 | 0 | 100 | mlp | 0.045 | 0.906 | 0.908 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.955 |  |
| F51->F52 | 0 | 200 | lookup | 0.041 | 0.906 | 0.896 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.958 |  |
| F51->F52 | 0 | 200 | poly | 0.040 | 0.905 | 0.895 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.960 |  |
| F51->F52 | 0 | 200 | rbf | 0.041 | 0.906 | 0.903 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.958 |  |
| F51->F52 | 0 | 200 | gpr | 0.040 | 0.906 | 0.902 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.960 |  |
| F51->F52 | 0 | 200 | mlp | 0.045 | 0.906 | 0.903 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.955 |  |
| F51->F52 | 1 | 100 | lookup | 0.184 | 0.913 | 0.889 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.815 |  |
| F51->F52 | 1 | 100 | poly | 0.175 | 0.912 | 0.889 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.825 |  |
| F51->F52 | 1 | 100 | rbf | 0.184 | 0.913 | 0.898 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.814 |  |
| F51->F52 | 1 | 100 | gpr | 0.189 | 0.913 | 0.899 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.811 |  |
| F51->F52 | 1 | 100 | mlp | 0.182 | 0.913 | 0.900 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.818 |  |
| F51->F52 | 1 | 200 | lookup | 0.184 | 0.907 | 0.894 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.816 |  |
| F51->F52 | 1 | 200 | poly | 0.174 | 0.906 | 0.895 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.825 |  |
| F51->F52 | 1 | 200 | rbf | 0.184 | 0.907 | 0.898 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.815 |  |
| F51->F52 | 1 | 200 | gpr | 0.188 | 0.906 | 0.894 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.812 |  |
| F51->F52 | 1 | 200 | mlp | 0.181 | 0.907 | 0.898 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.819 |  |
| F51->F52 | 50 | 100 | lookup | 0.640 | 0.910 | 0.906 | 0.078 | 0.191 | 0.232 | 0.341 | 0.333 | 0.236 | ✓ |
| F51->F52 | 50 | 100 | poly | 0.643 | 0.909 | 0.904 | 0.078 | 0.165 | 0.261 | 0.387 | 0.267 | 0.237 | ✓ |
| F51->F52 | 50 | 100 | rbf | 0.640 | 0.910 | 0.907 | 0.082 | 0.204 | 0.240 | 0.351 | 0.300 | 0.234 | ✓ |
| F51->F52 | 50 | 100 | gpr | 0.640 | 0.910 | 0.909 | 0.077 | 0.172 | 0.255 | 0.379 | 0.300 | 0.238 | ✓ |
| F51->F52 | 50 | 100 | mlp | 0.638 | 0.908 | 0.909 | 0.086 | 0.190 | 0.253 | 0.380 | 0.200 | 0.238 | ✓ |
| F51->F52 | 50 | 200 | lookup | 0.641 | 0.906 | 0.908 | 0.083 | 0.160 | 0.237 | 0.381 | 0.200 | 0.235 | ✓ |
| F51->F52 | 50 | 200 | poly | 0.644 | 0.906 | 0.907 | 0.077 | 0.141 | 0.227 | 0.366 | 0.233 | 0.237 | ✓ |
| F51->F52 | 50 | 200 | rbf | 0.641 | 0.906 | 0.908 | 0.086 | 0.157 | 0.240 | 0.384 | 0.167 | 0.233 | ✓ |
| F51->F52 | 50 | 200 | gpr | 0.642 | 0.906 | 0.909 | 0.082 | 0.153 | 0.234 | 0.380 | 0.167 | 0.237 | ✓ |
| F51->F52 | 50 | 200 | mlp | 0.639 | 0.906 | 0.909 | 0.082 | 0.148 | 0.231 | 0.377 | 0.167 | 0.237 | ✓ |
| PC10->PC11 | 0 | 100 | lookup | 0.235 | 0.892 | 0.888 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.765 |  |
| PC10->PC11 | 0 | 100 | poly | 0.230 | 0.894 | 0.888 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.770 |  |
| PC10->PC11 | 0 | 100 | rbf | 0.235 | 0.891 | 0.896 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.766 |  |
| PC10->PC11 | 0 | 100 | gpr | 0.235 | 0.892 | 0.896 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.765 |  |
| PC10->PC11 | 0 | 100 | mlp | 0.225 | 0.893 | 0.898 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.775 |  |
| PC10->PC11 | 0 | 200 | lookup | 0.234 | 0.897 | 0.894 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.765 |  |
| PC10->PC11 | 0 | 200 | poly | 0.229 | 0.900 | 0.895 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.770 |  |
| PC10->PC11 | 0 | 200 | rbf | 0.234 | 0.897 | 0.898 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.767 |  |
| PC10->PC11 | 0 | 200 | gpr | 0.234 | 0.897 | 0.897 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.766 |  |
| PC10->PC11 | 0 | 200 | mlp | 0.224 | 0.898 | 0.899 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.776 |  |
| PC10->PC11 | 1 | 100 | lookup | 0.672 | 0.903 | 0.893 | 0.083 | 0.195 | 0.202 | 0.271 | 0.400 | 0.326 | ✓ |
| PC10->PC11 | 1 | 100 | poly | 0.674 | 0.901 | 0.891 | 0.083 | 0.192 | 0.211 | 0.283 | 0.400 | 0.325 | ✓ |
| PC10->PC11 | 1 | 100 | rbf | 0.674 | 0.903 | 0.898 | 0.061 | 0.170 | 0.195 | 0.261 | 0.600 | 0.322 |  |
| PC10->PC11 | 1 | 100 | gpr | 0.673 | 0.904 | 0.890 | 0.104 | 0.154 | 0.325 | 0.450 | 0.100 | 0.327 | ✓ |
| PC10->PC11 | 1 | 100 | mlp | 0.658 | 0.900 | 0.902 | 0.083 | 0.210 | 0.166 | 0.220 | 0.500 | 0.342 |  |
| PC10->PC11 | 1 | 200 | lookup | 0.672 | 0.898 | 0.892 | 0.086 | 0.147 | 0.181 | 0.270 | 0.300 | 0.327 |  |
| PC10->PC11 | 1 | 200 | poly | 0.674 | 0.897 | 0.891 | 0.091 | 0.156 | 0.198 | 0.293 | 0.267 | 0.325 |  |
| PC10->PC11 | 1 | 200 | rbf | 0.674 | 0.898 | 0.894 | 0.068 | 0.164 | 0.184 | 0.267 | 0.533 | 0.322 |  |
| PC10->PC11 | 1 | 200 | gpr | 0.672 | 0.898 | 0.887 | 0.111 | 0.169 | 0.324 | 0.483 | 0.000 | 0.328 | ✓ |
| PC10->PC11 | 1 | 200 | mlp | 0.657 | 0.898 | 0.898 | 0.077 | 0.191 | 0.100 | 0.146 | 0.433 | 0.342 |  |
| PC10->PC11 | 50 | 100 | lookup | 0.988 | 0.899 | 0.907 | 0.012 | 0.020 | 0.906 | 1.000 | 0.000 | 0.012 | ✓ |
| PC10->PC11 | 50 | 100 | poly | 0.986 | 0.898 | 0.901 | 0.014 | 0.021 | 0.906 | 1.000 | 0.000 | 0.014 | ✓ |
| PC10->PC11 | 50 | 100 | rbf | 0.988 | 0.898 | 0.905 | 0.012 | 0.020 | 0.906 | 1.000 | 0.000 | 0.012 | ✓ |
| PC10->PC11 | 50 | 100 | gpr | 0.988 | 0.899 | 0.904 | 0.012 | 0.021 | 0.906 | 1.000 | 0.000 | 0.012 | ✓ |
| PC10->PC11 | 50 | 100 | mlp | 0.985 | 0.904 | 0.908 | 0.015 | 0.035 | 0.906 | 1.000 | 0.000 | 0.015 | ✓ |
| PC10->PC11 | 50 | 200 | lookup | 0.988 | 0.904 | 0.910 | 0.012 | 0.020 | 0.843 | 1.000 | 0.000 | 0.012 | ✓ |
| PC10->PC11 | 50 | 200 | poly | 0.986 | 0.905 | 0.903 | 0.014 | 0.021 | 0.843 | 1.000 | 0.000 | 0.014 | ✓ |
| PC10->PC11 | 50 | 200 | rbf | 0.988 | 0.904 | 0.909 | 0.012 | 0.020 | 0.843 | 1.000 | 0.000 | 0.012 | ✓ |
| PC10->PC11 | 50 | 200 | gpr | 0.988 | 0.903 | 0.907 | 0.012 | 0.021 | 0.843 | 1.000 | 0.000 | 0.012 | ✓ |
| PC10->PC11 | 50 | 200 | mlp | 0.985 | 0.908 | 0.914 | 0.015 | 0.035 | 0.843 | 1.000 | 0.000 | 0.014 | ✓ |

`gate_all` = coverage của cả global và normalized ≥ danh nghĩa − 3 SE, FDR cfBH ≤ q + 2 SE, và R/1588 trung bình ≥ 0,20. Bảng báo cáo đủ mọi cấu hình đã đặt trước, không chọn lọc.

## Bước tiếp theo đề xuất (chưa làm)

1. Chạy hai cặp đảo chiều F52→F51 và PC11→PC10 để kiểm tra kết quả GPR ở A = 1 và độ ổn định ở A = 50.
2. Tăng lên 500–1000 splits cho bảng chính, kèm khoảng tin cậy Monte Carlo.
3. G3: so cfBH với các baseline (luật thô, û < τ, xác suất posterior GP) ở cùng mức FDR thực nghiệm.
4. Cải thiện μ̂ ở A ≤ 1 bằng dữ liệu tách rời (ví dụ residual chuyển domain giữa các cặp khác), giữ đúng nguyên tắc không dùng nhãn target.
