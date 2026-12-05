# BÁO CÁO CÔNG VIỆC - THÀNH VIÊN 3 (PHÁT HIỆN SỰ CỐ & THUẬT TOÁN CALIFORNIA)

Phần việc của Thành viên 3 chịu trách nhiệm tích hợp thuật toán phát hiện sự cố, chạy mô phỏng qua các kịch bản và xuất file kết quả dưới dạng JSON phục vụ cho toàn bộ dự án nhóm ITS_Group3.

---

## 1. Cấu trúc thư mục (`output/member3/`)
Toàn bộ mã nguồn và kết quả của Thành viên 3 nằm gọn trong thư mục `output/member3/`:
* `run_detection.py`: Script chính điều phối việc chạy mô phỏng và phát hiện sự cố theo kịch bản.
* `california_algo.py`: Thuật toán phát hiện sự cố California (California Incident Detection Algorithm).
* `detector_reader.py`: Đọc và xử lý dữ liệu từ các bộ cảm biến (induction loops).
* `detected_incidents_k1.json`: Kết quả phát hiện sự cố cho kịch bản K1 (Thưa/Có sự cố).
* `detected_incidents_k2.json`: Kết quả phát hiện sự cố cho kịch bản K2 (Đông/Có sự cố).
* `detected_incidents_k3.json`: Kết quả đối chứng cho kịch bản K3 (Đông/Không sự cố – chuẩn hóa trả về mảng rỗng `[]`).

---

## 2. Hướng dẫn chạy mô phỏng và quét sự cố
Để tái lập hoặc chạy kiểm tra lại kết quả trên máy cá nhân, các thành viên thực hiện các bước sau từ thư mục gốc của dự án:

1. **Sinh lại các tệp cấu hình mô phỏng chuẩn di động (Portable):**
   ```bash
   python sumo_connector.py --scenario k1
   python sumo_connector.py --scenario k2
   python sumo_connector.py --scenario k3
   ```

2. **Chạy thuật toán California #7 quét sự cố cho từng kịch bản:**
   ```bash
   python output/member3/run_detection.py --scenario k1
   python output/member3/run_detection.py --scenario k2
   python output/member3/run_detection.py --scenario k3
   ```

> **Lưu ý:** Chạy lệnh từ thư mục gốc của repository (`ITS_Group3/`). Script `run_detection.py` sẽ tự động đọc tệp cấu hình `member2_run.sumocfg` tương ứng trong `output/member2/<scenario_id>/` và xuất tệp JSON kết quả ngay tại thư mục `output/member3/`.

---

## 3. Logic và tham số thuật toán California #7

Lớp `CaliforniaAlgorithm` (`california_algo.py`) đánh giá định kỳ mỗi chu kỳ **30 giây** trên **18 cặp cảm biến–làn** (`S1–S2` đến `S6–S7` trên 3 làn `_L0`, `_L1`, `_L2`) theo 3 tiêu chí tuần tự:

1. $\text{OCCDF} = \text{OCC}_{\text{up}} - \text{OCC}_{\text{down}} > T_1$
2. $\text{OCCRDF} = \dfrac{\text{OCC}_{\text{up}} - \text{OCC}_{\text{down}}}{\text{OCC}_{\text{up}}} > T_2$
3. $\text{OCC}_{\text{down}} < T_3$

Kết hợp **Persistence Test**: bộ đếm trạng thái của cặp cảm biến tăng `1` khi thỏa đồng thời 3 điều kiện và giảm dần (`max(0, count - 1)`) khi không thỏa; cảnh báo được phát ra khi bộ đếm đạt ngưỡng `persistence_limit`.

| Tham số | Mặc định lớp `CaliforniaAlgorithm` | Giá trị hiệu chỉnh dùng trong `run_detection.py` | Ý nghĩa |
|---|---:|---:|---|
| `t1` | `8.0` | `3.0` | Ngưỡng chênh lệch độ chiếm dụng tuyệt đối (điểm %) |
| `t2` | `0.39` | `0.2` | Ngưỡng chênh lệch độ chiếm dụng tương đối |
| `t3` | `9.0` | `9.0` | Ngưỡng độ chiếm dụng hạ lưu (%) |
| `persistence_limit` | `2` | `2` | Số chu kỳ liên tiếp (mỗi chu kỳ 30 giây) để xác nhận sự cố |

---

## 4. Định dạng tệp kết quả JSON

Mỗi phần tử trong `detected_incidents_<scenario>.json` lưu thông tin một cảnh báo được xác nhận:

```json
[
    {
        "detection_time": 990,
        "upstream": "S3_L0",
        "downstream": "S4_L0",
        "lane": "_L0"
    }
]
```

* `detection_time`: Thời điểm mô phỏng phát hiện sự cố (giây).
* `upstream` / `downstream`: Mã cảm biến E1 thượng lưu và hạ lưu của đoạn đường chịu ảnh hưởng.
* `lane`: Làn xe xảy ra cảnh báo (`_L0`, `_L1`, `_L2`).
* Để chạy tích hợp trực tuyến đầy đủ (bao gồm tiêm sự cố tự động qua TraCI và trực quan hóa SUMO-GUI/Console/CSV), sử dụng tệp `main.py` ở thư mục gốc của dự án (xem [README.md](../../README.md)).
