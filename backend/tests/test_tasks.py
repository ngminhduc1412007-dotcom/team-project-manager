"""Bộ kiểm thử cho chức năng Quản lý Công việc (Tasks).

Kiểm tra:
- Tạo công việc mới (hợp lệ, sai dự án, người ngoài dự án)
- Danh sách công việc (phân trang, lọc theo project, status, priority)
- Chi tiết công việc
- Cập nhật công việc
- Xóa công việc (chủ dự án được xóa, thành viên khác bị chặn 403)
"""
from datetime import date, timedelta
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models as _models  # noqa: F401
from app.core.security import create_access_token, hash_password
from app.db.session import Base, get_db
from app.main import app
from app.models.project_members import ProjectMember, ProjectMemberRole
from app.models.projects import Project
from app.models.tasks import Task, TaskPriority, TaskStatus
from app.models.users import User, UserRole

TEST_DB_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def client():
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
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
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def test_setup():
    """Tạo owner, member, outsider và project mẫu."""
    db = TestingSession()
    try:
        owner = User(
            email="owner@test.com",
            full_name="Owner User",
            hashed_password=hash_password("pw123"),
            role=UserRole.STUDENT,
        )
        member = User(
            email="member@test.com",
            full_name="Member User",
            hashed_password=hash_password("pw123"),
            role=UserRole.STUDENT,
        )
        outsider = User(
            email="outsider@test.com",
            full_name="Outsider User",
            hashed_password=hash_password("pw123"),
            role=UserRole.STUDENT,
        )
        db.add_all([owner, member, outsider])
        db.commit()

        project = Project(name="Project Test Tasks", owner_id=owner.id, status="in_progress")
        db.add(project)
        db.commit()

        pm = ProjectMember(project_id=project.id, user_id=member.id, role=ProjectMemberRole.MEMBER)
        db.add(pm)
        db.commit()

        owner_token = create_access_token({"sub": str(owner.id), "email": owner.email})
        member_token = create_access_token({"sub": str(member.id), "email": member.email})
        outsider_token = create_access_token({"sub": str(outsider.id), "email": outsider.email})

        return {
            "owner_id": owner.id,
            "member_id": member.id,
            "outsider_id": outsider.id,
            "project_id": project.id,
            "owner_headers": {"Authorization": f"Bearer {owner_token}"},
            "member_headers": {"Authorization": f"Bearer {member_token}"},
            "outsider_headers": {"Authorization": f"Bearer {outsider_token}"},
        }
    finally:
        db.close()


def test_create_task_success(client: TestClient, test_setup: dict):
    payload = {
        "title": "Thiết kế API Tasks",
        "description": "Viết CRUD và Router cho Tasks",
        "due_date": str(date.today() + timedelta(days=5)),
        "priority": "high",
        "status": "todo",
        "project_id": test_setup["project_id"],
        "assignee_id": test_setup["member_id"],
    }
    res = client.post("/api/tasks", json=payload, headers=test_setup["owner_headers"])
    assert res.status_code == 201
    data = res.json()["data"]
    assert data["title"] == "Thiết kế API Tasks"
    assert data["priority"] == "high"
    assert data["status"] == "todo"
    assert data["status_label"] == "Cần làm"
    assert data["priority_label"] == "Cao"
    assert data["assignee"]["id"] == test_setup["member_id"]


def test_create_task_outsider_forbidden(client: TestClient, test_setup: dict):
    payload = {
        "title": "Task của outsider",
        "project_id": test_setup["project_id"],
    }
    res = client.post("/api/tasks", json=payload, headers=test_setup["outsider_headers"])
    assert res.status_code == 403


def test_create_task_invalid_project(client: TestClient, test_setup: dict):
    payload = {
        "title": "Task không có project",
        "project_id": 999999,
    }
    res = client.post("/api/tasks", json=payload, headers=test_setup["owner_headers"])
    assert res.status_code == 404


def test_list_and_filter_tasks(client: TestClient, test_setup: dict):
    # Tạo 2 tasks
    client.post(
        "/api/tasks",
        json={"title": "Task 1", "project_id": test_setup["project_id"], "priority": "urgent"},
        headers=test_setup["owner_headers"],
    )
    client.post(
        "/api/tasks",
        json={"title": "Task 2", "project_id": test_setup["project_id"], "priority": "low"},
        headers=test_setup["owner_headers"],
    )

    # Lấy danh sách
    res = client.get(
        f"/api/tasks?project_id={test_setup['project_id']}",
        headers=test_setup["member_headers"],
    )
    assert res.status_code == 200
    items = res.json()["data"]["items"]
    assert len(items) == 2

    # Lọc theo priority=urgent
    res_urgent = client.get(
        f"/api/tasks?project_id={test_setup['project_id']}&priority=urgent",
        headers=test_setup["member_headers"],
    )
    assert res_urgent.status_code == 200
    assert len(res_urgent.json()["data"]["items"]) == 1


def test_update_task(client: TestClient, test_setup: dict):
    # Tạo task
    c_res = client.post(
        "/api/tasks",
        json={"title": "Task gốc", "project_id": test_setup["project_id"]},
        headers=test_setup["owner_headers"],
    )
    task_id = c_res.json()["data"]["id"]

    # Cập nhật status sang in_progress
    u_res = client.patch(
        f"/api/tasks/{task_id}",
        json={"title": "Task đã cập nhật", "status": "in_progress"},
        headers=test_setup["member_headers"],
    )
    assert u_res.status_code == 200
    assert u_res.json()["data"]["title"] == "Task đã cập nhật"
    assert u_res.json()["data"]["status"] == "in_progress"
    assert u_res.json()["data"]["status_label"] == "Đang làm"


def test_delete_task_permission(client: TestClient, test_setup: dict):
    # Tạo task
    c_res = client.post(
        "/api/tasks",
        json={"title": "Task để xóa", "project_id": test_setup["project_id"]},
        headers=test_setup["owner_headers"],
    )
    task_id = c_res.json()["data"]["id"]

    # Member thử xóa -> 403 Forbidden
    del_member = client.delete(f"/api/tasks/{task_id}", headers=test_setup["member_headers"])
    assert del_member.status_code == 403

    # Owner xóa -> 200 OK
    del_owner = client.delete(f"/api/tasks/{task_id}", headers=test_setup["owner_headers"])
    assert del_owner.status_code == 200

    # Lấy lại -> 404 Not Found
    get_res = client.get(f"/api/tasks/{task_id}", headers=test_setup["owner_headers"])
    assert get_res.status_code == 404

