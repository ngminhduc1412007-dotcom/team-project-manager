# KỊCH BẢN DEMO, SLIDE & BÀI LUYỆN NÓI BẢO VỆ ĐỒ ÁN

- **Tên dự án:** Student Project Hub — Hệ thống Quản lý Đồ án & Nhóm Sinh viên PTIT
- **Người thực hiện:** Lưu Đức Anh (HN1683) — cùng nhóm thực tập CNTT PTIT
- **Luồng Demo chuẩn:** `Đăng nhập → Dự án → Thành viên → Task → Kanban → Dashboard`
- **Slide trình chiếu đi kèm:** [Slide_Bao_Ve_Student_Project_Hub.html](Slide_Bao_Ve_Student_Project_Hub.html) *(mở trên trình duyệt, nhấn `S` để hiện lời thoại từng slide, nhấn `Ctrl+P` để xuất file PDF nộp kèm nếu cần)*
- **Bảng kiểm tra luồng Demo:** [Bang_Kiem_Tra_Demo_Va_Test_Case_Bao_Ve.csv](Bang_Kiem_Tra_Demo_Va_Test_Case_Bao_Ve.csv)

---

## 1. Sơ đồ Luồng Demo Bảo vệ (End-to-End Flow)

```mermaid
flowchart LR
    S1["1. Đăng nhập<br/>(login.html)"] --> S2["2. Dự án của tôi<br/>(projects.html)"]
    S2 --> S3["3. Thành viên<br/>(members.html)"]
    S3 --> S4["4. Task - Bảng<br/>(tasks.html)"]
    S4 --> S5["5. Kanban kéo thả<br/>(tasks.html)"]
    S5 --> S6["6. Dashboard & Tiến độ<br/>(index.html / Hero Bar)"]
```

---

## 2. Checklist Chuẩn bị Trước Khi Demo (5 phút trước giờ bảo vệ)

1. **Khởi động MySQL Server** (XAMPP / Laragon / MySQL Windows Service cổng `3306`) và kiểm tra database `team_project_manager` đã có dữ liệu.
2. **Chạy Backend FastAPI** tại thư mục `backend/`:
   ```powershell
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
   Kiểm tra log console báo: `[DB] Đã kết nối cơ sở dữ liệu (127.0.0.1:3306/team_project_manager)`.
3. **Mở trình duyệt Chrome** truy cập `http://127.0.0.1:8000/` (hoặc mở qua Live Server kết hợp Swagger `http://127.0.0.1:8000/docs`).
4. **Chuẩn bị sẵn 2 tài khoản để demo phân quyền:**
   - **Tài khoản Chủ dự án (Owner):** dùng nút *"Điền nhanh tài khoản mẫu"* hoặc tài khoản trưởng nhóm đã tạo.
   - **Tài khoản Thành viên thường (Member):** dùng tab ẩn danh (Incognito) hoặc đăng xuất để chứng minh thành viên khác chỉ xem được dự án, không sửa/xóa được.
5. **Mở sẵn tab Slide trình chiếu** [Slide_Bao_Ve_Student_Project_Hub.html](Slide_Bao_Ve_Student_Project_Hub.html).

---

## 3. Kịch bản Demo Trực tiếp Chi tiết (6 Chặng · ~7 phút)

### Chặng 1: Đăng nhập & Bảo vệ trang (`pages/login.html`) — *~1 phút*
* **Thao tác demo:**
  1. Thử truy cập trực tiếp `pages/projects.html` khi chưa có token $\rightarrow$ cho Hội đồng thấy **Auth Guard** tự đẩy về `login.html?reason=auth_required` kèm thông báo cảnh báo.
  2. Test nhanh Validate form: Bấm **Đăng nhập** khi để trống $\rightarrow$ hiện viền đỏ `.is-invalid` và thông báo lỗi tiếng Việt.
  3. Bấm **"Điền nhanh tài khoản mẫu"** $\rightarrow$ bấm **Đăng nhập**.
* **Kết quả cần chỉ ra:** Backend `/api/auth/login` trả về JWT Token, lưu vào `localStorage`, điều hướng vào trang quản lý, Header đổi sang trạng thái đã đăng nhập kèm chip tài khoản góc phải.

### Chặng 2: Quản lý Dự án (`pages/projects.html`) — *~1.5 phút*
* **Thao tác demo:**
  1. Chỉ rõ các thẻ dự án: Trạng thái, Deadline, Thanh tiến độ %, và **danh sách thành viên đang làm** trên từng thẻ.
  2. Gõ từ khóa vào ô tìm kiếm (ví dụ `"PTIT"`) $\rightarrow$ lọc mượt sau **debounce 300ms**; chọn lọc `"Đang thực hiện"`, sắp xếp theo `"Hạn chót"`, đổi phân trang `"6 / trang"` $\rightarrow$ bấm sang Trang 2.
  3. Xóa từ khóa thành chuỗi không tồn tại (`"xyz123"`) $\rightarrow$ chỉ rõ **Trạng thái rỗng thân thiện** kèm nút *"Xóa từ khóa tìm kiếm"*.
  4. Bấm **`+ Tạo dự án mới`**: Thử nhập `Deadline < StartDate` để thấy validate ngày $\rightarrow$ sửa lại ngày hợp lệ và tạo dự án mới thành công (ví dụ `"Đồ án Kiểm thử Bảo vệ"`).
  5. Bấm nút **`Xóa dự án`** để trình diễn **Chế độ chọn xóa nhiều (Batch Delete)**: tích chọn dự án rác/test $\rightarrow$ mở Modal xác nhận liệt kê đúng tên dự án $\rightarrow$ xác nhận xóa thành công.
  6. *(Nếu cần nhấn mạnh phân quyền)*: Chuyển sang dự án do người khác tạo $\rightarrow$ chỉ rõ dropdown đổi trạng thái bị khóa (`disabled`) và không hiện nút xóa đỏ.

### Chặng 3: Quản lý Thành viên (`pages/members.html`) — *~1 phút*
* **Thao tác demo:**
  1. Từ dự án vừa tạo (hoặc `Student Project Hub`), bấm **`Quản lý →`** hoặc nút **`Thành viên`**.
  2. Gõ tên/email vào ô tìm kiếm thành viên $\rightarrow$ chỉ rõ **Autocomplete gợi ý theo email** có highlight từ khóa và khóa người đã trong dự án.
  3. Chọn 1 thành viên mới (ví dụ vai trò `MEMBER`) $\rightarrow$ bấm **`Thêm thành viên`**.
  4. Thử bấm **`Xóa khỏi dự án`** ở thành viên thường để thấy Modal xác nhận, và chỉ rõ dòng `OWNER` cuối cùng được bảo vệ không cho xóa.
  5. Quay lại hoặc lưu ý rằng thành viên vừa thêm đã được đồng bộ vào dự án.

### Chặng 4: Quản lý Task (`pages/tasks.html` — Chế độ Bảng & Modal) — *~1 phút*
* **Thao tác demo:**
  1. Bấm chuyển sang tab **`Bảng Kanban Task`** trên thanh sub-nav (hoặc `Nhiệm vụ` trên Header — vẫn giữ đúng `project_id`).
  2. Chuyển sang chế độ xem **`Bảng`** (Table View).
  3. Bấm **`+ Tạo Task mới`**: Thử bỏ trống tiêu đề để thấy validate $\rightarrow$ nhập tiêu đề `"Hoàn thiện kịch bản demo"`, chọn **Người phụ trách** chính là thành viên vừa thêm ở Chặng 3, độ ưu tiên **`HIGH`**, cột **`TODO`** $\rightarrow$ bấm **`Tạo Task`**.
  4. Dùng ô tìm kiếm và bộ lọc độ ưu tiên `HIGH` để lọc nhanh Task vừa tạo.

### Chặng 5: Bảng Kanban Kéo thả (`pages/tasks.html` — Chế độ Kanban) — *~1 phút*
* **Thao tác demo:**
  1. Chuyển về chế độ **`Kanban`** 4 cột (`Cần làm` → `Đang làm` → `Chờ duyệt` → `Hoàn thành`).
  2. **Kéo thả trực tiếp** thẻ Task vừa tạo từ cột `Cần làm (TODO)` sang cột `Đang làm (IN_PROGRESS)`, sau đó kéo (hoặc đổi nhanh) sang cột **`Hoàn thành (DONE)`**.
  3. Bấm nút **`+`** ngay trên đầu cột `Cần làm` để trình diễn tính năng thêm nhanh Task vào đúng cột.

### Chặng 6: Dashboard, Tiến độ & Kiểm tra Responsive (`index.html` + Hero Bar) — *~1 phút*
* **Thao tác demo:**
  1. Chỉ lên **Hero Metrics** ngay đầu trang `tasks.html`: Tỷ lệ **Tiến độ hoàn thành (%)** và số đếm từng cột tự động tăng lên ngay khi Task chuyển sang `DONE`.
  2. Bấm vào tab **`Dự án của tôi`** để thấy thanh tiến độ `%` trên thẻ dự án đã cập nhật tương ứng.
  3. Bấm vào **`Trang chủ`** (`index.html`): Trình diễn khối kiểm tra trạng thái hệ thống `/api/health` màu xanh lá (Backend & MySQL hoạt động ổn định), thông tin tài khoản và lối tắt vào các phân hệ.
  4. Bấm vào **Chip Tài khoản góc phải Header** để mở nhanh `profile.html` (chứng minh không cần để mục Hồ sơ dư thừa trên Navbar).
  5. Mở **F12 DevTools → Mobile `360×800`** kiểm tra giao diện thu gọn: Menu Hamburger `☰`, thẻ dự án xếp 1 cột, Kanban vuộn ngang mượt không vỡ khung.

---

## 4. Kịch bản Luyện nói cá nhân — Lưu Đức Anh (HN1683) (*~2.5 – 3 phút*)

> **Gợi ý tốc độ nói:** Rõ ràng, tự tin, ngắt nhịp sau mỗi ý chính. Vừa nói vừa chỉ con trỏ chuột đúng vào tính năng đang diễn giải trên màn hình.

### Mở đầu (15 giây)
*"Em xin chào thầy/cô và hội đồng. Em là **Lưu Đức Anh**, thành viên nhóm thực hiện đồ án **Student Project Hub**. Trong đồ án này, ngoài việc tham gia xây dựng luồng xác thực Token/Auth Guard và thực hiện kiểm thử phân quyền, kiểm thử chéo toàn hệ thống, phần chức năng chính em phụ trách trình bày là **Module Quản lý Dự án** và **tích hợp giao diện người dùng**."*

### Trình bày Module Tài khoản & Bảo vệ trang (30 giây)
*"Đầu tiên ở khâu xác thực (`login.html` / `utils.js`), em phụ trách cơ chế **lưu JWT Token vào `localStorage`**, **Auth Guard chặn trang** và nút **Đăng xuất**. Khi sinh viên chưa đăng nhập mà truy cập thẳng vào đường dẫn trang dự án, Auth Guard sẽ lập tức điều hướng về trang đăng nhập kèm tham số `redirect` để sau khi xác thực thành công sẽ quay trở lại đúng trang đang làm việc. Khi bấm Đăng xuất, hệ thống xóa sạch token để bảo đảm an toàn phiên."*

### Trình bày Module Quản lý Dự án — Trọng tâm (90 giây)
*"Tiếp theo là **Module Quản lý Dự án** (`projects.html` và `projects.js`) với 4 điểm chính:*
1. ***Tìm kiếm, lọc và phân trang:** Trên thanh công cụ, người dùng có thể tìm theo tên hoặc mô tả dự án với kỹ thuật **Debounce 300ms** để tránh gọi API liên tục khi đang gõ; kết hợp lọc theo 'Dự án của tôi', lọc trạng thái, sắp xếp theo ngày tạo/deadline/tên và phân trang linh hoạt 6, 10 hoặc 20 bản ghi mỗi trang.*
2. ***Tạo mới & Chọn xóa nhiều dự án (Batch Delete):** Khi tạo dự án mới có validate tên bắt buộc và ràng buộc **Hạn chót phải lớn hơn hoặc bằng Ngày bắt đầu**. Đặc biệt ở chức năng xóa, ngoài nút xóa nhanh trên từng thẻ, em thiết kế chế độ **chọn xóa hàng loạt**: bấm 'Xóa dự án' → tích chọn các thẻ cần xóa → Modal xác nhận liệt kê tên từng dự án rồi mới gọi API `DELETE /api/projects/{id}`.*
3. ***Hiển thị trạng thái Loading, Lỗi API và Empty State:** Trong quá trình chờ API có biểu tượng Spinner; nếu API gặp sự cố hoặc mất kết nối sẽ hiện Banner lỗi chi tiết kèm nút **'Thử lại ngay'** và tùy chọn xem dữ liệu ngoại tuyến; khi tìm kiếm hoặc lọc không có kết quả sẽ hiện trạng thái rỗng thân thiện kèm nút xóa nhanh bộ lọc.*
4. ***Phân quyền & Giao diện thống nhất:** Trên từng thẻ dự án hiển thị rõ **những thành viên đang làm** qua avatar stack và tên. Về phân quyền, chỉ **Chủ dự án hoặc Admin** mới được sửa trạng thái và xóa; thành viên khác chỉ có quyền xem, đồng thời được bảo vệ ở tầng Backend API với mã lỗi **403 Forbidden**."*

### Kết phần trình bày & Chuyển lời (15 giây)
*"Ngoài ra, em đã lập bộ test case kiểm thử phân quyền (14 ca) và kiểm thử chéo toàn bộ 5 module (12 ca), ghi nhận lỗi kèm bước tái hiện và khắc phục triệt để các lỗi thuộc phần Dự án. Sau đây em xin mời bạn tiếp theo trình bày phần Thành viên và Bảng Kanban Task ạ. Em xin cảm ơn thầy/cô!"*

---

## 5. Bộ Câu hỏi Phản biện Thường gặp & Gợi ý Trả lời (Q&A)

| Câu hỏi dự kiến của Hội đồng | Hướng trả lời ngắn gọn, đúng kỹ thuật |
|---|---|
| **1. Nếu thành viên thường dùng F12 xóa thuộc tính `disabled` trên nút xóa hoặc dropdown trạng thái thì có sửa/xóa được dự án không?** | **Không.** Thứ nhất ở Frontend, các hàm `handleQuickStatusChange`, `openSingleDeleteModal` và `openBatchDeleteModal` đều kiểm tra lại quyền sở hữu `owner_id === currentUser.id`. Thứ hai quan trọng nhất là **Backend API** (`_require_owner_or_admin` trong `crud/projects.py`) kiểm tra token JWT ở mỗi request và lập tức chặn với mã **`HTTP 403 Forbidden`**. |
| **2. Tại sao ô tìm kiếm dự án lại dùng Debounce 300ms?** | Để tối ưu hiệu năng: nếu mỗi lần gõ 1 phím đều gọi API `GET /api/projects` và render lại toàn bộ DOM thì sẽ tốn băng thông và gây giật giao diện. Debounce 300ms chỉ gửi request khi người dùng ngừng gõ 0.3 giây. |
| **3. Khi Backend hoặc MySQL chưa bật thì trang Dự án phản hồi thế nào?** | Axios interceptor bắt lỗi mạng (`status = 0`), hiển thị Toast lỗi và Banner `#error-state` thông báo rõ không kết nối được máy chủ API kèm nút **Thử lại ngay** và nút **Xem dữ liệu ngoại tuyến** để người dùng chủ động lựa chọn chứ không bị treo màn hình trắng. |
| **4. Việc bỏ mục "Hồ sơ" và "Thành viên" khỏi thanh Header có gây khó truy cập không?** | **Không.** Người dùng bấm thẳng vào **Chip Tài khoản ở góc phải Header** để mở trang Hồ sơ cá nhân (`profile.html`), còn phần Thành viên được gắn trực tiếp vào **từng thẻ Dự án** (`Quản lý →`) và thanh sub-nav bên trong dự án (`tasks.html` ↔ `members.html`), đúng ngữ cảnh nghiệp vụ hơn và giúp Header tối giản, dễ nhìn. |
