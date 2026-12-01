# StayHub – Hệ thống Quản lý Lưu trú & Căn hộ Dịch vụ (Airbnb Clone) – HTTT21

**Bản chạy trực tuyến:** https://stayhub-app.onrender.com (gói miễn phí – lần mở đầu có thể chờ ~50 giây). Tài khoản dùng thử: mục 3, mật khẩu `123456`.

Đồ án môn **Phát triển ứng dụng hướng đối tượng**. Kiến trúc Client – Server:

| Thành phần | Công nghệ |
|---|---|
| Backend (ngôn ngữ chính) | **Python** – Django 5.2 + Django REST Framework |
| Xác thực | **JWT** (djangorestframework-simplejwt) – access 60', refresh 7 ngày, blacklist |
| Cơ sở dữ liệu | **SQL Server** (mssql-django) – có tùy chọn SQLite để chạy thử |
| Frontend | **ReactJS** 19 + Vite + React Router + Tailwind CSS + Recharts |
| Thanh toán | **VNPay** (VNPay riêng của từng chủ nhà hoặc sandbox chung, cổng mô phỏng), **chuyển khoản VietQR**, **trả tại chỗ** |
| Đặt phòng | Nhiều **loại phòng** (đơn, đôi, gia đình...) và **số phòng** cụ thể; còn phòng là giữ chỗ ngay; chủ nhà nhận **thông báo** và **xếp phòng** |
| Bản trực tuyến | **Render** (miễn phí) + PostgreSQL – cấu hình `render.yaml`, `build.sh` |
| Tài liệu API | Swagger UI tại `http://localhost:8000/api/docs/` |

## 0. Cách nhanh trên Windows

1. Lần đầu: chạy `CAI_DAT.bat`. Khi nhận bản cập nhật: chạy `CAP_NHAT.bat` (migrate, tạo lại dữ liệu mẫu, chạy 33 test).
2. Chạy `CHAY_DU_AN.bat` → mở http://localhost:5173.
3. `THUC_NGHIEM.bat`: chạy test trên SQL Server và đo hiệu năng / đặt phòng đồng thời so với SQLite.

## 1. Cài đặt Backend

Yêu cầu: Python 3.11+, SQL Server 2019/2022 (Express/Developer), **ODBC Driver 18 for SQL Server**.

```sql
-- Trong SQL Server Management Studio
CREATE DATABASE AirbnbCloneDB;
```

```bash
cd backend
python -m venv venv
venv\Scripts\activate              # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env             # macOS/Linux: cp .env.example .env
# Mở .env, sửa DB_USER / DB_PASSWORD (tài khoản SQL Server, ví dụ sa)

python manage.py migrate           # tạo bảng
python manage.py seed_data         # dữ liệu mẫu: 10 phòng, ~50 đơn, ~40 đánh giá
python manage.py runserver         # http://localhost:8000
```

> **Chưa cài SQL Server?** Đặt `DB_ENGINE=sqlite` trong `.env` để chạy ngay với SQLite.
> **Chưa cài ODBC Driver?** (Windows) bỏ comment `DB_PYTHON_DRIVER=mssql_python` trong `.env`.
> Lỗi đăng nhập SQL Server: bật *SQL Server and Windows Authentication mode* và bật TCP/IP cổng 1433 trong SQL Server Configuration Manager.

## 2. Cài đặt Frontend

Yêu cầu: Node.js 20+.

```bash
cd frontend
npm install
npm run dev                        # http://localhost:5173
```

Vite tự proxy `/api` và `/media` sang `localhost:8000`, không cần cấu hình CORS khi chạy local.

## 3. Tài khoản mẫu (mật khẩu `123456`)

| Vai trò | Email |
|---|---|
| Quản trị viên | admin@airbnb.local |
| Chủ nhà | host1@airbnb.local … host5@airbnb.local (host1–4 có tài khoản nhận tiền mẫu cho VietQR) |
| Khách thuê | guest1@airbnb.local … guest8@airbnb.local |

## 4. Thanh toán VNPay

- **Không cấu hình gì** → hệ thống dùng *cổng mô phỏng* (MockGateway): bấm Thanh toán sẽ chuyển thẳng tới trang “Thanh toán thành công”, chữ ký vẫn được xác minh như thật – thuận tiện demo không cần mạng.
- **Dùng VNPay sandbox thật**: đăng ký tại https://sandbox.vnpayment.vn/devreg/, điền `VNPAY_TMN_CODE` và `VNPAY_HASH_SECRET` vào `.env`, khởi động lại backend.
  Thẻ test: NCB · `9704198526191432198` · NGUYEN VAN A · 07/15 · OTP `123456`.
- Khi chạy local, VNPay không gọi được IPN về `localhost`; kết quả được xác minh qua Return URL (`/api/payments/vnpay/return/`). Khi triển khai thật, khai báo IPN URL `https://<domain>/api/payments/vnpay/ipn/` với VNPay.

## 4b. Chuyển khoản VietQR & thanh toán tại chỗ

- Chủ nhà vào **Quản lý cho thuê → Nhận thanh toán**: chọn ngân hàng, nhập số tài khoản, tên chủ tài khoản (và VNPay riêng nếu có).
- Ở **Phòng của tôi → Chỉnh sửa**, bật/tắt từng phương án: VNPay, chuyển khoản VietQR, thanh toán khi đến nơi; thêm loại phòng và số phòng.
- Khách chọn “Chuyển khoản ngân hàng” → trang mã VietQR (có sẵn số tiền + nội dung `STAYHUB DP<mã đơn>`), lưu mã hoặc quét bằng app ngân hàng, rồi bấm **Hoàn thành thanh toán**. Bản demo không yêu cầu chuyển tiền thật.

## 4c. Triển khai trực tuyến miễn phí (Render)

1. Đẩy thư mục dự án lên một repo GitHub.
2. Vào https://dashboard.render.com → **New → Blueprint** → chọn repo → Render đọc `render.yaml`, tạo dịch vụ web `stayhub` và CSDL PostgreSQL miễn phí.
3. Sau khi build xong, mở địa chỉ dịch vụ (hiện tại: https://stayhub-app.onrender.com) trên mọi thiết bị. Web service và CSDL phải cùng vùng (oregon) vì kết nối nội bộ chỉ hoạt động trong cùng vùng.

Gói miễn phí: dịch vụ ngủ sau ~15 phút không dùng (lần mở đầu chờ ~50 giây); CSDL miễn phí có thời hạn; ảnh tải lên không lưu bền vững.

## 4d. Quên mật khẩu
Trang đăng nhập → **Quên mật khẩu?** → nhập email → nhận **mã 6 số** (hiệu lực 15 phút, sai quá 5 lần phải xin mã mới, gửi lại sau 60 giây; máy chủ chỉ lưu bản băm của mã) → nhập mã + mật khẩu mới.
- API: `POST /api/auth/password-reset/ {email}` và `POST /api/auth/password-reset/confirm/ {email, code, new_password}`.
- Gửi email thật: đặt biến môi trường `EMAIL_HOST=smtp.gmail.com`, `EMAIL_HOST_USER=<gmail>`, `EMAIL_HOST_PASSWORD=<mật khẩu ứng dụng Gmail>` (trên Render: Environment của dịch vụ), rồi `PASSWORD_RESET_DEMO=False`.
- Chưa cấu hình email → **chế độ demo**: mã hiển thị ngay trên màn hình để thử luồng (chỉ dùng cho bản trình diễn).

## 4e. Trợ lý AI, đa ngôn ngữ, giao diện tối
- **Trợ lý AI** (bong bóng chat góc phải): hiểu yêu cầu tiếng Việt / tiếng Anh (thành phố, ngày, số khách, trẻ em, thú cưng, ngân sách, tiện ích), tìm căn hộ thật còn trống và trả lời câu hỏi thường gặp. API `POST /api/assistant/chat/`.
  - Chạy miễn phí không cần khóa. Muốn câu trả lời tự nhiên hơn: tạo khóa tại https://aistudio.google.com rồi đặt biến môi trường `GEMINI_API_KEY` (tùy chọn `GEMINI_MODEL`, mặc định `gemini-2.5-flash`). Gemini chỉ được dùng dữ liệu phòng do hệ thống tìm ra; lỗi mạng tự quay về chế độ theo luật.
- **Ngôn ngữ** Việt / Anh (nút VI/EN trên thanh điều hướng) và **giao diện Sáng / Tối / Theo hệ thống** (nút mặt trời / mặt trăng); lựa chọn được ghi nhớ trên trình duyệt.

## 4f. Tài khoản và quản lý
- Mỗi email / số điện thoại chỉ đăng ký **một tài khoản cho mỗi vai trò** (có thể vừa là khách thuê vừa là chủ nhà). Form đăng ký báo trùng ngay khi gõ; nếu một email có nhiều tài khoản cùng mật khẩu, trang đăng nhập / quên mật khẩu hỏi chọn vai trò.
- Menu quản lý hiển thị **số việc cần xử lý** (đơn cần xếp phòng / cần xác nhận trả phòng, đánh giá chưa phản hồi, căn hộ chờ duyệt).
- Chủ nhà bấm **“Khách đã trả phòng”** (tab “Đang ở / trả phòng”) để hoàn thành đơn; trả sớm thì các đêm còn lại được mở bán ngay.

## 5. Kiểm thử

```bash
cd backend
python manage.py test tests        # 33 ca kiểm thử API
```

## 6. Cấu trúc thư mục

```
backend/
  config/            settings.py, urls.py
  apps/common/       TimeStampedModel, permissions, DomainError, lệnh seed_data
  apps/accounts/     User (đăng nhập bằng email, 3 vai trò), JWT, quản lý người dùng
  apps/rooms/        Room, RoomImage (nhiều ảnh), Amenity, BlockedDate, bộ lọc, AvailabilityService, PricingService
  apps/bookings/     Booking (state machine), BookingService (chống đặt trùng có khóa transaction)
  apps/payments/     Payment, PaymentGateway (abstract) → VNPayGateway → MockGateway, PaymentService
  apps/reviews/      Review + phản hồi của chủ nhà
  apps/reports/      RevenueReportService – doanh thu theo tháng / theo phòng, xuất CSV
  tests/             Kiểm thử API
frontend/src/
  api/               axios client (tự gắn & làm mới JWT), services gọi API
  context/           AuthContext
  components/        RoomCard, BookingWidget (lịch), ImageGallery, ReviewList, ui
  layouts/           MainLayout, DashboardLayout, Navbar
  pages/             Home, RoomDetail, Login, Register, MyBookings, PaymentReturn, host/*, admin/*
docs/
  diagrams/          Sơ đồ UML (PlantUML .puml + .png + .svg)
  screenshots/       Ảnh chụp giao diện
  BaoCao_HTTT21_AirbnbClone.docx / .pdf
```

## 7. API chính

| Phương thức | Endpoint | Quyền |
|---|---|---|
| POST | `/api/auth/register/`, `/api/auth/login/`, `/api/auth/refresh/`, `/api/auth/logout/` | Công khai / đã đăng nhập |
| GET | `/api/rooms/?location=&check_in=&check_out=&guests=&min_price=&max_price=&room_type=&amenities=1,2&ordering=` | Công khai |
| GET | `/api/rooms/{id}/`, `/unavailable-dates/`, `/quote/` | Công khai |
| CRUD | `/api/host/rooms/` (+ `images/`, `set-cover/`, `blocked-dates/`, `toggle-visibility/`) | Chủ nhà |
| GET/POST | `/api/bookings/`, `/api/bookings/{id}/cancel/` | Khách thuê |
| POST | `/api/host/bookings/{id}/confirm/ · reject/ · complete/` | Chủ nhà |
| POST/GET | `/api/payments/vnpay/create/`, `/return/`, `/ipn/` | Khách thuê / VNPay |
| GET/POST | `/api/reviews/?room=`, `/api/reviews/{id}/reply/` | Công khai / Khách / Chủ nhà |
| GET | `/api/reports/revenue/monthly/?year=`, `/by-room/?year=&month=&export=csv`, `/summary/` | Chủ nhà, Admin |
| … | `/api/admin/rooms/`, `/api/admin/users/`, `/api/admin/reviews/` | Admin |

Xem đầy đủ 62 endpoint tại Swagger: `http://localhost:8000/api/docs/`.
