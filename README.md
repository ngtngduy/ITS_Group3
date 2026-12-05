# ITS_Group3 — Phát Hiện Sự Cố Giao Thông Tự Động (AID) Trên Đường Cao Tốc Với SUMO & Thuật Toán California #7

> **Tiểu luận môn học:** Hệ thống Giao thông Thông minh (Intelligent Transportation Systems — ITS)  
> **Nhóm thực hiện:** Nhóm 3 (5 thành viên)  
> **Kho lưu trữ:** [github.com/ngtngduy/ITS_Group3](https://github.com/ngtngduy/ITS_Group3)

---

## 1. Giới thiệu đề tài

Tắc nghẽn không lặp lại do sự cố (xe chết máy, va chạm, vật cản) chiếm tỷ trọng lớn trong tổng thời gian chậm trễ trên đường cao tốc và làm tăng mạnh nguy cơ tai nạn thứ cấp tại đuôi hàng đợi. Đề tài xây dựng một **đường ống mô phỏng – phát hiện – cảnh báo sự cố giao thông tự động (Automatic Incident Detection — AID)** khép kín trên môi trường mô phỏng vi mô **Eclipse SUMO** kết hợp điều khiển trực tuyến **Python/TraCI** và thuật toán **California #7**.

### Mục tiêu chính
- Thiết kế đoạn đường cao tốc 1 chiều chuẩn dài **4.000 m** (3 làn xe, tốc độ tối đa **100 km/h**) kèm **7 trạm cảm biến vòng từ ảo E1** (21 detector, chu kỳ 30 giây).
- Tự động hóa cơ chế **tiêm sự cố nhân tạo** (ép xe dừng giữa trạm `S3` và `S4`) và triển khai **3 kịch bản thực nghiệm** (lưu lượng thưa có sự cố, lưu lượng đông có sự cố, lưu lượng đông đối chứng không sự cố).
- Cài đặt thuật toán **California #7** kèm kiểm tra tính bền vững (**Persistence Test**) đánh giá đồng thời **18 cặp trạm–làn** mỗi chu kỳ 30 giây.
- Đánh giá định lượng bằng bộ chỉ số chuẩn ITS (**DR**, **FAR**, **MTTD**), phân tích độ nhạy tham số $P$ và trực quan hóa sóng xung kích.
- Tích hợp toàn bộ hệ thống vào pipeline chạy một lệnh (`main.py`) cùng cơ chế **cảnh báo trực quan đa tầng**: tô đỏ phương tiện gặp sự cố trên **SUMO-GUI**, in khung cảnh báo màu ANSI trên **Terminal** và xuất log **CSV** đầy đủ.

---

## 2. Kiến trúc hệ thống & Quy trình 4 giai đoạn

```mermaid
flowchart LR
    M1["Giai đoạn 1 (TV1)<br/>Mạng lưới cao tốc 4 km<br/>21 cảm biến E1 & 2 luồng xe"]
    M2["Giai đoạn 2 (TV2)<br/>TraCI Connector &<br/>Incident Injector (900–1200s)"]
    M3["Giai đoạn 3 (TV3)<br/>California #7 + Persistence Test<br/>(18 cặp–làn / chu kỳ 30s)"]
    M4["Giai đoạn 4A (TV4)<br/>Đánh giá DR, FAR, MTTD<br/>& Biểu đồ sóng xung kích"]
    M5["Giai đoạn 4B (TV5)<br/>Tích hợp main.py & Visualizer<br/>(SUMO-GUI Đỏ / Console / CSV)"]

    M1 --> M2 --> M3
    M3 --> M4
    M3 --> M5
```

1. **Giai đoạn 1 — Thiết kế mô hình SUMO (Thành viên 1):**
   - Tuyến cao tốc thẳng 1 chiều `E_main` dài **4.000 m**, **3 làn xe** (`E_main_0`, `E_main_1`, `E_main_2`), bề rộng làn `3,5 m`, tốc độ giới hạn `27,78 m/s` (~`100 km/h`).
   - **7 trạm cảm biến vòng từ E1** (`S1`–`S7`) đặt cách đều **500 m** tại các mốc `500 m, 1.000 m, 1.500 m, 2.000 m, 2.500 m, 3.000 m, 3.500 m`, mỗi trạm gồm 3 detector tương ứng 3 làn (`S1_L0` … `S7_L2`, tổng **21 detector**, chu kỳ `30 s`).
   - **2 hồ sơ lưu lượng:**
     - **Luồng thưa (`highway_sparse.rou.xml`):** ~`1.200 xe/h` (~400 xe/h/làn), gồm `1.056` xe con và `144` xe tải (12% xe tải).
     - **Luồng đông (`highway_dense.rou.xml`):** ~`5.400 xe/h` (~1.800 xe/h/làn, tiệm cận năng lực thông hành), gồm `4.968` xe con và `432` xe tải (8% xe tải).

2. **Giai đoạn 2 — Điều khiển TraCI & Tiêm sự cố (Thành viên 2):**
   - `sumo_connector.py` tạo cấu hình chạy riêng cho từng kịch bản mà không làm thay đổi tệp gốc của TV1.
   - `incident_injector.py` tại mốc `t = 900 s` chọn ngẫu nhiên có `seed` một xe đang di chuyển trong đoạn `1.625–1.875 m` (tâm `1.750 m`, bán kính `125 m`, nằm giữa trạm `S3` và `S4`), đặt `speedMode = 0` và `setSpeed(veh_id, 0)` giữ dừng trong `300 s` (`900–1.200 s`), sau đó khôi phục tốc độ (`setSpeed(veh_id, -1)`) và `speedMode` ban đầu.

3. **Giai đoạn 3 — Thuật toán California #7 (Thành viên 3):**
   - Cài đặt trong `output/member3/california_algo.py`, quét tuần tự **6 cặp trạm liên tiếp** (`S1–S2` đến `S6–S7`) trên **3 làn** (`L0`, `L1`, `L2`) = **18 cặp–làn/chu kỳ 30 s** (tổng `120` chu kỳ × `18` = **2.160 lượt quan sát/kịch bản** trong cửa sổ `0–3.600 s`).
   - Tại mỗi chu kỳ 30 giây, cặp cảm biến thượng lưu ($OCC_{\text{up}}$) và hạ lưu ($OCC_{\text{down}}$) thỏa mãn điều kiện sự cố khi đồng thời vượt qua **3 bộ lọc ngưỡng**:
     1. **Chênh lệch độ chiếm dụng tuyệt đối:** $\text{OCCDF} = \text{OCC}_{\text{up}} - \text{OCC}_{\text{down}} > T_1$
     2. **Chênh lệch độ chiếm dụng tương đối:** $\text{OCCRDF} = \dfrac{\text{OCC}_{\text{up}} - \text{OCC}_{\text{down}}}{\text{OCC}_{\text{up}}} > T_2$
     3. **Kiểm tra giải tỏa hạ lưu:** $\text{OCC}_{\text{down}} < T_3$
   - **Persistence Test:** Nếu thỏa mãn cả 3 tiêu chí, bộ đếm của cặp–làn tăng thêm `1`; ngược lại giảm dần (`max(0, count - 1)`). Cảnh báo chỉ được xác nhận khi bộ đếm đạt ngưỡng bền vững $P$ chu kỳ liên tiếp.
   - **Bộ ngưỡng hiệu chỉnh chuẩn của nhóm:** `T1 = 3.0` (điểm %), `T2 = 0.2`, `T3 = 9.0` (%), `P = 2` chu kỳ (60 giây).

4. **Giai đoạn 4 — Đánh giá định lượng & Tích hợp trực quan hóa (Thành viên 4 & Thành viên 5):**
   - **Thành viên 4 (`member4.zip`):** Đánh giá ngoại tuyến từ dữ liệu XML E1 chuẩn trên cả 3 kịch bản (6.480 lượt quan sát), tính toán `DR`, `FAR`, `MTTD`, phân tích độ nhạy với `P = 3` và vẽ biểu đồ sóng xung kích (`shockwave_K1/K2/K3.png`).
   - **Thành viên 5 (`main.py`, `visualizer.py`):** Tích hợp trực tiếp mô hình TV1, bộ điều khiển/tiêm sự cố TV2 và lớp `CaliforniaAlgorithm` TV3; mỗi khi có đợt cảnh báo mới (`alarm_onset`), hệ thống tự động định vị xe dừng trong đoạn cảnh báo để **tô Đỏ + tạo vòng highlight trên SUMO-GUI**, in khung cảnh báo màu ANSI ra **Terminal** và xuất dữ liệu CSV phục vụ đối soát.

---

## 3. Cấu trúc thư mục dự án

```text
ITS_Group3/
├── README.md                                  # Tài liệu tổng quan & hướng dẫn toàn dự án
├── README_MEMBER2.md                          # Tài liệu chi tiết phần việc Thành viên 2
│
├── # --- Giai đoạn 1: Mô hình SUMO (Thành viên 1) ---
├── highway.nod.xml                            # Định nghĩa nút mạng lưới (A: 0m -> B: 4000m)
├── highway.edg.xml                            # Định nghĩa cạnh đường cao tốc E_main
├── highway.typ.xml                            # Thuộc tính 3 làn, v_max = 27.78 m/s, rộng 3.5m
├── highway.net.xml                            # Mạng đường cao tốc đã biên dịch cho SUMO
├── highway.add.xml                            # 7 trạm cảm biến E1 (21 induction loops, chu kỳ 30s)
├── highway_sparse.rou.xml                     # Luồng xe thưa (~1.200 xe/h, 12% xe tải)
├── highway_dense.rou.xml                      # Luồng xe đông (~5.400 xe/h, 8% xe tải)
├── highway_sparse.sumocfg                     # Cấu hình mô phỏng SUMO cho luồng thưa
├── highway_dense.sumocfg                      # Cấu hình mô phỏng SUMO cho luồng đông
│
├── # --- Giai đoạn 2: Kết nối TraCI & Tiêm sự cố (Thành viên 2) ---
├── sumo_connector.py                          # Bộ điều phối chạy 3 kịch bản SUMO/TraCI
├── incident_injector.py                       # Module tiêm sự cố xe dừng có seed tái lập
├── test_traci.py                              # Script kiểm tra nhanh kết nối Python <-> SUMO
│
├── # --- Giai đoạn 4B: Tích hợp Pipeline & Trực quan hóa (Thành viên 5) ---
├── main.py                                    # Tệp điều phối chính tích hợp toàn hệ thống
├── visualizer.py                              # Module cảnh báo SUMO-GUI (tô đỏ), Console ANSI & CSV
│
├── # --- Giai đoạn 4A: Gói đánh giá định lượng (Thành viên 4) ---
├── member4.zip                                # Mã nguồn tính DR/FAR/MTTD, test & biểu đồ sóng xung kích
│
├── # --- Thư mục đầu ra & Giai đoạn 3 (Thành viên 3) ---
├── output/
│   ├── e1_S1.xml ... e1_S7.xml                # Dữ liệu cảm biến E1 mẫu từ cấu hình gốc
│   ├── member2/                               # Đầu ra chạy 3 kịch bản từ sumo_connector.py
│   │   ├── K1_sparse_with_incident/
│   │   ├── K2_dense_with_incident/
│   │   ├── K3_dense_without_incident/
│   │   └── member2_experiment_summary.csv
│   ├── member3/                               # Mã nguồn & đầu ra thuật toán California #7 (TV3)
│   │   ├── README_MEMBER3.md
│   │   ├── california_algo.py                 # Lớp CaliforniaAlgorithm + Persistence Test
│   │   ├── detector_reader.py                 # Module đọc độ chiếm dụng cảm biến E1
│   │   ├── run_detection.py                   # Script chạy phát hiện sự cố xuất JSON
│   │   └── detected_incidents_k1/k2/k3.json
│   └── integrated_run/                        # Kết quả chạy tích hợp từ main.py (TV5)
│       ├── K1_sparse_with_incident/
│       ├── K2_dense_with_incident/
│       └── K3_dense_without_incident/
│
└── # --- Các tệp báo cáo tiểu luận ---
    ├── LÝ THUYẾT AID VÀ THIẾT KẾ MÔ HÌNH SUMO.docx      # Báo cáo Thành viên 1
    ├── BAO_CAO_THANH_VIEN_2.docx                        # Báo cáo Thành viên 2
    ├── Tiểu luận thành viên 4 chương 5.docx             # Báo cáo Thành viên 4 (Chương 5)
    └── BAO_CAO_THANH_VIEN_5.docx                        # Báo cáo Thành viên 5 (Mục 4.4 & Chương 6)
```

---

## 4. Yêu cầu môi trường & Cài đặt

### 4.1. Yêu cầu hệ thống
- **Python:** 3.10 trở lên.
- **Eclipse SUMO:** Khuyến nghị phiên bản **1.28.0** (đã cài đặt cả `sumo` và `sumo-gui` trong `PATH`).
- **Thư viện Python:** `traci` (và `matplotlib>=3.7` nếu chạy thêm script vẽ biểu đồ trong `member4.zip`).

### 4.2. Cài đặt nhanh

1. **Clone kho lưu trữ:**
   ```bash
   git clone https://github.com/ngtngduy/ITS_Group3.git
   cd ITS_Group3
   ```

2. **Cài đặt Eclipse SUMO:**
   - **macOS (Homebrew):**
     ```bash
     brew install sumo
     export SUMO_HOME="$(brew --prefix sumo)/share/sumo"
     ```
   - **Ubuntu / Debian:**
     ```bash
     sudo apt-get update && sudo apt-get install -y sumo sumo-tools sumo-doc
     export SUMO_HOME="/usr/share/sumo"
     ```
   - **Windows (PowerShell):** Tải bộ cài từ [eclipse.dev/sumo](https://eclipse.dev/sumo/), sau đó cấu hình biến môi trường:
     ```powershell
     $env:SUMO_HOME = "C:\Program Files (x86)\Eclipse\Sumo"
     $env:Path += ";$env:SUMO_HOME\bin"
     ```

3. **Cài đặt thư viện Python:**
   ```bash
   python -m pip install traci
   # (Tùy chọn, nếu chạy gói đánh giá & vẽ biểu đồ của Thành viên 4)
   python -m pip install "matplotlib>=3.7"
   ```

4. **Kiểm tra kết nối SUMO & TraCI:**
   ```bash
   sumo --version
   python test_traci.py
   ```
   Nếu thấy thông báo `KIEM TRA TRACI THANH CONG!`, môi trường đã sẵn sàng.

---

## 5. Hướng dẫn sử dụng

### 5.1. Chạy Pipeline tích hợp hoàn chỉnh (Khuyến nghị — `main.py`)

Tệp `main.py` kết nối trọn vẹn mô hình mạng (TV1), tiêm sự cố (TV2), thuật toán California #7 (TV3) và hiển thị cảnh báo trực quan (TV5).

- **Chạy cả 3 kịch bản liên tiếp (không giao diện):**
  ```bash
  python main.py --scenario all
  ```

- **Chạy riêng từng kịch bản:**
  ```bash
  python main.py --scenario k1   # Luồng thưa + Tiêm sự cố
  python main.py --scenario k2   # Luồng đông + Tiêm sự cố
  python main.py --scenario k3   # Luồng đông đối chứng (không sự cố)
  ```

- **Chạy kèm giao diện SUMO-GUI để quan sát trực quan xe sự cố đổi màu Đỏ:**
  ```bash
  python main.py --scenario k2 --gui
  ```

- **Tùy chỉnh bộ ngưỡng California #7 (ví dụ kiểm thử độ nhạy với `P = 3`):**
  ```bash
  python main.py --scenario all --t1 3.0 --t2 0.2 --t3 9.0 --persistence 3 --duration 3600
  ```

#### Danh sách tham số dòng lệnh của `main.py`

| Tham số | Giá trị mặc định | Mô tả |
|---|---|---|
| `--scenario` | `k1` | Kịch bản chạy: `k1`, `k2`, `k3`, hoặc `all` |
| `--gui` | `False` | Bật giao diện `sumo-gui` cùng hiệu ứng tô đỏ & vòng highlight xe sự cố |
| `--duration` | `3600` | Thời lượng mô phỏng tối đa (giây) |
| `--t1` | `3.0` | Ngưỡng chênh lệch tuyệt đối $\text{OCCDF}$ (điểm %) |
| `--t2` | `0.2` | Ngưỡng chênh lệch tương đối $\text{OCCRDF}$ |
| `--t3` | `9.0` | Ngưỡng độ chiếm dụng hạ lưu $\text{OCC}_{\text{down}}$ (%) |
| `--persistence` | `2` | Số chu kỳ liên tiếp $P$ để xác nhận sự cố (mỗi chu kỳ 30 giây) |

---

### 5.2. Chạy độc lập từng mô-đun theo giai đoạn

- **Thành viên 2 — Chạy mô phỏng & tiêm sự cố sinh dữ liệu E1:**
  ```bash
  python sumo_connector.py --scenario all
  # Hoặc mở GUI cho K2 với seed tùy chọn:
  python sumo_connector.py --scenario k2 --gui --seed 42
  ```
  *(Xem chi tiết thêm trong [README_MEMBER2.md](README_MEMBER2.md).)*

- **Thành viên 3 — Quét sự cố bằng California #7 và xuất tệp JSON:**
  ```bash
  python output/member3/run_detection.py --scenario k1
  python output/member3/run_detection.py --scenario k2
  python output/member3/run_detection.py --scenario k3
  ```
  *(Kết quả được lưu tại `output/member3/detected_incidents_k1/k2/k3.json`.)*

- **Thành viên 4 — Đánh giá định lượng & vẽ biểu đồ sóng xung kích:**
  Giải nén `member4.zip`, sau đó chạy bộ đánh giá và kiểm thử đơn vị:
  ```bash
  unzip member4.zip -d member4_eval
  python member4_eval/member4/run_member4.py
  python -m unittest discover -s member4_eval/member4 -p "test_*.py" -v
  ```

---

## 6. Thiết lập kịch bản & Kết quả thực nghiệm

### 6.1. Ba kịch bản kiểm thử

| Mã | Tên kịch bản | Tệp luồng xe | Lưu lượng | Seed | Tiêm sự cố (`900–1.200 s` tại `~1.750 m`) | Mục đích |
|---|---|---|---:|---:|---|---|
| **K1** | `K1_sparse_with_incident` | `highway_sparse.rou.xml` | ~1.200 xe/h | 42 | **Có** | Đánh giá độ nhạy khi giao thông thưa |
| **K2** | `K2_dense_with_incident` | `highway_dense.rou.xml` | ~5.400 xe/h | 43 | **Có** | Đánh giá phát hiện sự cố trong giờ cao điểm |
| **K3** | `K3_dense_without_incident` | `highway_dense.rou.xml` | ~5.400 xe/h | 43 | **Không** | Đối chứng kiểm tra tỷ lệ báo động giả tự nhiên |

### 6.2. Tham số tiêm sự cố mặc định (`IncidentConfig`)

| Tham số | Giá trị | Giải thích |
|---|---:|---|
| `scheduled_time` | `900 s` | Thời điểm bắt đầu tìm xe để tiêm sự cố (phút thứ 15) |
| `target_position` | `1.750 m` | Trung điểm giữa trạm thượng lưu `S3` (`1.500 m`) và hạ lưu `S4` (`2.000 m`) |
| `search_radius` | `125 m` | Vùng tìm xe ứng viên dọc cạnh `E_main`: `1.625–1.875 m` |
| `duration` | `300 s` | Thời gian duy trì xe dừng (5 phút, kết thúc tại `1.200 s`) |
| `max_wait` | `120 s` | Thời gian chờ tối đa nếu chưa có xe phù hợp |
| Chu kỳ cảm biến E1 | `30 s` | Tổng 120 chu kỳ × 18 cặp–làn = **2.160 lượt quan sát/kịch bản** |

### 6.3. Kết quả định lượng chuẩn (`T1 = 3.0`, `T2 = 0.2`, `T3 = 9.0`, `P = 2`)

Đánh giá trên **SUMO 1.28.0 / TraCI 1.28.0** với **2.160 lượt quan sát/kịch bản** (tổng **6.480 lượt quan sát**). Nhãn dương tính chuẩn được xác định chặt là cặp cảm biến **`S3_L0–S4_L0`** trong cửa sổ **`900 < t ≤ 1.200 s`**.

| Kịch bản | Lượt quan sát | DR (%) | Quyết định không khớp nhãn | FAR quyết định (%) | Tổng đợt cảnh báo (Episodes) | Thời điểm phát hiện đúng nhãn | MTTD (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **K1** (Thưa + Sự cố) | 2.160 | **0,0%** | 0 | **0,000000%** | 0 | Không phát hiện | N/A |
| **K2** (Đông + Sự cố) | 2.160 | **100,0%** | 19 | **0,879630%** | 6 (5 không khớp nhãn chặt) | `960,0 s` (`S3_L0–S4_L0`) | **60,0 s** |
| **K3** (Đông đối chứng) | 2.160 | N/A | 5 | **0,231481%** | 5 | Không tiêm sự cố | N/A |

### 6.4. Phân tích độ nhạy khi tăng `Persistence Test` lên `P = 3`

| Kịch bản | DR (%) | FAR quyết định (%) | Tổng đợt cảnh báo | Thời điểm phát hiện | MTTD (s) | Nhận xét đánh đổi |
|---|---:|---:|---:|---:|---:|---|
| **K1** | 0,0% | 0,000000% | 0 | — | N/A | Vẫn bỏ sót ở lưu lượng thưa |
| **K2** | **100,0%** | **0,555556%** (12/2.160) | 2 (1 không khớp nhãn) | `990,0 s` | **90,0 s** | Giảm mạnh cảnh báo nhiễu, MTTD tăng thêm 30 s |
| **K3** | N/A | **0,000000%** (0/2.160) | **0** | — | N/A | **Loại bỏ hoàn toàn báo động giả** trong luồng đông tự nhiên |

> **Lưu ý về định nghĩa chỉ số:** `FAR quyết định` = *(số quyết định dương tính không khớp nhãn chặt) / (tổng 2.160 quyết định cặp–làn)*. Các cảnh báo phát sinh tại cặp/làn lân cận hoặc ngay sau mốc `1.200 s` trong K2 một phần phản ánh hiện tượng lan truyền sóng xung kích và quá trình giải tỏa hàng đợi sau khi xe sự cố được giải phóng.

---

## 7. Đầu ra của hệ thống & Trực quan hóa

Khi chạy `main.py`, kết quả của từng kịch bản được xuất vào `output/integrated_run/<scenario_id>/`:

- **`simulation_results.csv`:** Lưu toàn bộ **2.160 lượt quan sát** (thời điểm, cặp trạm, làn, `occ_upstream`, `occ_downstream`, `docc`, `occrdf`, `alarm`, `alarm_onset`, `ground_truth_positive`, `incident_active`).
- **`visualizer_alerts.csv`:** Nhật ký 13 cột ghi nhận các đợt cảnh báo mới (`alarm_onset`) đã hiển thị cho người vận hành TMC (bao gồm mã phương tiện dừng, vị trí lý trình, mức độ `CRITICAL`/`WARNING` và trạng thái `CONFIRMED`).
- **`incident_events.csv`:** Thông tin chi tiết sự cố đã tiêm (mã xe, làn, vị trí thực tế, sai số vị trí, vận tốc ban đầu, thời điểm bắt đầu và giải phóng).
- **`e1_S1.xml` … `e1_S7.xml`:** Dữ liệu thô từ 7 trạm cảm biến vòng từ E1.

### Minh họa cảnh báo thời gian thực trên Terminal Console

```text
 [CANH BAO AID] PHAT HIEN SU CO GIAO THONG / UN TAC
┌─────────────────────────────────────────────────────────────────────────────┐
│ Thoi gian mo phong:    960.0s  |  Gio he thong: 18:02:43                    │
│ Vi tri anh huong  : Giua tram S3_L0 va S4_L0 (L0) (km 1.50 -> 2.00)         │
│ Phuong tien su co : f_car.xxxx                                              │
│ Chi so thuat toan : DOCC =  16.43%  |  OCCRDF =  0.69                       │
│ Trang thai xac nhan: CONFIRMED (Persistence Test: PASS)                     │
└─────────────────────────────────────────────────────────────────────────────┘
```

Đồng thời trong chế độ `--gui`, phương tiện gây sự cố được đổi màu sang **Đỏ sáng `RGBA(255, 0, 0, 255)`** kèm vòng đánh dấu nổi bật trên bản đồ **SUMO-GUI** và tự động khôi phục màu gốc khi sự cố kết thúc.

---

## 8. Hạn chế & Hướng phát triển

### Hạn chế hiện tại
1. **Bỏ sót sự cố ở lưu lượng thấp (K1):** Với mật độ `~400 xe/h/làn`, xe phía sau dễ chuyển sang làn lân cận để vượt qua xe dừng, khiến hàng đợi không lan đủ xa tới trạm thượng lưu `S3_L0` (cách `250 m`).
2. **Đánh đổi giữa FAR và MTTD với ngưỡng tĩnh:** Bộ ngưỡng cố định vẫn phát sinh 5 báo động giả trong K3 khi `P = 2`; tăng lên `P = 3` xóa sạch báo động giả nhưng làm chậm thời gian phát hiện thêm 30 giây.
3. **Cơ chế dừng xe đột ngột:** Thiết lập `speedMode = 0` kết hợp `setSpeed(veh_id, 0)` bỏ qua động học phanh tự nhiên, gây va chạm tức thời với xe bám sát và dẫn đến hiện tượng SUMO teleport xe (ghi nhận lúc `902 s` ở K1 và `901 s` ở K2).
4. **Mạng đường và cảm biến lý tưởng hóa:** Tuyến thẳng 1 chiều chưa có nút giao nhập/tách dòng, độ dốc, điều kiện thời tiết, dòng xe hỗn hợp (xe máy) hoặc nhiễu phần cứng cảm biến.

### Hướng phát triển mở rộng
1. **Tiêm sự cố theo động học phanh thực tế:** Thay dừng tức thời bằng giảm tốc tiệm tiến hoặc phong tỏa làn cục bộ (`lane closure` / `parking stop`).
2. **Ngưỡng động thích ứng & California #8:** Hiệu chỉnh ngưỡng theo lưu lượng/vận tốc nền và bổ sung tiêu chí độ biến thiên theo thời gian tại hạ lưu (`DOCCTD`) để giảm FAR mà vẫn giữ độ nhạy ở luồng thưa.
3. **Ứng dụng Học máy / Học sâu (LSTM, STGNN):** Kết hợp đồng thời độ chiếm dụng, vận tốc và lưu lượng đa làn để phân biệt chính xác dao động cao điểm tự nhiên với sự cố thực tế.
4. **Web Dashboard cho Trung tâm Điều hành Giao thông (TMC):** Hiển thị bản đồ tuyến trực tuyến, biểu đồ sóng xung kích thời gian thực và gợi ý kịch bản điều phối (VSL, VMS, điều động cứu hộ).

---

## 9. Phân công công việc — Nhóm 3

| Thành viên | Vai trò chính | Sản phẩm bàn giao chính |
|---|---|---|
| **Thành viên 1** | Lý thuyết AID & Thiết kế mô hình SUMO | `highway.net.xml`, `highway.add.xml`, `highway_sparse/dense.rou.xml`, `highway_sparse/dense.sumocfg`, `LÝ THUYẾT AID VÀ THIẾT KẾ MÔ HÌNH SUMO.docx` |
| **Thành viên 2** | Kịch bản thực nghiệm & Kỹ thuật tiêm sự cố | `sumo_connector.py`, `incident_injector.py`, `test_traci.py`, `output/member2/`, `README_MEMBER2.md`, `BAO_CAO_THANH_VIEN_2.docx` |
| **Thành viên 3** | Thuật toán California #7 & Hiệu chỉnh ngưỡng | `output/member3/california_algo.py`, `detector_reader.py`, `run_detection.py`, `detected_incidents_k1/k2/k3.json`, `output/member3/README_MEMBER3.md` |
| **Thành viên 4** | Đánh giá định lượng (DR, FAR, MTTD) & Sóng xung kích | `member4.zip` (`metrics_calculator.py`, `run_member4.py`, `test_metrics.py`, biểu đồ `shockwave_K1/K2/K3.png`), `Tiểu luận thành viên 4 chương 5.docx` |
| **Thành viên 5** | Tích hợp hệ thống, Trực quan hóa & Kết luận | `main.py`, `visualizer.py`, `output/integrated_run/`, `README.md`, `BAO_CAO_THANH_VIEN_5.docx` |
