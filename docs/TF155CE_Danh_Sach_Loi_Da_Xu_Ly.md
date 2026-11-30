# TF155CE — Danh sách lỗi đã xử lý & Kết quả rà soát toàn bộ trước bảo vệ

- **Mã task:** `TF155CE` — `[All] Dự phòng: rà soát lại toàn bộ trước bảo vệ`
- **Nhánh thực hiện:** `feature/TF155CE-ra-soat-truoc-bao-ve` (tạo từ `origin/develop` commit `e2952dc`)
- **Người thực hiện:** Lưu Đức Anh (`HN1683`)
- **Phạm vi kiểm tra:** Toàn bộ luồng demo (`Đăng nhập -> Dự án -> Thành viên -> Task & Kanban -> Hồ sơ cá nhân`), dữ liệu mẫu SQL (`backend/sql/init.sql`), kịch bản seed tài khoản (`backend/scripts/seed_and_verify_accounts.py`), kiểm tra cú pháp JS/Python và luồng nghiệp vụ CRUD/RBAC Backend.

---

## 1. Bảng tổng hợp các lỗi còn sót đã phát hiện & xử lý

| Mã lỗi | Mức độ | Phân hệ / File | Hiện tượng & Nguyên nhân gốc rễ | Cách khắc phục đã áp dụng | Trạng thái |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **BUG-01** | Cao (Critical) | Dữ liệu mẫu SQL (`backend/sql/init.sql`) | Chuỗi `hashed_password` của 4 tài khoản mẫu (`giangvien@example.com`, `sinhvien1@example.com`, `sinhvien2@example.com`, `admin@example.com`) là chuỗi giả dài 57 ký tự (`...1f2g3h`), **không phải hash bcrypt hợp lệ** của mật khẩu `password123` nên không thể đăng nhập nếu nạp DB từ `init.sql`. | Tạo lại chuỗi hash bcrypt chuẩn 60 ký tự bằng `app.core.security.hash_password('password123')`, đồng thời cập nhật `ON DUPLICATE KEY UPDATE hashed_password = VALUES(hashed_password)` để làm mới mật khẩu khi chạy lại script. | Đã sửa & kiểm chứng |
| **BUG-02** | Cao | Đồng bộ tài khoản mẫu (`backend/sql/init.sql`, `frontend/js/pages/login.js`) | Nút "Điền nhanh tài khoản demo" trong `login.js` dùng `truongnhom1@example.com` / `password123` (có trong `seed_and_verify_accounts.py`), nhưng `init.sql` lại chưa có tài khoản `truongnhom1@example.com`. Ngoài ra bảng `tasks` trong `init.sql` không ghi rõ `id` nên chạy lại script sẽ chèn trùng bản ghi. | Bổ sung tài khoản `truongnhom1@example.com` (`id=5`, vai trò `owner` trong dự án mẫu 1) vào `init.sql`; bổ sung `id` tường minh (`1..5`) cho bảng `tasks` (gồm đủ trạng thái `todo`, `in_progress`, `review`, `done`) để chạy lại nhiều lần không trùng dữ liệu. | Đã sửa & kiểm chứng |
| **BUG-03** | Cao | Migration DB bảng `tasks` (`backend/app/db/migrate.py`, `backend/app/main.py`) | `TaskStatus` trong model/schema có thêm trạng thái `review` cho cột "Chờ duyệt" trên Kanban, nhưng `migrate.py` mới tự động migrate bảng `users` và `projects`, chưa kiểm tra cột `tasks.status` ở các DB MySQL đã tạo từ trước. | Bổ sung hàm `migrate_tasks_table()` trong `backend/app/db/migrate.py` (tự động `ALTER TABLE tasks MODIFY COLUMN status ENUM(...)` bổ sung `'review'` trên MySQL nếu còn thiếu) và gọi trong `lifespan()` của `app/main.py`. | Đã sửa & kiểm chứng |
| **BUG-04** | Cao | Kanban Board Frontend (`frontend/js/pages/tasks.js`) | Hàm `mapStatusToBackend()` và `moveTaskToStatus()` vẫn ánh xạ cột `REVIEW` ("Chờ duyệt") thành `"in_progress"` thay vì `"review"`, khiến khi tải lại trang thẻ bị trôi về cột "Đang làm". Đồng thời `catch (e)` trong `moveTaskToStatus()` nuốt lỗi API (`403`/`400`) và vẫn báo thành công màu xanh. | Sửa ánh xạ `REVIEW -> "review"` ở cả `mapStatusToBackend()` và `moveTaskToStatus()`; khi API trả lỗi HTTP (`status > 0`), hoàn tác `task.status = oldStatus`, vẽ lại bảng và hiển thị thông báo lỗi. | Đã sửa & kiểm chứng |
| **BUG-05** | Cao | Phân quyền Frontend trang Dự án (`frontend/js/pages/projects.js`) | Hàm `canUserChangeProjectStatus(p)` luôn trả về `true` ở dòng cuối, làm thành viên không phải chủ dự án/admin vẫn thấy nút xóa và dropdown đổi trạng thái bật. Ngoài ra `handleQuickStatusChange()` nuốt lỗi API từ Backend. | Siết lại `canUserChangeProjectStatus(p)` khi đã đăng nhập: chỉ `ADMIN`/`OWNER` hệ thống hoặc đúng `owner_id` mới trả về `true`, còn lại trả về `false` (giữ fallback khi chưa đăng nhập chế độ demo cục bộ). Bắt lỗi API có `status > 0` trong `handleQuickStatusChange()` để báo lỗi và đồng bộ lại UI. | Đã sửa & kiểm chứng |
| **BUG-06** | Trung bình | Quản lý phiên đăng nhập (`frontend/js/utils.js`) | Khi bấm Đăng xuất (`auth.logout()`), ứng dụng xóa `token` và `user` trong `localStorage` nhưng chưa xóa `sph_active_project_id` trong `sessionStorage` và `refresh_token`, dẫn tới chuyển tài khoản khi demo vẫn giữ `project_id` của tài khoản trước trên link "Nhiệm vụ". | Bổ sung xóa `refresh_token` (`localStorage`) và `sph_active_project_id` (`sessionStorage`) trong `auth.logout()`. | Đã sửa & kiểm chứng |

---

## 2. Danh sách tài khoản mẫu kiểm tra trước bảo vệ

Mật khẩu chung cho toàn bộ tài khoản mẫu: `password123`

### 2.1. Tài khoản trong `backend/sql/init.sql` (nạp trực tiếp bằng MySQL)
| ID | Email | Mật khẩu | Họ và tên | Vai trò hệ thống | Ghi chú |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `giangvien@example.com` | `password123` | TS. Nguyễn Văn Giảng | `LECTURER` | Tài khoản giảng viên / quản trị dự án mẫu 1 |
| 2 | `sinhvien1@example.com` | `password123` | Trần Thị Mai | `STUDENT` | Chủ sở hữu dự án mẫu 1 & 2 |
| 3 | `sinhvien2@example.com` | `password123` | Lê Hoàng Nam | `STUDENT` | Thành viên dự án 1 & 2, chủ dự án 3 |
| 4 | `admin@example.com` | `password123` | Quản Trị Viên Hệ Thống | `ADMIN` | Tài khoản quản trị viên toàn hệ thống |
| 5 | `truongnhom1@example.com` | `password123` | Lê Quang Huy | `STUDENT` | Tài khoản điền nhanh mặc định trên `login.html` |

### 2.2. Tài khoản trong `backend/scripts/seed_and_verify_accounts.py` (nạp qua Python)
- `truongnhom1@example.com` (`STUDENT` - Lê Quang Huy)
- `truongnhom2@example.com` (`STUDENT` - Phạm Minh Anh)
- `thanhvien1@example.com` (`STUDENT` - Nguyễn Minh Đức)
- `thanhvien2@example.com` (`STUDENT` - Lưu Đức Anh)
- `thanhvien3@example.com` (`STUDENT` - Trần Nhật Long)
- `giangvien.hd@example.com` (`LECTURER` - TS. Nguyễn Văn Giảng)

---

## 3. Rà soát luồng demo & Kết quả kiểm chứng sau chỉnh sửa

1. **Đăng nhập (`frontend/pages/login.html` + `/api/auth/login`):**
   - Kiểm tra nhanh nút điền demo `truongnhom1@example.com` / `password123` khớp dữ liệu seed ở cả `init.sql` và `seed_and_verify_accounts.py`.
   - Kiểm tra đăng xuất qua `auth.logout()` dọn sạch `token`, `refresh_token`, `user`, `sph_active_project_id`.
2. **Dự án (`frontend/pages/projects.html` + `/api/projects`):**
   - Kiểm tra tạo dự án, validate ngày `deadline >= start_date`, phân trang/lọc/sắp xếp, modal phím `Escape`.
   - Kiểm tra phân quyền RBAC trên UI & API: thành viên thường bị khóa đổi trạng thái/xóa trên dự án của người khác và nhận `403 ForbiddenException` từ Backend khi gọi trực tiếp.
3. **Thành viên (`frontend/pages/members.html` + `/api/projects/{id}/members`):**
   - Chủ dự án thêm thành viên theo email (`sinhvien2@example.com`) thành công; người dùng không đủ quyền bị chặn.
4. **Task & Kanban (`frontend/pages/tasks.html` + `/api/tasks`):**
   - Tạo Task mới, kéo thả / đổi nhanh trạng thái qua 4 cột `Cần làm (todo)` -> `Đang làm (in_progress)` -> `Chờ duyệt (review)` -> `Hoàn thành (done)` đồng bộ chính xác với Backend.
5. **Hồ sơ cá nhân (`frontend/pages/profile.html` + `/api/users/me`):**
   - Tải thông tin tài khoản đang đăng nhập, cập nhật thông tin, upload ảnh đại diện và đổi mật khẩu.

### Kết quả chạy kiểm tra tự động sau khi sửa
- **Kiểm tra cú pháp toàn bộ JavaScript Frontend (`node -c`):** Pass 100% toàn bộ 11 file trong `frontend/js/` (`ALL_JS_SYNTAX_OK`).
- **Biên dịch Python Backend (`python -m compileall -q app`):** Pass, không có lỗi cú pháp (`exit code 0`).
- **Kiểm tra dữ liệu mẫu SQL & Luồng nghiệp vụ Backend với SQLAlchemy/SQLite in-memory:** Pass toàn bộ các bước (`init.sql` hash `password123`, đăng nhập JWT, tạo dự án, thêm thành viên, chặn RBAC `403`, tạo Task & chuyển trạng thái Kanban `review -> done`, `migrate_tasks_table`).
