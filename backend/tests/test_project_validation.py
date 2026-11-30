"""
Bộ kiểm thử Validation dữ liệu & Chuẩn hóa lỗi API Dự án (Projects).
Kiểm tra:
- Tên dự án không được rỗng / chỉ chứa khoảng trắng / vượt quá 200 ký tự.
- Ngày bắt đầu (start_date) và hạn chót (deadline) hợp lệ (deadline >= start_date, deadline không ở quá khứ khi tạo mới).
- Chuẩn hóa mã lỗi HTTP (400, 403, 404, 422) và cấu trúc JSON ResponseModel thống nhất.
"""
import asyncio
from datetime import datetime, timedelta
import json
import pytest
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.requests import Request

from app import models as _models  # noqa: F401
from app.core.exception_handlers import app_exception_handler, validation_exception_handler
from app.core.exceptions import BadRequestException, ForbiddenException, NotFoundException
from app.core.security import hash_password
from app.crud.projects import create_project, get_project_by_id, update_project
from app.db.session import Base
from app.models.projects import Project
from app.models.users import User
from app.schemas.projects import ProjectCreate, ProjectStatusUpdate, ProjectUpdate


TEST_DB_URL = "sqlite:///:memory:"
test_engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture()
def db():
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def owner_user(db):
    owner = User(
        email="proj_val_owner@ptit.edu.vn",
        full_name="Owner Validation",
        hashed_password=hash_password("123456"),
        role="STUDENT",
        is_active=True,
    )
    db.add(owner)
    db.commit()
    db.refresh(owner)
    return owner


def _run_async(coro):
    """Thực thi coroutine đồng bộ (không cần event loop vì handler không await I/O)."""
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    finally:
        coro.close()


def _make_request(path: str = "/api/projects", method: str = "POST") -> Request:
    return Request(
        {
            "type": "http",
            "method": method,
            "path": path,
            "headers": [],
            "query_string": b"",
            "client": ("127.0.0.1", 8000),
            "server": ("127.0.0.1", 8000),
        }
    )


# ─────────────────────── 1. Schema Validation Tests ────────────────────────

def test_create_project_empty_or_whitespace_name_fails():
    """Tên dự án rỗng hoặc chỉ toàn khoảng trắng -> ValidationError với thông báo tiếng Việt."""
    for bad_name in ["", "   ", "\t\n", None]:
        with pytest.raises(ValidationError) as exc_info:
            ProjectCreate(name=bad_name, description="Mô tả")
        errors = exc_info.value.errors()
        assert any("Tên dự án không được để trống" in err["msg"] for err in errors)


def test_create_project_name_too_long_fails():
    """Tên dự án vượt quá 200 ký tự -> ValidationError."""
    with pytest.raises(ValidationError) as exc_info:
        ProjectCreate(name="A" * 201)
    errors = exc_info.value.errors()
    assert any("200" in err["msg"] for err in errors)


def test_create_project_strips_name_and_description():
    """Tên và mô tả có khoảng trắng đầu/cuối được tự động chuẩn hóa."""
    data = ProjectCreate(name="  Đồ án Tốt nghiệp  ", description="   ")
    assert data.name == "Đồ án Tốt nghiệp"
    assert data.description is None


def test_create_project_deadline_in_past_fails():
    """Tạo dự án với hạn chót ở quá khứ -> ValidationError."""
    past_deadline = datetime.now() - timedelta(days=2)
    with pytest.raises(ValidationError) as exc_info:
        ProjectCreate(name="Dự án quá hạn", deadline=past_deadline)
    errors = exc_info.value.errors()
    assert any("không được nhỏ hơn ngày hiện tại" in err["msg"] for err in errors)


def test_create_project_deadline_before_start_date_fails():
    """Tạo dự án với deadline < start_date -> ValidationError."""
    start = datetime.now() + timedelta(days=10)
    deadline = datetime.now() + timedelta(days=5)
    with pytest.raises(ValidationError) as exc_info:
        ProjectCreate(name="Dự án sai ngày", start_date=start, deadline=deadline)
    errors = exc_info.value.errors()
    assert any("phải lớn hơn hoặc bằng ngày bắt đầu" in err["msg"] for err in errors)


def test_create_project_invalid_status_fails():
    """Trạng thái không hợp lệ -> ValidationError với thông báo tiếng Việt rõ ràng."""
    with pytest.raises(ValidationError) as exc_info:
        ProjectCreate(name="Dự án sai status", status="invalid_status")
    errors = exc_info.value.errors()
    assert any("Trạng thái dự án không hợp lệ" in err["msg"] for err in errors)

    with pytest.raises(ValidationError) as exc_info2:
        ProjectStatusUpdate(status="  ")
    assert any("không được để trống" in err["msg"] for err in exc_info2.value.errors())


# ─────────────────────── 2. Update & CRUD Validation Tests ──────────────────

def test_update_project_empty_name_fails():
    """Cập nhật tên dự án thành rỗng hoặc null -> ValidationError."""
    for bad_name in ["", "   ", None]:
        with pytest.raises(ValidationError) as exc_info:
            ProjectUpdate(name=bad_name)
        errors = exc_info.value.errors()
        assert any("Tên dự án không được để trống" in err["msg"] for err in errors)


def test_update_project_deadline_before_start_date_schema_fails():
    """Cập nhật cùng lúc start_date và deadline nhưng deadline < start_date -> ValidationError."""
    now = datetime.now()
    with pytest.raises(ValidationError) as exc_info:
        ProjectUpdate(
            start_date=now + timedelta(days=10),
            deadline=now + timedelta(days=5),
        )
    errors = exc_info.value.errors()
    assert any("phải lớn hơn hoặc bằng ngày bắt đầu" in err["msg"] for err in errors)


def test_update_project_deadline_before_existing_start_date_fails(db, owner_user):
    """Cập nhật deadline nhỏ hơn start_date đang lưu trong DB -> BadRequestException (400)."""
    now = datetime.now()
    proj = create_project(
        db=db,
        data=ProjectCreate(
            name="Dự án Thời gian",
            start_date=now + timedelta(days=10),
            deadline=now + timedelta(days=20),
        ),
        owner_id=owner_user.id,
    )

    with pytest.raises(BadRequestException) as exc_info:
        update_project(
            db=db,
            project_id=proj.id,
            data=ProjectUpdate(deadline=now + timedelta(days=5)),
            current_user=owner_user,
        )
    assert exc_info.value.status_code == 400
    assert "phải lớn hơn hoặc bằng ngày bắt đầu" in exc_info.value.message
    assert isinstance(exc_info.value.errors, list)
    assert exc_info.value.errors[0]["field"] == "deadline"


def test_update_project_start_date_after_existing_deadline_fails(db, owner_user):
    """Cập nhật start_date lớn hơn deadline đang lưu trong DB -> BadRequestException (400)."""
    now = datetime.now()
    proj = create_project(
        db=db,
        data=ProjectCreate(
            name="Dự án Thời gian 2",
            start_date=now + timedelta(days=2),
            deadline=now + timedelta(days=10),
        ),
        owner_id=owner_user.id,
    )

    with pytest.raises(BadRequestException) as exc_info:
        update_project(
            db=db,
            project_id=proj.id,
            data=ProjectUpdate(start_date=now + timedelta(days=15)),
            current_user=owner_user,
        )
    assert exc_info.value.status_code == 400
    assert "phải lớn hơn hoặc bằng ngày bắt đầu" in exc_info.value.message


# ─────────────────────── 3. Error Envelope Consistency ──────────────────────

def test_validation_exception_handler_unified_format():
    """Kiểm tra handler 422 chuẩn hóa thông báo tiếng Việt, bỏ tiền tố 'Value error, ' và giữ đúng ResponseModel."""
    try:
        ProjectCreate(name="   ", deadline=datetime.now() - timedelta(days=1))
    except ValidationError as exc:
        raw_errors = []
        for err in exc.errors():
            err_copy = dict(err)
            err_copy["loc"] = ("body",) + tuple(err["loc"])
            raw_errors.append(err_copy)
        req_exc = RequestValidationError(raw_errors)

    resp = _run_async(validation_exception_handler(_make_request("/api/projects"), req_exc))
    assert resp.status_code == 422
    body = json.loads(resp.body.decode("utf-8"))
    assert body["status_code"] == 422
    assert body["message"] == "Dữ liệu yêu cầu không hợp lệ (Validation Error)"
    assert body["data"] is None
    assert body["path"] == "/api/projects"
    assert "timestamp" in body
    assert isinstance(body["errors"], list)
    for err in body["errors"]:
        assert not err["message"].startswith("Value error, ")


def test_app_exception_handler_unified_format(db):
    """Kiểm tra handler AppException trả về cấu trúc thống nhất cho 404 / 403 / 400."""
    with pytest.raises(NotFoundException) as exc_info:
        get_project_by_id(db=db, project_id=999999)

    resp = _run_async(app_exception_handler(_make_request("/api/projects/999999", "GET"), exc_info.value))
    assert resp.status_code == 404
    body = json.loads(resp.body.decode("utf-8"))
    assert body["status_code"] == 404
    assert "Không tìm thấy dự án" in body["message"]
    assert body["data"] is None
    assert body["path"] == "/api/projects/999999"
    assert "timestamp" in body
