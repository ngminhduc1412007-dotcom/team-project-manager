<div align="center">

<img src="frontend/assets/images/logo.png" alt="Student Project Hub Logo" width="88" />

# Student Project Management
### Nền tảng Quản lý Đồ án, Bài tập Nhóm & Tiến độ Công việc dành cho Sinh viên và Giảng viên

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.5-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?style=flat-square&logo=mysql&logoColor=white)](https://www.mysql.com/)
[![JWT](https://img.shields.io/badge/Auth-JWT%20%2B%20Bcrypt-000000?style=flat-square&logo=jsonwebtokens&logoColor=white)](https://jwt.io/)
[![Frontend](https://img.shields.io/badge/Frontend-HTML5%20%7C%20CSS3%20%7C%20Vanilla%20JS-F7DF1E?style=flat-square&logo=javascript&logoColor=black)](#)

<p align="center">
  <b>Student Project Management</b> là ứng dụng web quản lý dự án học thuật theo mô hình Agile/Kanban, giúp các nhóm sinh viên tổ chức đồ án môn học, phân công nhiệm vụ, theo dõi hạn chót và hỗ trợ giảng viên hướng dẫn giám sát tiến độ theo thời gian thực.
</p>

[Tính năng nổi bật](#-tính-năng-nổi-bật) •
[Kiến trúc & Công nghệ](#-kiến-trúc--công-nghệ) •
[Cài đặt & Khởi chạy](#-hướng-dẫn-cài-đặt--khởi-chạy) •
[Tài liệu API](#-danh-mục-restful-api) •
[Phân quyền RBAC](#-ma-trận-phân-quyền-rbac) •
[Kiểm thử](#-kiểm-thử--đảm-bảo-chất-lượng)

</div>

---

## 🌟 Giới thiệu tổng quan

Trong quá trình thực hiện bài tập lớn, đồ án môn học hoặc đồ án tốt nghiệp, các nhóm sinh viên thường gặp khó khăn trong việc phân chia đầu việc, kiểm soát hạn chót (`deadline`) và minh bạch hóa đóng góp của từng thành viên.

**Student Project Hub** cung cấp một không gian làm việc tập trung với:
- **Giao diện trực quan, tốc độ phản hồi tức thì**, tương thích hoàn toàn trên cả máy tính (`Desktop 1366px+`) và điện thoại (`Mobile 360px+`).
- **Bảng Kanban kéo thả thời gian thực** kết hợp thanh đo tiến độ tự động và cảnh báo công việc quá hạn.
- **Hệ thống phân quyền đa tầng chặt chẽ** giữa Quản trị viên hệ thống, Giảng viên hướng dẫn, Nhóm trưởng và Thành viên.

---

## ✨ Tính năng nổi bật

### 1. 🔐 Xác thực & Bảo mật Tài khoản
- **Đăng ký & Đăng nhập JWT**: Cấp phát cặp `access_token` và `refresh_token`, mật khẩu được băm an toàn bằng thuật toán `bcrypt`.
- **Auth Guard thông minh**: Tự động chặn truy cập trái phép vào các trang nội bộ khi chưa đăng nhập và ghi nhớ đường dẫn đích (`?redirect=...`) để đưa người dùng quay lại đúng trang sau khi xác thực.
- **Kiểm soát độ mạnh mật khẩu**: Yêu cầu mật khẩu đạt chuẩn bảo mật (tối thiểu 8 ký tự, bao gồm chữ hoa, chữ thường, chữ số và ký tự đặc biệt) kèm thanh đo độ mạnh trực quan theo thời gian thực.

### 2. 👤 Hồ sơ Cá nhân & Ảnh đại diện
- **Quản lý thông tin cá nhân**: Xem và cập nhật Họ tên, Email, Tiểu sử giới thiệu bản thân (`bio`) với bộ đếm ký tự trực tiếp.
- **Tải lên ảnh đại diện (`Multipart File Upload`)**: Hỗ trợ upload trực tiếp file ảnh (`JPG`, `JPEG`, `PNG`, `GIF`, `WEBP` tối đa `5MB`), kiểm tra chữ ký nhị phân (**magic bytes**) chống giả mạo định dạng và tự động dọn dẹp file ảnh cũ trên máy chủ.

### 3. 📁 Không gian Quản lý Dự án / Đồ án
- **Quản lý vòng đời đồ án**: Khởi tạo, chỉnh sửa, đổi trạng thái (`Lập kế hoạch`, `Đang thực hiện`, `Đã hoàn thành`), xóa đơn lẻ hoặc **xóa hàng loạt (Batch Delete)**.
- **Tìm kiếm, Lọc & Phân trang**: Tìm kiếm theo từ khóa tên dự án, lọc nhanh theo trạng thái hoặc chế độ **"Dự án của tôi"**, sắp xếp linh hoạt theo ngày tạo, tên, hạn chót với hệ thống Composite Index tối ưu trên MySQL.

### 4. 📋 Bảng Công việc Kanban & Kéo thả (`Drag & Drop`)
- **Kanban Board 4 cột trạng thái**: `Cần làm (TODO)` $\rightarrow$ `Đang làm (IN_PROGRESS)` $\rightarrow$ `Chờ duyệt (REVIEW)` $\rightarrow$ `Hoàn thành (DONE)`.
- **Kéo thả đổi trạng thái mượt mà**: Tự động đồng bộ API `PATCH /api/tasks/{id}/status`, tính toán lại tỷ lệ `%` hoàn thành toàn dự án và số lượng công việc quá hạn ngay lập tức.
- **Bộ lọc đa chiều**: Kết hợp tìm kiếm tiêu đề/mô tả (debounce 300ms) cùng bộ lọc Trạng thái, Độ ưu tiên (`Low`, `Medium`, `High`, `Urgent`), Người phụ trách và Khoảng ngày đến hạn.

### 5. 👥 Quản lý Thành viên & Phân quyền Vai trò
- **Mời thành viên thông minh**: Ô tìm kiếm gợi ý người dùng theo email/tên có highlight từ khóa, điều hướng bằng bàn phím (`↑/↓/Enter`) và tự động khóa tài khoản đã có trong nhóm.
- **Quản lý & Chuyển giao vai trò**: Hỗ trợ các vai trò dự án `Owner` (Chủ dự án), `Member` (Thành viên thực hiện), `Viewer` (Người quan sát / Giảng viên). Cho phép chuyển giao quyền Chủ dự án an toàn và tự động gỡ phân công công việc khi xóa thành viên khỏi nhóm.

---

## 🏗 Kiến trúc & Công nghệ

### Sơ đồ Kiến trúc Hệ thống

```mermaid
flowchart LR
    subgraph Client["Giao diện Web (Frontend)"]
        UI["HTML5 / CSS3 / Vanilla JS"]
        Axios["Axios HTTP Client + Auth Interceptor"]
        UI --> Axios
    end

    subgraph Server["Máy chủ Ứng dụng (FastAPI Backend)"]
        Router["Tầng Routers (/api/*)<br/>Điều hướng & Chuẩn hóa Response"]
        Deps["Tầng Dependencies & Security<br/>JWT Auth & RBAC Guards"]
        Schema["Tầng Pydantic Schemas<br/>Validate & Chuẩn hóa Dữ liệu"]
        CRUD["Tầng Service / CRUD<br/>Xử lý Nghiệp vụ & Phân quyền"]
        ORM["SQLAlchemy 2.0 ORM"]

        Router --> Deps
        Router --> Schema
        Router --> CRUD
        CRUD --> ORM
    end

    subgraph Storage["Lưu trữ (Storage)"]
        MySQL[("MySQL 8.0<br/>utf8mb4")]
        Uploads[("Local Storage<br/>/uploads/avatars")]
    end

    Axios <-->|"RESTful JSON / Multipart"| Router
    ORM <--> MySQL
    CRUD <--> Uploads
```

### Sơ đồ Quan hệ Cơ sở Dữ liệu (ERD)

```mermaid
erDiagram
    USERS ||--o{ PROJECTS : "sở hữu (owner_id)"
    USERS ||--o{ PROJECT_MEMBERS : "tham gia (user_id)"
    PROJECTS ||--o{ PROJECT_MEMBERS : "bao gồm (project_id)"
    PROJECTS ||--o{ TASKS : "chứa (project_id)"
    USERS ||--o{ TASKS : "được giao (assignee_id)"

    USERS {
        int id PK
        varchar email UK
        varchar hashed_password
        varchar full_name
        enum role "STUDENT | LECTURER | ADMIN"
        boolean is_active
        varchar avatar_url
        text bio
        datetime created_at
        datetime updated_at
    }

    PROJECTS {
        int id PK
        varchar name
        text description
        datetime start_date
        datetime deadline
        enum status "planning | in_progress | completed"
        int owner_id FK
        datetime created_at
        datetime updated_at
    }

    PROJECT_MEMBERS {
        int id PK
        int project_id FK
        int user_id FK
        enum role "owner | admin | member | viewer"
        datetime joined_at
    }

    TASKS {
        int id PK
        varchar title
        text description
        date due_date
        enum priority "low | medium | high | urgent"
        enum status "todo | in_progress | done | cancelled"
        int assignee_id FK
        int project_id FK
        datetime created_at
        datetime updated_at
    }
```

### Công nghệ sử dụng (Tech Stack)

| Phân tầng | Công nghệ / Thư viện | Vai trò trong hệ thống |
| :--- | :--- | :--- |
| **Backend Framework** | **FastAPI 0.115** + **Uvicorn** | Xây dựng RESTful API hiệu năng cao, tự động sinh tài liệu OpenAPI / Swagger UI |
| **Database & ORM** | **MySQL 8.0** + **SQLAlchemy 2.0** + **PyMySQL** | Lưu trữ dữ liệu quan hệ chuẩn `utf8mb4`, tự động kiểm tra và migrate schema khi khởi động |
| **Validation** | **Pydantic v2** + **email-validator** | Kiểm tra dữ liệu đầu vào nghiêm ngặt, Việt hóa và chuẩn hóa toàn bộ thông báo lỗi |
| **Security & Auth** | **PyJWT** + **bcrypt** | Xác thực Bearer JWT (`HS256`), băm mật khẩu một chiều và kiểm soát độ mạnh mật khẩu |
| **Frontend** | **HTML5, CSS3, Vanilla JavaScript (ES6+)** | Giao diện Responsive không phụ thuộc framework nặng, tích hợp **Axios 1.7.9** |
| **Automated Testing** | **Pytest 8.4** + **SQLite In-Memory** | Kiểm thử đơn vị và kiểm thử tích hợp độc lập, tốc độ chạy nhanh |

---

## 📂 Cấu trúc Thư mục Dự án

```text
student-project-hub/
├── backend/
│   ├── app/
│   │   ├── core/                  # Cấu hình hệ thống, bảo mật & chuẩn hóa lỗi
│   │   │   ├── config.py          # Đọc biến môi trường từ .env (Pydantic Settings)
│   │   │   ├── deps.py            # Dependencies dùng chung (get_current_user, RBAC guards)
│   │   │   ├── exception_handlers.py # Bắt lỗi toàn cục & Việt hóa lỗi Validation 422
│   │   │   ├── exceptions.py      # Hệ thống lớp ngoại lệ chuẩn (400, 401, 403, 404, 409)
│   │   │   ├── response.py        # Hàm đóng gói JSON ResponseModel & phân trang thống nhất
│   │   │   └── security.py        # Mã hóa bcrypt, tạo/giải mã JWT, kiểm tra mật khẩu mạnh
│   │   ├── crud/                  # Tầng xử lý nghiệp vụ & truy vấn CSDL (Business Logic)
│   │   │   ├── auth.py            # Nghiệp vụ đăng ký, đăng nhập, làm mới token
│   │   │   ├── project_members.py # Nghiệp vụ thêm/xóa/đổi vai trò & kiểm tra quyền thành viên
│   │   │   ├── projects.py        # Nghiệp vụ CRUD, tìm kiếm, lọc, sắp xếp dự án
│   │   │   ├── tasks.py           # Nghiệp vụ CRUD công việc, kéo thả Kanban & phân quyền
│   │   │   └── users.py           # Nghiệp vụ hồ sơ cá nhân, đổi mật khẩu, upload avatar
│   │   ├── db/
│   │   │   ├── migrate.py         # Tự động kiểm tra và bổ sung cột/index còn thiếu khi khởi động
│   │   │   └── session.py         # Quản lý kết nối SQLAlchemy Engine & SessionLocal
│   │   ├── models/                # Định nghĩa các bảng ORM (User, Project, ProjectMember, Task)
│   │   ├── routers/               # Tầng định tuyến HTTP Endpoints (chỉ điều hướng & trả response)
│   │   ├── schemas/               # Định nghĩa Pydantic Schemas kiểm tra dữ liệu vào/ra
│   │   └── main.py                # Điểm khởi chạy FastAPI, cấu hình CORS & mount Static Files
│   ├── sql/
│   │   ├── init.sql               # Script khởi tạo CSDL MySQL, индексы và dữ liệu mẫu
│   │   └── task_reports.sql       # Các SQL Views thống kê báo cáo tiến độ công việc
│   ├── tests/                     # Bộ kiểm thử tự động Pytest
│   ├── .env.example               # File mẫu cấu hình biến môi trường
│   └── requirements.txt           # Danh sách thư viện Python
├── frontend/
│   ├── assets/images/             # Logo và tài nguyên hình ảnh
│   ├── css/style.css              # Hệ thống Design System & Responsive Layout
│   ├── js/
│   │   ├── pages/                 # Logic xử lý riêng cho từng trang (home, login, projects, tasks, members, profile)
│   │   ├── api.js                 # Cấu hình Axios instance & Interceptor gắn Bearer Token
│   │   ├── config.js              # Cấu hình địa chỉ API Backend
│   │   ├── custom-select.js       # Component Dropdown tùy chỉnh đồng nhất giao diện
│   │   ├── layout.js              # Tự động render Header, User Chip, Menu Mobile & Footer
│   │   └── utils.js               # Các hàm tiện ích (Auth storage, Toast, Format Date, Escape XSS)
│   ├── pages/                     # Các trang giao diện (login.html, projects.html, tasks.html, members.html, profile.html)
│   └── index.html                 # Trang chủ & bảng kiểm tra kết nối hệ thống
└── docs/                          # Tài liệu kế hoạch kiểm thử chéo & báo cáo QA toàn hệ thống
```

---

## 🛡 Ma trận Phân quyền (RBAC)

Hệ thống kết hợp **Vai trò hệ thống (`UserRole`)** và **Vai trò trong từng dự án (`ProjectMemberRole`)**:

| Thao tác / Chức năng | System Admin (`ADMIN`) | Chủ dự án (`owner`) | Thành viên (`member`) | Người xem (`viewer`) | Người ngoài (`Stranger`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Xem chi tiết dự án & danh sách thành viên | ✅ | ✅ | ✅ | ✅ | ❌ (`403`) |
| Sửa thông tin / Đổi trạng thái / Xóa dự án | ✅ | ✅ | ❌ (`403`) | ❌ (`403`) | ❌ (`403`) |
| Thêm / Xóa thành viên & Đổi vai trò | ✅ | ✅ | ❌ (`403`) | ❌ (`403`) | ❌ (`403`) |
| Xem danh sách công việc & bảng Kanban | ✅ | ✅ | ✅ | ✅ | ❌ (`403`) |
| Tạo công việc mới / Sửa / Kéo thả Kanban | ✅ | ✅ | ✅ | ❌ (`403`) | ❌ (`403`) |
| Xóa công việc khỏi dự án | ✅ | ✅ | ❌ (`403`) | ❌ (`403`) | ❌ (`403`) |

> [!IMPORTANT]
> **Ràng buộc bảo vệ Chủ dự án**: Hệ thống không cho phép xóa Chủ dự án (`owner`) hoặc hạ quyền Chủ dự án xuống `member`/`viewer` trực tiếp. Để thay đổi chủ dự án, phải thực hiện chuyển giao vai trò `owner` cho một thành viên khác trong nhóm.

---

## 📡 Danh mục RESTful API

Tất cả phản hồi từ API đều tuân thủ cấu trúc `ResponseModel` thống nhất:

```json
{
  "status_code": 200,
  "message": "Thao tác thành công.",
  "data": { ... },
  "errors": null,
  "timestamp": "2026-11-29T20:00:00.000000",
  "path": "/api/projects"
}
```

| Nhóm | Phương thức | Endpoint | Mô tả chức năng | Quyền truy cập |
| :--- | :---: | :--- | :--- | :--- |
| **Health** | `GET` | `/api/health` | Kiểm tra trạng thái hoạt động của máy chủ Backend | Công khai |
| **Auth** | `POST` | `/api/auth/register` | Đăng ký tài khoản người dùng mới | Công khai |
| **Auth** | `POST` | `/api/auth/login` | Đăng nhập và nhận cặp JWT `access_token`, `refresh_token` | Công khai |
| **Auth** | `POST` | `/api/auth/refresh` | Làm mới `access_token` bằng `refresh_token` | Công khai |
| **Users** | `GET` | `/api/users/me` | Xem thông tin hồ sơ của tài khoản đang đăng nhập | Đã đăng nhập |
| **Users** | `PUT / PATCH` | `/api/users/me` | Cập nhật họ tên, email, URL ảnh đại diện, mô tả bản thân | Đã đăng nhập |
| **Users** | `POST / PUT` | `/api/users/me/avatar` | Upload file ảnh đại diện (`multipart/form-data`, tối đa 5MB) | Đã đăng nhập |
| **Users** | `POST` | `/api/users/change-password` | Đổi mật khẩu (xác thực mật khẩu cũ & kiểm tra độ mạnh mật khẩu mới) | Đã đăng nhập |
| **Projects** | `GET` | `/api/projects` | Danh sách dự án (tìm kiếm, lọc `my=true`, sắp xếp, phân trang) | Đã đăng nhập |
| **Projects** | `POST` | `/api/projects` | Tạo dự án mới (người tạo trở thành `owner`) | Đã đăng nhập |
| **Projects** | `GET` | `/api/projects/{id}` | Xem chi tiết dự án kèm thông tin chủ sở hữu & thành viên | Thành viên dự án / Admin |
| **Projects** | `PATCH` | `/api/projects/{id}` | Cập nhật tên, mô tả, ngày bắt đầu, hạn chót, trạng thái dự án | Chủ dự án / Admin |
| **Projects** | `PATCH` | `/api/projects/{id}/status` | Cập nhật nhanh trạng thái dự án (`planning`, `in_progress`, `completed`) | Chủ dự án / Admin |
| **Projects** | `DELETE` | `/api/projects/{id}` | Xóa dự án và toàn bộ dữ liệu liên quan (Cascade) | Chủ dự án / Admin |
| **Members** | `GET` | `/api/projects/{id}/members` | Xem danh sách thành viên trong dự án | Thành viên dự án / Admin |
| **Members** | `POST` | `/api/projects/{id}/members` | Thêm thành viên vào dự án theo địa chỉ Email | Chủ dự án |
| **Members** | `PATCH / PUT` | `/api/projects/{id}/members/{uid}` | Đổi vai trò thành viên (`owner`, `member`, `viewer`) hoặc chuyển quyền chủ | Chủ dự án / Admin |
| **Members** | `DELETE` | `/api/projects/{id}/members/{uid}` | Xóa thành viên khỏi dự án (chặn xóa `owner`, tự gỡ task đang giao) | Chủ dự án / Admin |
| **Tasks** | `GET` | `/api/tasks` | Danh sách công việc (lọc theo dự án, trạng thái, ưu tiên, người nhận, hạn) | Thành viên dự án / Admin |
| **Tasks** | `POST` | `/api/tasks` | Tạo công việc mới trong dự án | `owner`, `member`, Admin |
| **Tasks** | `GET` | `/api/tasks/{task_id}` | Xem chi tiết một công việc | Thành viên dự án / Admin |
| **Tasks** | `PATCH` | `/api/tasks/{task_id}` | Cập nhật thông tin công việc | `owner`, `member`, Admin |
| **Tasks** | `PATCH` | `/api/tasks/{task_id}/status` | Đổi trạng thái công việc khi kéo thả trên bảng Kanban | `owner`, `member`, Admin |
| **Tasks** | `DELETE` | `/api/tasks/{task_id}` | Xóa công việc khỏi dự án | Chủ dự án |

---

## 🚀 Hướng dẫn Cài đặt & Khởi chạy

### 1. Yêu cầu môi trường
- **Python**: `3.9` trở lên
- **MySQL Server**: `8.0` trở lên (hoặc XAMPP / Docker MySQL)
- **Git**

### 2. Sao chép mã nguồn (Clone Repository)
```bash
git clone https://github.com/ngminhduc1412007-dotcom/team-project-manager.git
cd student-project-hub
```

### 3. Khởi tạo Cơ sở Dữ liệu MySQL
Mở MySQL Workbench, DBeaver hoặc dòng lệnh MySQL và chạy script khởi tạo bảng cùng dữ liệu mẫu:
```bash
mysql -u root -p < backend/sql/init.sql
```
*(Tùy chọn) Chạy thêm script tạo các View thống kê báo cáo công việc:*
```bash
mysql -u root -p < backend/sql/task_reports.sql
```

### 4. Cấu hình biến môi trường (`.env`)
Di chuyển vào thư mục `backend` và tạo file `.env` từ file mẫu `.env.example`:
```powershell
cd backend
copy .env.example .env
```
Cập nhật thông tin kết nối MySQL trong `backend/.env`:
```env
APP_NAME="Student Project Hub API"
APP_ENV="development"
DEBUG=true

DB_HOST="127.0.0.1"
DB_PORT=3306
DB_USER="root"
DB_PASSWORD="your_mysql_password"
DB_NAME="team_project_manager"

SECRET_KEY="replace-with-a-secure-32-byte-secret-key"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

### 5. Cài đặt thư viện & Khởi chạy Máy chủ
```powershell
# Tạo và kích hoạt môi trường ảo (Virtual Environment)
python -m venv venv
.\venv\Scripts\activate

# Cài đặt các gói phụ thuộc
pip install -r requirements.txt

# Khởi chạy server phát triển (tự động phục vụ cả API lẫn giao diện Frontend)
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 6. Truy cập Ứng dụng
Ngay sau khi khởi chạy Uvicorn, bạn có thể truy cập trực tiếp trên trình duyệt:
- 🌐 **Giao diện Web (Frontend)**: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- 📖 **Tài liệu Swagger UI (Interactive API Docs)**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- 📘 **Tài liệu ReDoc**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

### 🔑 Tài khoản Dữ liệu Mẫu (Demo Accounts)
Sau khi chạy `init.sql` (hoặc sử dụng nút **"Điền nhanh tài khoản mẫu"** trên trang Đăng nhập):

| Vai trò | Email đăng nhập | Mật khẩu mặc định | Họ và tên |
| :--- | :--- | :--- | :--- |
| **Sinh viên (Chủ dự án #1, #2, #4)** | `sinhvien1@example.com` | `password123` | Trần Thị Mai |
| **Sinh viên (Chủ dự án #3, #5, #6)** | `sinhvien2@example.com` | `password123` | Lê Hoàng Nam |
| **Giảng viên hướng dẫn** | `giangvien@example.com` | `password123` | TS. Nguyễn Văn Giảng |
| **Quản trị viên hệ thống** | `admin@example.com` | `password123` | Quản Trị Viên Hệ Thống |

---

## 🧪 Kiểm thử & Đảm bảo Chất lượng

Dự án đi kèm bộ kiểm thử tự động bằng `pytest` sử dụng cơ sở dữ liệu SQLite In-Memory độc lập, kiểm tra toàn diện các ràng buộc validation, bảo mật mật khẩu, upload file và phân quyền RBAC.

### Chạy toàn bộ bộ kiểm thử tự động
Từ thư mục gốc của dự án (`student-project-hub`), chạy lệnh:

```powershell
$env:PYTHONPATH="backend"; backend\venv\Scripts\pytest backend/tests/test_auth_validation.py backend/tests/test_user_profile.py backend/tests/test_change_password_api.py backend/tests/test_project_validation.py backend/tests/test_member_management.py backend/tests/test_deps.py -v
```

### Tài liệu Kiểm thử & Báo cáo QA trong thư mục `docs/`
- [docs/Kiem_Thu_Frontend_Tai_Khoan_Va_Xac_Thuc.md](docs/Kiem_Thu_Frontend_Tai_Khoan_Va_Xac_Thuc.md): Bộ 36 Test Cases kiểm thử chi tiết giao diện Đăng ký, Đăng nhập, Phiên làm việc, Hồ sơ cá nhân & Đổi mật khẩu trên Frontend.
- [docs/TF154BF_Kiem_Thu_Toan_Bo_Chuc_Nang.md](docs/TF154BF_Kiem_Thu_Toan_Bo_Chuc_Nang.md): Báo cáo kiểm thử tích hợp chéo toàn bộ 7 phân hệ của hệ thống.
- [docs/cross-testing-plan.md](docs/cross-testing-plan.md): Kế hoạch kiểm thử chéo và bảng theo dõi lỗi chung giữa các thành viên.
- [docs/TF154BF_Bang_Test_Case_Va_Loi_Toan_He_Thong.csv](docs/TF154BF_Bang_Test_Case_Va_Loi_Toan_He_Thong.csv): File dữ liệu tổng hợp Test Cases & Bug Log toàn hệ thống.

---

<div align="center">
  <b>© 2026 Student Project Management · Nhóm Thực tập Sinh viên Công nghệ Thông tin</b>
</div>

