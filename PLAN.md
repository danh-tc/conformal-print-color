# FINAL RESEARCH PLAN (Frozen)

> Trạng thái: **Conditional Go — Minor Revision → Freeze**. Plan đã chốt sau 4 vòng review.
> Bước tiếp theo: **G1 — Literature Verification, Dataset Verification & Mathematical Validation**.
> Không mở rộng scope trước khi có kết quả Proof of Concept.

## Tên đề tài

**Tolerance-Aware Conformal Prediction of Printed Colour: Distribution-Free ΔE00 Bounds and FDR-Controlled Measurement Reduction**

## Câu hỏi nghiên cứu

**Câu hỏi chính:** Có thể thay thế bao nhiêu phép đo màu bằng dự đoán của mô hình học máy, khi tỷ lệ chấp nhận nhầm được kiểm soát bằng thống kê?

- **RQ1:** Bán kính ΔE00 từ CP có đạt coverage danh nghĩa khi chuyển sang điều kiện in mới với N nhỏ không?
- **RQ2:** Độ tin cậy khác nhau thế nào giữa các vùng màu?
- **RQ3:** Cần tối thiểu bao nhiêu mẫu (A, N) và mức q nào để việc chọn Accept/Measure có ích?

Giá trị cốt lõi của paper là sự đánh đổi giữa ba yếu tố:

$$\boxed{\text{Measurement Budget — Color Accuracy — Statistical Risk}}$$

---

## 1. Vấn đề

Mô hình CMYK → Lab thường chỉ báo cáo sai số trung bình. Nó không cho biết dự đoán nào đủ tin cậy để bỏ qua phép đo. Vì vậy mỗi khi đổi giấy hoặc máy in, vẫn phải đo toàn bộ chart.

## 2. Đóng góp

- **C1:** CP dựa trên ΔE00 chuẩn hóa cho printer characterization khi chuyển điều kiện in.
- **C2:** Phân tích độ tin cậy theo L\*, C\* và hue. Dùng Mondrian CP khi N ≥ 100, với 2–3 nhóm chia theo Lab dự đoán.
- **C3 (đóng góp chính):** Chọn Accept/Measure bằng cfBH có kiểm soát FDR, với cơ sở lý thuyết là **Theorem 6 của Jin & Candès (2023)** cho dữ liệu exchangeable trên tập hữu hạn. Kèm điều kiện về A, N, q để giảm phép đo mà rủi ro vẫn được kiểm soát.
- **C4:** Benchmark tái lập được trên dữ liệu công khai, repo `conformal-print-color`.
- Paper **không** tuyên bố CP hay BH là phương pháp mới, cũng không tuyên bố "chứng nhận ISO 12647".

## 3. Dữ liệu

- Nguồn: dữ liệu characterization chuẩn hóa của ICC/FOGRA, gọi trong paper là "standardized characterization reference data".
- Bắt buộc: các bộ M1 (FOGRA51/52 và các bộ tương thích).
- Kiểm chứng phụ: các bộ M0 (FOGRA39…).
- Chỉ ghép các bộ cùng chart IT8.7/4 (khoảng 1617 patch) và cùng điều kiện đo.
- Mỗi điều kiện in là một domain. Có ít nhất 2 domain đích.

## 4. Phương pháp

### 4.1. Ba mô hình tách biệt

| Mô hình | Vai trò |
|---|---|
| Prediction model | Dự đoán CIELAB từ CMYK (GPR, MLP; baseline: hồi quy đa thức, RBF) |
| Uncertainty model | Ước lượng độ lớn sai số û(x) (độ lệch chuẩn GPR, deep ensemble) |
| Selection model | Xếp hạng khả năng đáp ứng dung sai, μ̂_τ(x) |

### 4.2. Bán kính dự đoán (CP)

- CP toàn cục và CP chuẩn hóa với score s = ΔE00 / û(x).
- Mondrian CP cho phân tích vùng màu (khi N ≥ 100).

### 4.3. Accept/Measure bằng cfBH

Định nghĩa:

$$Y = -\Delta E_{00}(\text{Lab thật}, \text{Lab dự đoán}), \qquad c = -\tau$$

- H0: ΔE00 ≥ τ (tức Y ≤ c). Áp dụng cfBH ở mức q. Bác bỏ H0 thì **Accept** (bỏ qua phép đo).

**Score clipped cụ thể:**

$$V(x, y) = M \cdot \mathbf{1}(y > c) - \hat{\mu}_\tau(x), \qquad \hat{\mu}_\tau(x) \approx P(\Delta E_{00} < \tau \mid X = x)$$

- Vì μ̂_τ(x) ∈ [0, 1], bắt đầu với **M = 2**.
- Clipped score là lựa chọn để tăng power. Yêu cầu nền tảng của cfBH là **score đơn điệu** theo y.
- μ̂_τ học từ residual nguồn bằng cross-fitting (khi A = 0), hoặc từ tập adaptation (khi A = 50). **Không** dùng tập calibration hay test.

### 4.4. Cơ sở lý thuyết: Theorem 6 (Jin & Candès, 2023)

Theorem 6, Section 2.3 ("Extension to Exchangeable Data") bao trường hợp lấy mẫu không hoàn lại từ một tập hữu hạn, phù hợp với việc lấy N patch ngẫu nhiên từ một chart FOGRA. Do đó FDR control trên chart hữu hạn có bảo đảm lý thuyết, không chỉ là giả thuyết thực nghiệm.

Điều kiện phải đáp ứng (kiểm tra ở G1):

1. Conditional exchangeability đúng như phát biểu của Theorem 6.
2. Nonconformity score đơn điệu.
3. Không có ties giữa các score. Nếu có ties (ví dụ μ̂_τ trùng giá trị), cần cơ chế xử lý tie (như random tie-breaking) và kiểm tra lại điều kiện định lý.
4. Prediction model, uncertainty model, selection model và score function được xác định **độc lập** với tập calibration và test.

Tài liệu: Jin, Y. & Candès, E. J. (2023). *Selection by Prediction with Conformal p-values.* JMLR 24. https://www.jmlr.org/papers/volume24/22-1176/22-1176.pdf

### 4.5. Chia dữ liệu

- Trên domain đích chia thành các tập tách rời: adaptation (A = 0 hoặc 50), calibration (N = 20, 50, 100, 200), test (phần còn lại).
- Phạm vi bảo đảm: chỉ cho patch cùng phân phối với chart, không cho CMYK bất kỳ trong ảnh thật.

## 5. Cấu hình

- A ∈ {0, 50}; N ∈ {20, 50, 100, 200}.
- q ∈ {0,05; 0,10; 0,20}. Mức 0,20 chỉ dùng để phân tích đánh đổi.
- τ ∈ {1, 2, 3}; α ∈ {0,10; 0,05}.
- Số lần chia ngẫu nhiên: 30 cho prototype, 500–1000 cho kết quả cuối.
- Phần cứng: CPU.

## 6. Thực nghiệm

- **E1:** CP toàn cục so với CP chuẩn hóa. So coverage với phân phối rank hữu hạn.
- **E2:** Mondrian CP và bản đồ bán kính theo L\*, C\*, hue, khi N ≥ 100.
- **E3:** Leave-one-condition-out trong cùng điều kiện đo.
- **E4 (cốt lõi):** cfBH so với các baseline và một oracle:

  | Method | Vai trò |
  |---|---|
  | Naive threshold r(x) ≤ τ | Baseline |
  | Uncalibrated uncertainty û(x) < τ | Baseline |
  | GP posterior probability | Baseline |
  | **cfBH (Theorem 6)** | Phương pháp đề xuất |
  | Oracle Selection | Giới hạn tham chiếu (chỉ để đánh giá) |

  Oracle biết trước sai số thực và chọn tất cả patch đáp ứng dung sai. Oracle cho biết còn bao nhiêu dư địa cải thiện, và kết quả thấp là do mô hình hay do phần lớn patch thực sự không đạt dung sai. Kèm đường biên 1/(q(N+1)) và kiểm tra FDR khi lấy mẫu không hoàn lại.

- **E5:** Stress test bằng cách calibrate sai domain và cộng nhiễu tổng hợp (khi giả định exchangeability bị vi phạm).
- **E6:** Ablation:
  - Metric dùng để xây score: ΔE00, ΔE76; CAM16-UCS là **tùy chọn** (cần xác định điều kiện quan sát).
  - **ΔE00 luôn là thước đo đánh giá cuối cùng** cho bài toán Accept/Measure. Không so trực tiếp bán kính giữa các metric khác thang đo (radius = 2 của ΔE76 khác radius = 2 của ΔE00).
  - Mô hình û(x); có hoặc không có Mondrian.
- **E7 (tùy chọn):** Simulator hoặc dữ liệu inkjet. Không ưu tiên ở giai đoạn hiện tại.

## 7. Metric và cách báo cáo

### 7.1. Metric

- CP: coverage marginal và coverage theo nhóm màu, bán kính trung bình và P95.
- Chọn patch: FDP trung bình (FDR), FDP P95, tỷ lệ chấp nhận, power, tỷ lệ lần chạy không chọn được patch nào.
- Mức tiết kiệm thực = (số patch chưa đo được Accept) / (tổng số patch chart).
- So độ rộng bán kính ở cùng mức coverage. So mức tiết kiệm ở cùng mức empirical FDR.

### 7.2. Báo cáo độ biến động (500–1000 random splits)

| Metric | Cách báo cáo |
|---|---|
| Coverage | Mean + khoảng bất định |
| FDR | Mean FDP + khoảng bất định |
| FDP | P95 |
| Acceptance Rate | Mean ± SD |
| Measurement Reduction | Mean ± SD |
| Power | Mean ± SD |
| Empty Selection Rate | Phần trăm |

**Lưu ý:** 1000 random split trên một chart **không** tương đương 1000 lần in độc lập. Kết quả phản ánh độ biến động do cách lấy mẫu trên các chart đang nghiên cứu, không phải độ biến động giữa các lần in.

## 8. Kết quả kỳ vọng

Coverage đạt mức danh nghĩa và FDR ≤ q. cfBH giữ được FDR, còn các luật thô vượt mức. Xác định được vùng (A, N, q, τ) tiết kiệm được phép đo, và khoảng cách đến oracle. Con số cụ thể chỉ có sau khi đo, không hứa trước.

## 9. Gate và tiến độ (28 ngày)

| Gate | Thời gian | Nội dung |
|---|---|---|
| **G1** | Ngày 1–4 | Xác minh tài liệu (ma trận tài liệu), dữ liệu và điều kiện đo. Liệt kê giả định thống kê. **Kiểm tra điều kiện Theorem 6 và ties** của score. Tính sẵn bảng biên. |
| — | Ngày 5–8 | Base model và CP. |
| **G2** | Ngày 9–12 | CP hợp lệ, FDR ≤ q, tỷ lệ chấp nhận ≥ 20% ở ít nhất một cấu hình, **kèm Oracle và power**. Kết quả ở **q = 0,05/0,10, τ = 2** quan trọng hơn kết quả ở q = 0,20, τ = 3. Mức mong muốn: đạt trên 2 domain đích. |
| — | Ngày 13–17 | Chạy E2 và E3. |
| **G3** | Ngày 18–21 | Chạy E4 đến E6. Mức tiết kiệm phải tốt hơn baseline **ở cùng mức empirical FDR**. **Không tuning trên test.** |
| **G4** | Ngày 22–28 | Hoàn thiện manuscript, mã nguồn, thực nghiệm tái lập được. |

**Nếu không qua G2:** đánh giá lại giá trị khoa học của phương án fallback (paper về điều kiện tối thiểu, kèm phân tích riêng cho màu in). Việc không vượt baseline **không** tự động tạo thành một paper có novelty.

## 10. Cấu trúc paper

Introduction, Related work, Background (CP, FDR, cfBH), Method, Data, Experiments, Discussion, Conclusion.

## 11. Khi reviewer hỏi "không có bản in thật"

- Bảo đảm coverage và FDR là kết quả lý thuyết (với FDR: Theorem 6 cho finite population), chỉ cần exchangeability. E5 cho thấy điều gì xảy ra khi giả định bị vi phạm.
- Dữ liệu là reference data từ quy trình in thật. Paper thừa nhận kết quả có thể lạc quan so với dữ liệu đo một tờ in.
- Phạm vi bảo đảm được ghi rõ. Mã nguồn và các split được công bố. Kiểm chứng trên bản in thật là hướng tiếp theo.

## 12. Điểm mạnh và điểm yếu (góc nhìn reviewer)

| Điểm mạnh | Điểm yếu |
|---|---|
| Câu hỏi nghiên cứu có giá trị ứng dụng rõ | Chưa có validation trên bản in vật lý |
| Framework thống kê chặt chẽ | Reference data có thể lạc quan hơn dữ liệu sản xuất |
| Có cơ sở toán học cho chart hữu hạn | Calibration budget nhỏ có thể làm giảm power |
| Không chỉ cạnh tranh Mean ΔE00 | Novelty thiên về ứng dụng thống kê vào Color Science |
| Chi phí nghiên cứu thấp | Phụ thuộc khả năng xếp hạng của uncertainty/selection model |

## 13. Final Research Scope

| Thành phần | Cấu hình cuối |
|---|---|
| Task | CMYK-to-CIELAB Regression |
| Base model | GPR, MLP |
| Uncertainty quantification | Normalized Conformal Prediction |
| Core method | cfBH — Theorem 6 |
| Core contribution | FDR-Controlled Measurement Reduction |
| Calibration budget | 20–200 patch |
| Dataset | ICC/FOGRA reference data |
| Hardware | CPU |
| Timeline | 28 ngày |
| Repository | `conformal-print-color` |
| Target journal | Color Research & Application |

**Ngoài scope ở giai đoạn này:** Transformer, mạng nơ-ron phức tạp, Active Learning, simulator.

## 14. Kết luận

**Freeze Research Plan.** Bước tiếp theo là G1.
