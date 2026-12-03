# conformal-print-color

**Tolerance-Aware Conformal Prediction of Printed Colour: Distribution-Free ΔE00 Bounds and FDR-Controlled Measurement Reduction**

Dự án nghiên cứu: dùng Conformal Prediction và cfBH (Jin & Candès, 2023) để quyết định patch màu nào có thể **Accept** theo dự đoán CMYK → CIELAB và patch nào phải **Measure**, với FDR được kiểm soát ở mức q.

- Kế hoạch nghiên cứu đã chốt: [PLAN.md](PLAN.md)
- Trạng thái: G1 đạt. **G2 proof of concept xong**, xem [results/G2_REPORT.md](results/G2_REPORT.md).
- Code: `cpc/` (ΔE00, dữ liệu, model, CP, cfBH), `scripts/`, `tests/`. Dữ liệu không đi kèm repo: xem [data/README.md](data/README.md).
- Ghi chú hướng dự phòng: [NOTES.md](NOTES.md).
- Dữ liệu: ICC/FOGRA characterization reference data (IT8.7/4, M1; M0 để kiểm chứng phụ).
- Phần cứng: CPU.
- Target journal: Color Research & Application.
