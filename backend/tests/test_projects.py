from datetime import datetime, timedelta
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models as _models  # noqa: F401 - Đăng ký các model vào Base.metadata
from app.core.security import create_access_token, hash_password
from app.db.session import Base, get_db
from app.main import app
from app.models.project_members import ProjectMember
from app.models.projects import Project
from app.models.users import User

# Sử dụng SQLite in-memory biệt lập cho test
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture()
def client():
    """Tạo DB sạch cho mỗi test case và override dependency get_db."""
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    try:
        yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture()
def auth_headers(client: TestClient) -> dict:
    """Tạo user mẫu và sinh Bearer token để dùng cho các request."""
    db = TestingSessionLocal()
    try:
        user = User(
            email="testowner@example.com",
            full_name="Project Owner",
            hashed_password=hash_password("password123"),
            role="STUDENT",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        token = create_access_token(data={"sub": str(user.id), "email": user.email})
        return {"Authorization": f"Bearer {token}"}
    finally:
        db.close()


def _seed_projects() -> None:
    """Nạp dữ liệu mẫu gồm 5 dự án với tên, deadline và thời gian khác nhau."""
    db = TestingSessionLocal()
    try:
        owner = db.query(User).filter(User.email == "testowner@example.com").first()
        now = datetime.now()
        projects = [
            Project(
                name="Alpha Python Backend",
                description="Hệ thống backend viết bằng FastAPI",
                deadline=now + timedelta(days=10),
                owner_id=owner.id,
            ),
            Project(
                name="Beta React Frontend",
                description="Giao diện web dùng Vite React",
                deadline=now + timedelta(days=5),
                owner_id=owner.id,
            ),
            Project(
                name="Gamma Mobile Flutter",
                description="Ứng dụng mobile cho sinh viên",
                deadline=now + timedelta(days=20),
                owner_id=owner.id,
            ),
            Project(
                name="Delta Python Machine Learning",
                description="Mô hình nhận diện",
                deadline=now + timedelta(days=15),
                owner_id=owner.id,
            ),
            Project(
                name="Epsilon DevOps CI/CD",
                description="Pipeline tự động hoá",
                deadline=now + timedelta(days=1),
                owner_id=owner.id,
            ),
        ]
        db.add_all(projects)
        db.commit()
    finally:
        db.close()


def test_list_projects_pagination(client: TestClient, auth_headers: dict) -> None:
    """Kiểm tra phân trang: page=1, page_size=2 và page=3."""
    _seed_projects()

    # Trang 1
    res1 = client.get("/api/projects?page=1&page_size=2", headers=auth_headers)
    assert res1.status_code == 200
    data1 = res1.json()["data"]
    assert len(data1["items"]) == 2
    assert data1["meta"]["page"] == 1
    assert data1["meta"]["page_size"] == 2
    assert data1["meta"]["total_records"] == 5
    assert data1["meta"]["total_pages"] == 3
    assert data1["meta"]["has_next"] is True
    assert data1["meta"]["has_prev"] is False

    # Trang 3 (chỉ còn 1 phần tử cuối)
    res3 = client.get("/api/projects?page=3&page_size=2", headers=auth_headers)
    assert res3.status_code == 200
    data3 = res3.json()["data"]
    assert len(data3["items"]) == 1
    assert data3["meta"]["page"] == 3
    assert data3["meta"]["has_next"] is False
    assert data3["meta"]["has_prev"] is True


def test_search_projects_by_name(client: TestClient, auth_headers: dict) -> None:
    """Kiểm tra tìm kiếm theo tên dự án (param name hoặc search, không phân biệt hoa/thường)."""
    _seed_projects()

    # Tìm bằng param name="python" -> 2 kết quả
    res_name = client.get("/api/projects?name=python", headers=auth_headers)
    assert res_name.status_code == 200
    items = res_name.json()["data"]["items"]
    assert len(items) == 2
    names = [p["name"] for p in items]
    assert "Alpha Python Backend" in names
    assert "Delta Python Machine Learning" in names

    # Tìm bằng param search="flutter" -> 1 kết quả
    res_search = client.get("/api/projects?search=flutter", headers=auth_headers)
    assert res_search.status_code == 200
    items2 = res_search.json()["data"]["items"]
    assert len(items2) == 1
    assert items2[0]["name"] == "Gamma Mobile Flutter"

    # Tìm từ khoá không khớp: theo yêu cầu trả về lỗi 404 và thông báo không tìm thấy
    res_empty = client.get("/api/projects?search=NonExistent123", headers=auth_headers)
    assert res_empty.status_code == 404
    body_empty = res_empty.json()
    assert body_empty["status_code"] == 404
    assert "Không tìm thấy dự án" in str(body_empty["message"] or body_empty["errors"])


def test_sort_projects(client: TestClient, auth_headers: dict) -> None:
    """Kiểm tra sắp xếp tăng dần và giảm dần theo tên (name) và deadline."""
    _seed_projects()

    # Sắp xếp theo tên tăng dần: Alpha, Beta, Delta, Epsilon, Gamma
    res_asc = client.get(
        "/api/projects?sort_by=name&sort_order=asc&page_size=10",
        headers=auth_headers,
    )
    assert res_asc.status_code == 200
    names_asc = [p["name"] for p in res_asc.json()["data"]["items"]]
    assert names_asc == sorted(names_asc)

    # Sắp xếp theo tên giảm dần
    res_desc = client.get(
        "/api/projects?sort_by=name&sort_order=desc&page_size=10",
        headers=auth_headers,
    )
    assert res_desc.status_code == 200
    names_desc = [p["name"] for p in res_desc.json()["data"]["items"]]
    assert names_desc == sorted(names_desc, reverse=True)


def test_invalid_sort_field(client: TestClient, auth_headers: dict) -> None:
    """Kiểm tra báo lỗi 400 rõ ràng khi truyền trường sắp xếp hoặc hướng sắp xếp không hợp lệ."""
    _seed_projects()

    # Trường không hợp lệ
    res_bad_col = client.get("/api/projects?sort_by=invalid_col", headers=auth_headers)
    assert res_bad_col.status_code == 400
    body = res_bad_col.json()
    assert "Trường sắp xếp 'invalid_col' không hợp lệ" in str(body["message"] or body["errors"])

    # Hướng sắp xếp không hợp lệ
    res_bad_order = client.get("/api/projects?sort_order=diagonal", headers=auth_headers)
    assert res_bad_order.status_code == 400
    body2 = res_bad_order.json()
    assert "Thứ tự sắp xếp chỉ chấp nhận 'asc' hoặc 'desc'" in str(body2["message"] or body2["errors"])


def test_create_project_with_status_and_start_date(client: TestClient, auth_headers: dict) -> None:
    """Kiểm tra tạo dự án có start_date và trạng thái: planning, in_progress, completed."""
    now = datetime.now()
    start = (now + timedelta(days=1)).isoformat()
    end = (now + timedelta(days=30)).isoformat()

    # 1. Trạng thái 'in_progress'
    payload1 = {
        "name": "Dự án A",
        "description": "Mô tả A",
        "start_date": start,
        "deadline": end,
        "status": "in_progress",
    }
    res1 = client.post("/api/projects", json=payload1, headers=auth_headers)
    assert res1.status_code == 201
    p1 = res1.json()["data"]
    assert p1["status"] == "in_progress"
    assert p1["start_date"] is not None

    # 2. Trạng thái tiếng Việt 'đang thực hiện' -> tự chuẩn hoá về 'in_progress'
    payload2 = {
        "name": "Dự án B",
        "status": "đang thực hiện",
    }
    res2 = client.post("/api/projects", json=payload2, headers=auth_headers)
    assert res2.status_code == 201
    assert res2.json()["data"]["status"] == "in_progress"

    # 3. Trạng thái tiếng Việt 'đã hoàn thành' -> tự chuẩn hoá về 'completed'
    payload3 = {
        "name": "Dự án C",
        "status": "đã hoàn thành",
    }
    res3 = client.post("/api/projects", json=payload3, headers=auth_headers)
    assert res3.status_code == 201
    assert res3.json()["data"]["status"] == "completed"

    # 4. Trạng thái không hợp lệ -> 422
    payload_bad = {
        "name": "Dự án Lỗi",
        "status": "unknown_status",
    }
    res_bad = client.post("/api/projects", json=payload_bad, headers=auth_headers)
    assert res_bad.status_code == 422


def test_update_status_permissions(client: TestClient) -> None:
    """Kiểm tra phân quyền cập nhật status: chỉ owner và admin được phép sửa (thành viên thường trả 403)."""
    db = TestingSessionLocal()
    try:
        owner = User(email="status_owner@test.com", full_name="Owner", hashed_password=hash_password("123456"), role="STUDENT", is_active=True)
        sys_admin = User(email="status_sysadmin@test.com", full_name="Sys Admin", hashed_password=hash_password("123456"), role="ADMIN", is_active=True)
        proj_admin = User(email="status_projadmin@test.com", full_name="Proj Admin", hashed_password=hash_password("123456"), role="STUDENT", is_active=True)
        regular_member = User(email="status_member@test.com", full_name="Member", hashed_password=hash_password("123456"), role="STUDENT", is_active=True)
        db.add_all([owner, sys_admin, proj_admin, regular_member])
        db.commit()

        project = Project(name="Project Status Test", description="Desc", status="planning", owner_id=owner.id)
        db.add(project)
        db.commit()

        pm_admin = ProjectMember(project_id=project.id, user_id=proj_admin.id, role="admin")
        pm_member = ProjectMember(project_id=project.id, user_id=regular_member.id, role="member")
        db.add_all([pm_admin, pm_member])
        db.commit()

        project_id = project.id
        owner_id, owner_email = owner.id, owner.email
        sys_admin_id, sys_admin_email = sys_admin.id, sys_admin.email
        proj_admin_id, proj_admin_email = proj_admin.id, proj_admin.email
        member_id, member_email = regular_member.id, regular_member.email
    finally:
        db.close()

    headers_owner = {"Authorization": f"Bearer {create_access_token({'sub': str(owner_id), 'email': owner_email})}"}
    headers_sys_admin = {"Authorization": f"Bearer {create_access_token({'sub': str(sys_admin_id), 'email': sys_admin_email})}"}
    headers_proj_admin = {"Authorization": f"Bearer {create_access_token({'sub': str(proj_admin_id), 'email': proj_admin_email})}"}
    headers_member = {"Authorization": f"Bearer {create_access_token({'sub': str(member_id), 'email': member_email})}"}

    # Case 1: Owner cập nhật status -> 200
    res1 = client.patch(f"/api/projects/{project_id}/status", json={"status": "in_progress"}, headers=headers_owner)
    assert res1.status_code == 200
    assert res1.json()["data"]["status"] == "in_progress"

    # Case 2: Project Admin cập nhật status -> 200
    res2 = client.patch(f"/api/projects/{project_id}/status", json={"status": "completed"}, headers=headers_proj_admin)
    assert res2.status_code == 200
    assert res2.json()["data"]["status"] == "completed"

    # Case 3: System Admin cập nhật status -> 200
    res3 = client.patch(f"/api/projects/{project_id}", json={"status": "planning"}, headers=headers_sys_admin)
    assert res3.status_code == 200
    assert res3.json()["data"]["status"] == "planning"

    # Case 4: Thành viên thường cố sửa status -> 403
    res4 = client.patch(f"/api/projects/{project_id}/status", json={"status": "completed"}, headers=headers_member)
    assert res4.status_code == 403

    res5 = client.patch(f"/api/projects/{project_id}", json={"status": "completed"}, headers=headers_member)
    assert res5.status_code == 403


def test_add_project_member_by_email(client: TestClient) -> None:
    """
    Kiểm tra API thêm thành viên theo email:
    1. Thêm thành công (201).
    2. Chặn người dùng không tồn tại (404).
    3. Chặn thêm trùng: là owner hoặc đã là member (409).
    4. Chặn khi không phải chủ dự án (403).
    """
    db = TestingSessionLocal()
    try:
        owner = User(email="pm_owner@test.com", full_name="PM Owner", hashed_password=hash_password("123"), role="STUDENT", is_active=True)
        other_user = User(email="pm_other@test.com", full_name="Other User", hashed_password=hash_password("123"), role="STUDENT", is_active=True)
        new_user = User(email="new_member@test.com", full_name="New Member", hashed_password=hash_password("123"), role="STUDENT", is_active=True)
        db.add_all([owner, other_user, new_user])
        db.commit()

        project = Project(name="Project Members Test", description="Desc", owner_id=owner.id)
        db.add(project)
        db.commit()

        project_id = project.id
        owner_id, owner_email = owner.id, owner.email
        other_id, other_email = other_user.id, other_user.email
    finally:
        db.close()

    headers_owner = {"Authorization": f"Bearer {create_access_token({'sub': str(owner_id), 'email': owner_email})}"}
    headers_other = {"Authorization": f"Bearer {create_access_token({'sub': str(other_id), 'email': other_email})}"}

    # Case 1: Thêm thành viên đúng bằng email -> 201 Created
    res_add = client.post(
        f"/api/projects/{project_id}/members",
        json={"email": "new_member@test.com", "role": "member"},
        headers=headers_owner,
    )
    assert res_add.status_code == 201
    body_add = res_add.json()
    assert body_add["status_code"] == 201
    assert body_add["data"]["project_id"] == project_id
    assert body_add["data"]["role"] == "member"
    assert body_add["data"]["user"]["email"] == "new_member@test.com"

    # Case 2: Chặn thêm trùng thành viên đã có trong dự án -> 409 Conflict
    res_dup = client.post(
        f"/api/projects/{project_id}/members",
        json={"email": "new_member@test.com", "role": "admin"},
        headers=headers_owner,
    )
    assert res_dup.status_code == 409
    assert "đã là thành viên" in str(res_dup.json()["message"] or res_dup.json()["errors"])

    # Case 3: Chặn thêm trùng khi thêm chính chủ dự án (owner) -> 409 Conflict
    res_owner_dup = client.post(
        f"/api/projects/{project_id}/members",
        json={"email": "pm_owner@test.com", "role": "admin"},
        headers=headers_owner,
    )
    assert res_owner_dup.status_code == 409
    assert "chủ sở hữu" in str(res_owner_dup.json()["message"] or res_owner_dup.json()["errors"])

    # Case 4: Chặn người dùng không tồn tại -> 404 Not Found
    res_not_found = client.post(
        f"/api/projects/{project_id}/members",
        json={"email": "non_existent_user_999@test.com", "role": "member"},
        headers=headers_owner,
    )
    assert res_not_found.status_code == 404
    assert "Không tìm thấy người dùng" in str(res_not_found.json()["message"] or res_not_found.json()["errors"])

    # Case 5: Chỉ chủ dự án được thêm (người khác cố thêm -> 403 Forbidden)
    res_forbidden = client.post(
        f"/api/projects/{project_id}/members",
        json={"email": "pm_other@test.com", "role": "member"},
        headers=headers_other,
    )
    assert res_forbidden.status_code == 403
    assert "Chỉ chủ dự án mới có quyền thêm thành viên" in str(res_forbidden.json()["message"] or res_forbidden.json()["errors"])

    # Case 6: Kiểm tra lấy danh sách thành viên dự án
    res_list = client.get(f"/api/projects/{project_id}/members", headers=headers_owner)
    assert res_list.status_code == 200
    members = res_list.json()["data"]
    assert len(members) >= 1
    assert any(m["user"]["email"] == "new_member@test.com" for m in members)


def test_create_project_success(client: TestClient, auth_headers: dict) -> None:
    """Kiểm tra tạo dự án thành công: trả về 201 và đúng cấu trúc ResponseModel."""
    now = datetime.now()
    payload = {
        "name": "Dự án Nền tảng Học tập",
        "description": "Xây dựng website hỗ trợ sinh viên làm đồ án tốt nghiệp",
        "start_date": (now + timedelta(days=1)).isoformat(),
        "deadline": (now + timedelta(days=60)).isoformat(),
        "status": "in_progress",
    }

    response = client.post("/api/projects", json=payload, headers=auth_headers)
    assert response.status_code == 201

    body = response.json()
    assert body["status_code"] == 201
    assert body["message"] == "Tạo dự án thành công."
    assert body["errors"] is None
    assert "timestamp" in body

    data = body["data"]
    assert "id" in data
    assert data["name"] == payload["name"]
    assert data["description"] == payload["description"]
    assert data["status"] == "in_progress"
    assert data["owner"] is not None
    assert data["owner"]["email"] == "testowner@example.com"
    assert isinstance(data["members"], list)


def test_update_project_success(client: TestClient, auth_headers: dict) -> None:
    """Kiểm tra sửa dự án thành công: chủ dự án cập nhật tên, mô tả và trạng thái dự án."""
    # 1. Tạo dự án ban đầu
    create_payload = {
        "name": "Dự án Cũ",
        "description": "Mô tả cũ",
        "status": "planning",
    }
    create_res = client.post("/api/projects", json=create_payload, headers=auth_headers)
    assert create_res.status_code == 201
    project_id = create_res.json()["data"]["id"]

    # 2. Cập nhật dự án
    update_payload = {
        "name": "Dự án Đã Cập Nhật",
        "description": "Mô tả mới sau khi chỉnh sửa",
        "status": "completed",
    }
    patch_res = client.patch(f"/api/projects/{project_id}", json=update_payload, headers=auth_headers)
    assert patch_res.status_code == 200

    body = patch_res.json()
    assert body["status_code"] == 200
    assert body["message"] == "Cập nhật dự án thành công."
    assert body["data"]["name"] == "Dự án Đã Cập Nhật"
    assert body["data"]["description"] == "Mô tả mới sau khi chỉnh sửa"
    assert body["data"]["status"] == "completed"


def test_delete_project_success(client: TestClient, auth_headers: dict) -> None:
    """Kiểm tra xóa dự án thành công: xóa dự án và xác nhận không còn tìm thấy (404)."""
    # 1. Tạo dự án cần xóa
    create_res = client.post(
        "/api/projects",
        json={"name": "Dự án Sắp Bị Xóa", "description": "Tạm thời"},
        headers=auth_headers,
    )
    assert create_res.status_code == 201
    project_id = create_res.json()["data"]["id"]

    # 2. Xóa dự án
    del_res = client.delete(f"/api/projects/{project_id}", headers=auth_headers)
    assert del_res.status_code == 200
    assert del_res.json()["status_code"] == 200
    assert f"Dự án id={project_id} đã được xoá thành công." in del_res.json()["message"]

    # 3. Kiểm tra lại: dự án không còn tồn tại -> 404
    get_res = client.get(f"/api/projects/{project_id}", headers=auth_headers)
    assert get_res.status_code == 404


def test_project_permission_denied(client: TestClient) -> None:
    """
    Kiểm tra sai quyền:
    - Chưa đăng nhập (không có token) -> 401 Unauthorized khi gọi tạo, sửa, xóa.
    - Người dùng khác không có quyền cố sửa hoặc xóa dự án -> 403 Forbidden.
    """
    db = TestingSessionLocal()
    try:
        owner = User(email="owner_perm@example.com", full_name="Owner", hashed_password=hash_password("123"), role="STUDENT", is_active=True)
        stranger = User(email="stranger_perm@example.com", full_name="Stranger", hashed_password=hash_password("123"), role="STUDENT", is_active=True)
        db.add_all([owner, stranger])
        db.commit()

        project = Project(name="Dự Án Bảo Mật", description="Chỉ owner quản lý", owner_id=owner.id)
        db.add(project)
        db.commit()

        project_id = project.id
        owner_id, owner_email = owner.id, owner.email
        stranger_id, stranger_email = stranger.id, stranger.email
    finally:
        db.close()

    headers_stranger = {"Authorization": f"Bearer {create_access_token({'sub': str(stranger_id), 'email': stranger_email})}"}

    # 1. Chưa đăng nhập (Thiếu header Authorization) -> 401 Unauthorized
    res_no_auth_create = client.post("/api/projects", json={"name": "Test"})
    assert res_no_auth_create.status_code == 401

    res_no_auth_patch = client.patch(f"/api/projects/{project_id}", json={"name": "Hacked"})
    assert res_no_auth_patch.status_code == 401

    res_no_auth_del = client.delete(f"/api/projects/{project_id}")
    assert res_no_auth_del.status_code == 401

    # 2. Sai quyền: Stranger cố sửa dự án của Owner -> 403 Forbidden
    res_stranger_patch = client.patch(
        f"/api/projects/{project_id}",
        json={"name": "Sửa trái phép"},
        headers=headers_stranger,
    )
    assert res_stranger_patch.status_code == 403
    assert res_stranger_patch.json()["status_code"] == 403

    # 3. Sai quyền: Stranger cố xóa dự án của Owner -> 403 Forbidden
    res_stranger_del = client.delete(
        f"/api/projects/{project_id}",
        headers=headers_stranger,
    )
    assert res_stranger_del.status_code == 403
    assert res_stranger_del.json()["status_code"] == 403


def test_project_not_found(client: TestClient, auth_headers: dict) -> None:
    """Kiểm tra xử lý khi id dự án không tồn tại: trả về 404 Not Found cho GET, PATCH, DELETE."""
    non_existent_id = 999999

    # 1. GET chi tiết id không tồn tại -> 404
    res_get = client.get(f"/api/projects/{non_existent_id}", headers=auth_headers)
    assert res_get.status_code == 404
    assert res_get.json()["status_code"] == 404
    assert "Không tìm thấy dự án" in str(res_get.json()["message"] or res_get.json()["errors"])

    # 2. PATCH id không tồn tại -> 404
    res_patch = client.patch(
        f"/api/projects/{non_existent_id}",
        json={"name": "Tên Mới"},
        headers=auth_headers,
    )
    assert res_patch.status_code == 404
    assert res_patch.json()["status_code"] == 404
    assert "Không tìm thấy dự án" in str(res_patch.json()["message"] or res_patch.json()["errors"])

    # 3. DELETE id không tồn tại -> 404
    res_del = client.delete(f"/api/projects/{non_existent_id}", headers=auth_headers)
    assert res_del.status_code == 404
    assert res_del.json()["status_code"] == 404
    assert "Không tìm thấy dự án" in str(res_del.json()["message"] or res_del.json()["errors"])

    # 4. GET danh sách dự án khi không có dự án nào khớp tìm kiếm -> 404
    res_list_empty = client.get("/api/projects?search=unknown_project_keyword", headers=auth_headers)
    assert res_list_empty.status_code == 404
    assert "Không tìm thấy dự án" in str(res_list_empty.json()["message"] or res_list_empty.json()["errors"])


def test_remove_and_update_role_project_members(client: TestClient) -> None:
    """Kiểm tra API xóa thành viên khỏi dự án và đổi vai trò; chặn xóa/đổi vai trò chủ dự án."""
    db = TestingSessionLocal()
    try:
        owner = User(email="owner_member_mgmt@test.com", full_name="Owner User", hashed_password=hash_password("123"), role="STUDENT", is_active=True)
        member_user = User(email="target_member@test.com", full_name="Target Member", hashed_password=hash_password("123"), role="STUDENT", is_active=True)
        stranger = User(email="stranger_user@test.com", full_name="Stranger User", hashed_password=hash_password("123"), role="STUDENT", is_active=True)
        db.add_all([owner, member_user, stranger])
        db.commit()

        project = Project(name="Project Role & Remove Test", description="Test", owner_id=owner.id)
        db.add(project)
        db.commit()

        pm = ProjectMember(project_id=project.id, user_id=member_user.id, role="member")
        db.add(pm)
        db.commit()

        project_id = project.id
        owner_id, owner_email = owner.id, owner.email
        member_id, member_email = member_user.id, member_user.email
        stranger_id, stranger_email = stranger.id, stranger.email
    finally:
        db.close()

    headers_owner = {"Authorization": f"Bearer {create_access_token({'sub': str(owner_id), 'email': owner_email})}"}
    headers_stranger = {"Authorization": f"Bearer {create_access_token({'sub': str(stranger_id), 'email': stranger_email})}"}

    # 1. Đổi vai trò thành viên thành công (member -> admin) -> 200 OK
    res_update_role = client.patch(
        f"/api/projects/{project_id}/members/{member_id}",
        json={"role": "admin"},
        headers=headers_owner,
    )
    assert res_update_role.status_code == 200
    assert res_update_role.json()["data"]["role"] == "admin"
    assert res_update_role.json()["message"] == "Đổi vai trò thành viên thành công."

    # 2. Chặn không cho đổi vai trò của chủ dự án -> 400 Bad Request
    res_update_owner_role = client.patch(
        f"/api/projects/{project_id}/members/{owner_id}",
        json={"role": "member"},
        headers=headers_owner,
    )
    assert res_update_owner_role.status_code == 400
    assert "chủ sở hữu" in str(res_update_owner_role.json()["message"] or res_update_owner_role.json()["errors"])

    # 3. Phân quyền: Người không phải chủ dự án cố đổi vai trò -> 403 Forbidden
    res_stranger_update = client.patch(
        f"/api/projects/{project_id}/members/{member_id}",
        json={"role": "viewer"},
        headers=headers_stranger,
    )
    assert res_stranger_update.status_code == 403

    # 4. Chặn không cho xóa chủ dự án -> 400 Bad Request
    res_del_owner = client.delete(
        f"/api/projects/{project_id}/members/{owner_id}",
        headers=headers_owner,
    )
    assert res_del_owner.status_code == 400
    assert "Không thể xóa chủ sở hữu" in str(res_del_owner.json()["message"] or res_del_owner.json()["errors"])

    # 5. Phân quyền: Người không phải chủ dự án cố xóa thành viên -> 403 Forbidden
    res_stranger_del = client.delete(
        f"/api/projects/{project_id}/members/{member_id}",
        headers=headers_stranger,
    )
    assert res_stranger_del.status_code == 403

    # 6. Xóa thành viên không thuộc dự án -> 404 Not Found
    res_not_found = client.delete(
        f"/api/projects/{project_id}/members/{stranger_id}",
        headers=headers_owner,
    )
    assert res_not_found.status_code == 404

    # 7. Xóa thành viên thành công -> 200 OK
    res_del = client.delete(
        f"/api/projects/{project_id}/members/{member_id}",
        headers=headers_owner,
    )
    assert res_del.status_code == 200
    assert res_del.json()["message"] == "Xóa thành viên khỏi dự án thành công."

    # 8. Xác nhận danh sách thành viên sau khi xóa không còn chứa thành viên đó
    res_list = client.get(f"/api/projects/{project_id}/members", headers=headers_owner)
    assert res_list.status_code == 200
    members = res_list.json()["data"]
    assert not any(m["user_id"] == member_id for m in members)



