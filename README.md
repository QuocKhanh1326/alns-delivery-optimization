<h1 align="center">ALNS LOGISTICS</h1>

<h3 align="center"><em>Hệ thống Quản lý và Tối ưu Phân phối Đơn hàng Ứng dụng Thuật toán ALNS</em></h3>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white">
  <img alt="Django" src="https://img.shields.io/badge/Django-5.0-092E20?logo=django&logoColor=white">
  <img alt="PostgreSQL PostGIS" src="https://img.shields.io/badge/PostgreSQL-PostGIS-4169E1?logo=postgresql&logoColor=white">
  <img alt="React Vite" src="https://img.shields.io/badge/React-18%20%2B%20Vite-61DAFB?logo=react&logoColor=black">
  <img alt="Android Kotlin" src="https://img.shields.io/badge/Android-Kotlin%20Compose-3DDC84?logo=android&logoColor=white">
  <a href="./docs/assets/demo-muted.mp4"><img alt="Watch Demo" src="https://img.shields.io/badge/Demo-Video-FF4B4B?logo=googleplay&logoColor=white"></a>
</p>

<p align="center" id="demo">
  <a href="./docs/assets/demo-muted.mp4">
    <img
      src="./docs/assets/demo-preview.gif"
      alt="Demo hệ thống ALNS Logistics"
      width="900"
    />
  </a>
  <br/>
  <sub><em><a href="./docs/assets/demo-muted.mp4">Xem video demo đầy đủ (MP4, 720p)</a></em></sub>
</p>

<p align="center">
  <a href="#tổng-quan">Tổng quan</a> •
  <a href="#tính-năng-chính">Tính năng</a> •
  <a href="#kiến-trúc-hệ-thống">Kiến trúc</a> •
  <a href="#cấu-trúc-dự-án">Cấu trúc</a> •
  <a href="#cài-đặt--chạy">Cài đặt &amp; Chạy</a> •
  <a href="#tài-khoản-demo">Tài khoản Demo</a> •
  <a href="#thực-nghiệm-thuật-toán-alns">Thuật toán ALNS</a>
</p>

---

> [!IMPORTANT]
> **Yêu cầu PostgreSQL + PostGIS**
> Backend sử dụng GeoDjango. Cần cài **PostgreSQL 17 + PostGIS**, tạo database `lvhttt_db` và chạy `CREATE EXTENSION postgis;` trước khi `migrate`.

---

## Tổng quan

**ALNS Logistics** là hệ thống quản lý và tối ưu phân phối đơn hàng chặng cuối (Last-mile Delivery), giải bài toán định tuyến phương tiện có khung thời gian và tải trọng (**VRPTW**) bằng thuật toán **Adaptive Large Neighborhood Search (ALNS)** kết hợp **Variable Neighborhood Descent (VND)**.

Dự án gồm 4 thành phần chính:
- **Lõi tối ưu (`algorithm/`)**: Thuật toán ALNS + VND lập lịch giao hàng tối ưu chi phí, quãng đường, số lượng xe và ràng buộc khung thời gian.
- **Backend API (`backend/`)**: Django + GeoDjango (PostGIS) + Django Channels (WebSocket) kết nối trực tiếp bộ giải ALNS.
- **Web điều phối (`frontend/`)**: Quản lý đơn hàng, đội xe, theo dõi vị trí tài xế real-time trên bản đồ Leaflet và trang tra cứu cho khách hàng.
- **App tài xế (`android_app/`)**: Ứng dụng Android (Kotlin + Jetpack Compose) nhận lộ trình, gửi GPS real-time và chụp ảnh xác nhận giao hàng (POD).

---

## Tính năng chính

### Web Điều phối & Quản trị (`frontend/`)
- **Dashboard (`Dashboard`)**: Bản đồ Leaflet hiển thị kho, điểm giao, tuyến đường tối ưu và vị trí GPS tài xế cập nhật qua WebSocket.
- **Quản lý đơn hàng (`Orders`)**: Tạo/lọc đơn hàng, chạy thuật toán phân phối tự động và xem ảnh xác nhận giao hàng (POD).
- **Quản lý đội xe & tài xế (`Fleet`)**: Quản lý xe, tải trọng, ca làm việc và phân công tài xế.
- **Thống kê (`Analytics`)**: Tổng hợp hiệu suất giao hàng, quãng đường và tỉ lệ đúng hạn.
- **Tra cứu đơn hàng (`CustomerTrack`)**: Cho phép khách hàng tra cứu trạng thái đơn hàng và xem ảnh POD.

### Ứng dụng Tài xế Android (`android_app/`)
- Viết bằng **Kotlin + Jetpack Compose** (MVVM, Retrofit, WebSocket).
- Xem tổng quan lộ trình và danh sách điểm dừng (`StopsListScreen`).
- Theo dõi bản đồ và đồng bộ tọa độ GPS lên server theo thời gian thực (`MapNavigationScreen`).
- Chụp và tải ảnh xác nhận giao hàng POD (`DeliveryConfirmationScreen`).

### Backend (`backend/`)
- **Django 5 + DRF + GeoDjango (PostGIS)**: API quản lý dữ liệu và tọa độ địa lý.
- **Django Channels + Daphne**: WebSocket (`ws/gps/`) nhận và phát tọa độ GPS thời gian thực.
- **Solver Adapter (`solver_adapter.py`)**: Lấy dữ liệu đơn hàng/xe từ database đưa vào ALNS và lưu kết quả lộ trình.

### Thuật toán ALNS (`algorithm/`)
- Cài đặt đầy đủ **ALNS** (`algorithm/alns/`) với các toán tử Destroy/Repair thích nghi, **VND Local Search**, **Simulated Annealing + Reheating** và pha **Giảm thiểu số lượng xe (VM Phase)**.
- Các biến thể thực nghiệm cắt bỏ (Ablation Study): `alns_noVND`, `alns_noReheat`, `alns_noVMPhase`.
- Bộ dữ liệu (`dataset/`), ma trận khoảng cách (`distance_matrix/`), script benchmark (`benchmarks/`) và kết quả tham khảo (`output/`).

---

## Kiến trúc hệ thống

```mermaid
flowchart LR
    Web["Web Điều phối\n(React + Vite + Leaflet)"] <-->|"REST API / WebSocket"| API
    Android["Android App Tài xế\n(Kotlin + Jetpack Compose)"] <-->|"REST API / GPS WS + POD"| API
    API["Backend Server\n(Django + DRF + Channels/Daphne)"] <-->|"GeoDjango ORM"| DB[("PostgreSQL 17\n+ PostGIS")]
    API <-->|"solver_adapter.py"| ALNS["ALNS Solver\n(Python + Pandas + NumPy)"]
```

---

## Cấu trúc dự án

```text
Project_LV/
├── algorithm/                 # Lõi thuật toán ALNS & thực nghiệm
│   ├── alns/                  # ALNS đầy đủ (VND + Reheat + VM Phase)
│   ├── alns_noReheat/         # Biến thể bỏ Reheating
│   ├── alns_noVMPhase/        # Biến thể bỏ pha giảm số xe
│   ├── alns_noVND/            # Biến thể bỏ VND
│   ├── benchmarks/            # Script chạy thực nghiệm
│   ├── dataset/               # Dữ liệu đầu vào
│   ├── distance_matrix/       # Ma trận khoảng cách
│   └── output/                # Kết quả thực nghiệm tham khảo
├── backend/                   # Django + GeoDjango + Channels API
│   ├── api_service/           # Models, Views, Consumers, Solver Adapter
│   ├── core_backend/          # settings, urls, asgi
│   ├── .env.example           # File biến môi trường mẫu
│   ├── manage.py
│   ├── seed_data.py           # Tạo dữ liệu mẫu (Admin, 30 tài xế, xe, đơn hàng)
│   └── requirements.txt
├── frontend/                  # Web React + Vite + Leaflet
│   ├── src/
│   │   ├── pages/             # Dashboard, Orders, Fleet, Analytics, CustomerTrack, Login
│   │   └── services/api.js
│   └── package.json
├── android_app/               # Ứng dụng tài xế Android (Kotlin + Jetpack Compose)
│   └── app/src/main/java/com/example/app/
├── docs/assets/               # Video demo & ảnh preview
├── requirements.txt           # Thư viện Python cho Backend & Algorithm
└── README.md
```

---

## Cài đặt & Chạy

### 1. Yêu cầu môi trường
- **Python** `3.11+`
- **Node.js** `18+`
- **PostgreSQL 17** + **PostGIS** (cài qua Stack Builder trên Windows)
- **Android Studio** (nếu chạy app Android)

### 2. Cấu hình Database & `.env`
Tạo database và bật extension PostGIS trong **pgAdmin** hoặc `psql`:

```sql
CREATE DATABASE lvhttt_db;
\c lvhttt_db
CREATE EXTENSION postgis;
```

Tạo file `backend/.env` từ [backend/.env.example](backend/.env.example) rồi điền thông tin PostgreSQL của máy bạn:

```bash
# Windows (PowerShell)
Copy-Item backend\.env.example backend\.env

# macOS / Linux
cp backend/.env.example backend/.env
```

### 3. Chạy Backend (Django + WebSocket)

```bash
python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
# macOS / Linux
# source venv/bin/activate

pip install -r requirements.txt

cd backend
python manage.py migrate
python seed_data.py
python manage.py runserver 0.0.0.0:8000
```

Backend chạy tại `http://localhost:8000` (WebSocket: `ws://localhost:8000/ws/gps/`).

### 4. Chạy Frontend (Web Điều phối)

```bash
cd frontend
npm install
npm run dev
```

Truy cập `http://localhost:5173`.

### 5. Chạy Android App

1. Mở thư mục `android_app/` trong **Android Studio** và chờ Gradle Sync.
2. Cấu hình IP backend trong [Constants.kt](android_app/app/src/main/java/com/example/app/utils/Constants.kt):
   - **Emulator**: giữ nguyên `CURRENT_IP = "10.0.2.2"`.
   - **Thiết bị thật** (cùng Wi-Fi với máy tính): đổi `CURRENT_IP` sang IPv4 LAN của máy tính (vd: `192.168.1.x`).
3. Bấm **Run**.

---

## Tài khoản Demo

Được tạo tự động sau khi chạy `python backend/seed_data.py`:

| Vai trò | Tên đăng nhập | Mật khẩu | Ghi chú |
| :--- | :--- | :--- | :--- |
| **Admin / Điều phối** | `admin` | `123456` | Đăng nhập Web (`http://localhost:5173`) |
| **Tài xế (30 tài khoản)** | `driver_1` → `driver_30` | `123456` | Đăng nhập Android App (ca 07:30 – 17:30) |

---

## Thực nghiệm Thuật toán ALNS

```bash
cd algorithm/benchmarks
python run_multiple_25.py
# Biến thể ablation:
# python run_no_adaptive_vnd.py
# python run_no_reheat.py
# python run_no_vmphase.py
```

Kết quả tham khảo lưu tại [`algorithm/output/`](algorithm/output/).

---

## Thông tin Dự án

- **Đề tài:** Xây dựng Hệ thống Quản lý và Tối ưu Phân phối Đơn hàng Ứng dụng Thuật toán ALNS
- **Tác giả:** Nguyễn Quốc Khanh (`B2203448`)
