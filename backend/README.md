# Hướng dẫn Cài đặt & Khởi chạy Backend — Student Project Management

Tài liệu này hướng dẫn chi tiết từng bước để thiết lập môi trường, kết nối cơ sở dữ liệu MySQL, khởi chạy máy chủ **Backend (FastAPI)** và kiểm thử các API của hệ thống **Student Project Management**.

---

## 1. Yêu cầu Môi trường

Trước khi bắt đầu, hãy đảm bảo máy tính đã cài đặt:
- **Python**: Phiên bản `3.9` trở lên (kiểm tra bằng lệnh `python --version`).
- **MySQL Server**: Phiên bản `8.0` trở lên (có thể dùng MySQL Community Server hoặc MySQL Workbench).

---

## 2. Các bước Khởi chạy Backend (Từng bước)

### Bước 1: Mở Terminal và di chuyển vào thư mục `backend`
Từ thư mục gốc của dự án (`student-project-hub`):
```powershell
cd backend
```

### Bước 2: Tạo và kích hoạt môi trường ảo (`venv`)
Môi trường ảo giúp cô lập các thư viện của dự án, không ảnh hưởng tới Python hệ thống.

- **Trên Windows (PowerShell):**
  ```powershell
  python -m venv venv
  .\venv\Scripts\Activate.ps1
  ```
  *(Lưu ý: Nếu PowerShell báo lỗi `running scripts is disabled on this system`, hãy chạy lệnh sau rồi kích hoạt lại:)*
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```

- **Trên Windows (CMD):**
  ```cmd
  python -m venv venv
  venv\Scripts\activate.bat
  ```

- **Trên macOS / Linux:**
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

### Bước 3: Cài đặt các thư viện phụ thuộc
Sau khi đã kích hoạt môi trường ảo (đầu dòng lệnh xuất hiện chữ `(venv)`):
```powershell
pip install -r requirements.txt
```

Danh sách các thư viện chính được cài đặt:
| Thư viện | Phiên bản | Công dụng |
| :--- | :--- | :--- |
| `fastapi` | `0.115.5` | Web Framework xây dựng RESTful API và tự động sinh Swagger Docs |
| `uvicorn[standard]` | `0.32.1` | ASGI Server để chạy ứng dụng FastAPI (hỗ trợ `--reload`) |
| `SQLAlchemy` | `2.0.36` | ORM ánh xạ các bảng MySQL sang lớp Python |
| `PyMySQL` + `cryptography` | `1.1.1` | Driver kết nối MySQL 8 (hỗ trợ chuẩn xác thực `caching_sha2_password`) |
| `pydantic-settings` | `2.6.1` | Đọc và kiểm tra cấu hình từ file `.env` |
| `bcrypt` + `PyJWT` | `>=4.0.0` | Mã hóa mật khẩu và cấp phát/xác thực JWT Token |
| `python-multipart` | `>=0.0.9` | Hỗ trợ tải lên file ảnh đại diện (`multipart/form-data`) |

### Bước 4: Khởi tạo Cơ sở dữ liệu MySQL
1. Mở **MySQL Workbench** (hoặc công cụ quản trị MySQL bạn dùng) và kết nối vào MySQL Server cục bộ.
2. Mở file `backend/sql/init.sql` và bấm **Execute (⚡)** để:
   - Tự động tạo database `team_project_manager` (bảng mã `utf8mb4_unicode_ci` hỗ trợ tiếng Việt).
   - Tạo 4 bảng: `users`, `projects`, `project_members`, `tasks` cùng các khóa ngoại và chỉ mục (`INDEX`).
   - Nạp sẵn dữ liệu mẫu (4 tài khoản mẫu, 6 dự án mẫu, thành viên và công việc mẫu).
3. *(Tùy chọn)* Mở và chạy tiếp file `backend/sql/task_reports.sql` để tạo 3 SQL Views phục vụ thống kê báo cáo:
   - `vw_task_count_by_status`: Đếm số lượng công việc theo từng trạng thái.
   - `vw_task_count_by_member`: Đếm số lượng công việc được giao cho từng người dùng.
   - `vw_tasks_due_soon`: Danh sách công việc sắp đến hạn trong 7 ngày tới.

### Bước 5: Cấu hình file biến môi trường `.env`
Tại thư mục `backend`, tạo file `.env` từ file mẫu `.env.example`:
- **Trên Windows (PowerShell / CMD):**
  ```powershell
  copy .env.example .env
  ```
- **Trên macOS / Linux:**
  ```bash
  cp .env.example .env
  ```

Mở file `backend/.env` và cập nhật lại thông tin MySQL của máy bạn (đặc biệt là `DB_PASSWORD`):
```env
# Cấu hình ứng dụng
APP_NAME="Team Project Manager API"
APP_ENV="development"
DEBUG=true

# Cấu hình kết nối MySQL
DB_HOST="127.0.0.1"
DB_PORT=3306
DB_USER="root"
DB_PASSWORD="nhap_mat_khau_mysql_cua_ban"
DB_NAME="team_project_manager"

# Bảo mật JWT (tối thiểu 32 ký tự)
SECRET_KEY="student-project-hub-secret-key-change-me-32bytes!"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

> [!NOTE]
> Khi khởi động, Backend sẽ tự động chạy `Base.metadata.create_all` và script `app/db/migrate.py` để bổ sung các cột hoặc index còn thiếu (`avatar_url`, `bio`, `start_date`, `status`...) mà không làm mất dữ liệu cũ.

### Bước 6: Khởi chạy Server Backend
Đứng tại thư mục `backend`, chạy lệnh:
```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Khi khởi chạy thành công, Terminal sẽ hiển thị:
```text
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
[DB] Đã kết nối cơ sở dữ liệu (127.0.0.1:3306/team_project_manager)
INFO:     Application startup complete.
```

---

## 3. Các địa chỉ Truy cập sau khi Khởi chạy

Sau khi server chạy ở cổng `8000`, bạn có thể mở trình duyệt tại các địa chỉ sau:

| Dịch vụ | Địa chỉ URL | Mô tả |
| :--- | :--- | :--- |
| **Swagger UI (Test API)** | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Giao diện trực quan để xem tài liệu và thử nghiệm trực tiếp mọi API |
| **ReDoc** | [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc) | Tài liệu API dạng đọc chi tiết |
| **Health Check API** | [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health) | Kiểm tra trạng thái sống của Backend và kết nối Database |
| **Giao diện Frontend** | [http://127.0.0.1:8000](http://127.0.0.1:8000) | Backend tự động phục vụ luôn thư mục `frontend/` tại đường dẫn gốc `/` |
| **Thư mục Ảnh đại diện** | `http://127.0.0.1:8000/uploads/avatars/...` | Đường dẫn tĩnh phục vụ các file ảnh đại diện do người dùng tải lên |

*(Ngoài ra, bạn vẫn có thể mở `frontend/index.html` bằng tiện ích **Live Server** trên VS Code; `frontend/js/config.js` đã được trỏ sẵn về `http://127.0.0.1:8000/api`).*

---

## 4. Hướng dẫn Xác thực JWT trên Swagger UI (`/docs`)

Hầu hết các API quản lý Dự án, Thành viên, Công việc và Hồ sơ đều yêu cầu đăng nhập:

1. Mở [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).
2. Tìm tới nhóm **`Auth`** $\rightarrow$ Mở endpoint **`POST /api/auth/login`** $\rightarrow$ Bấm **Try it out**.
3. Nhập một trong các tài khoản mẫu (đã nạp từ `init.sql`):
   ```json
   {
     "email": "sinhvien1@example.com",
     "password": "password123"
   }
   ```
   *(Các tài khoản mẫu khác: `sinhvien2@example.com`, `giangvien@example.com`, `admin@example.com` — tất cả đều có mật khẩu là `password123`).*
4. Bấm **Execute** và sao chép chuỗi `access_token` trong phần `data` trả về.
5. Kéo lên đầu trang Swagger UI $\rightarrow$ Bấm nút **Authorize (🔓)** ở góc phải $\rightarrow$ Dán chuỗi `access_token` vào ô **Value** $\rightarrow$ Bấm **Authorize** $\rightarrow$ **Close**.
6. Bây giờ bạn có thể gọi thử nghiệm toàn bộ các API có biểu tượng ổ khóa trên Swagger.

---

## 5. Thống kê Dashboard & Báo cáo Công việc

- **API Thống kê Dashboard theo dự án**:
  - Endpoint: `GET /api/projects/{project_id}/tasks/statistics`
  - Trả về tổng số Task, số lượng theo từng trạng thái, số lượng công việc giao cho từng thành viên (bao gồm cả thành viên chưa có Task), số Task chưa phân công và danh sách Task sắp đến hạn trong 7 ngày tới (không tính các Task đã `done` hoặc `cancelled`).
  - Phân quyền: Chỉ chủ dự án, thành viên thuộc dự án hoặc Admin hệ thống được phép xem (người ngoài nhận mã lỗi `403`).

---

## 6. Chạy Kiểm thử Tự động (`pytest`)

Backend có sẵn bộ kiểm thử tự động trong thư mục `backend/tests/` (sử dụng SQLite In-Memory nên không làm ảnh hưởng dữ liệu MySQL của bạn).

Đứng tại thư mục `backend` (đã kích hoạt `venv`), chạy lệnh:
```powershell
$env:PYTHONPATH="."; pytest tests/test_auth_validation.py tests/test_user_profile.py tests/test_change_password_api.py tests/test_project_validation.py tests/test_member_management.py tests/test_deps.py -v
```

---

## 7. Xử lý các Lỗi thường gặp (Troubleshooting)

1. **Lỗi `[DB] KHÔNG kết nối được cơ sở dữ liệu!`**:
   - Kiểm tra xem dịch vụ MySQL80 đã bật chưa (mở `Services` trên Windows tìm `MySQL80` $\rightarrow$ `Start`).
   - Kiểm tra lại `DB_USER`, `DB_PASSWORD`, `DB_PORT` trong file `backend/.env` đã khớp với MySQL của bạn chưa.
   - Đảm bảo đã tạo database `team_project_manager` (bằng cách chạy `backend/sql/init.sql`).
2. **Lỗi `ModuleNotFoundError: No module named 'app'`**:
   - Đảm bảo bạn đang đứng đúng tại thư mục `backend` khi gõ lệnh `uvicorn app.main:app --reload`.
3. **Lỗi `Address already in use` (Cổng 8000 đang bị chiếm)**:
   - Tắt cửa sổ Terminal cũ đang chạy Uvicorn, hoặc đổi sang cổng khác bằng tham số `--port 8001`.
