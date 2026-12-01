"""
Bộ kiểm thử API Đổi mật khẩu (`POST /api/users/change-password`):
- Đổi mật khẩu thành công (200 OK) và xác nhận đăng nhập lại bằng mật khẩu mới.
- Sai mật khẩu cũ (400 Bad Request).
- Mật khẩu mới yếu (< 6 ký tự hoặc toàn khoảng trắng) (422 Validation Error).
- Mật khẩu mới trùng mật khẩu cũ (422 / 400).
- Xác nhận mật khẩu mới không khớp (422).
- Thiếu hoặc sai token xác thực (401 Unauthorized).
"""
import json
import pytest
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.requests import Request

from app import models as _models  # noqa: F401
from app.core.deps import get_current_user
from app.core.exception_handlers import app_exception_handler, validation_exception_handler
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.core.security import create_access_token, hash_password, verify_password
from app.crud.auth import login_user_service
from app.db.session import Base
from app.models.users import User
from app.routers.users import change_password_endpoint
from app.schemas.auth import LoginRequest
from app.schemas.users import ChangePasswordRequest, UserRole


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
def active_user(db):
    user = User(
        email="changepass@ptit.edu.vn",
        full_name="Sinh Viên Test",
        hashed_password=hash_password("MatKhauCu@123"),
        role=UserRole.STUDENT,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _run_async(coro):
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    finally:
        coro.close()


def _make_request(path: str = "/api/users/change-password") -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": path,
            "headers": [],
            "query_string": b"",
            "client": ("127.0.0.1", 8000),
            "server": ("127.0.0.1", 8000),
        }
    )


def test_api_change_password_success_and_relogin(db, active_user):
    """TC_CPW_01: Đổi mật khẩu thành công -> 200 OK, đăng nhập được bằng mật khẩu mới."""
    req_data = ChangePasswordRequest(
        old_password="MatKhauCu@123",
        new_password="MatKhauMoi@456",
        confirm_password="MatKhauMoi@456",
    )
    resp = change_password_endpoint(
        request=_make_request(),
        data=req_data,
        db=db,
        current_user=active_user,
    )
    assert resp.status_code == 200
    assert resp.message == "Đổi mật khẩu thành công."
    assert resp.data is None
    assert resp.path == "/api/users/change-password"

    # Đăng nhập bằng mật khẩu mới thành công
    login_res = login_user_service(
        db=db,
        login_data=LoginRequest(email="changepass@ptit.edu.vn", password="MatKhauMoi@456"),
    )
    assert "access_token" in login_res

    # Mật khẩu cũ không còn đăng nhập được -> 401
    with pytest.raises(UnauthorizedException):
        login_user_service(
            db=db,
            login_data=LoginRequest(email="changepass@ptit.edu.vn", password="MatKhauCu@123"),
        )


def test_api_change_password_wrong_old_password(db, active_user):
    """TC_CPW_02: Nhập sai mật khẩu cũ -> 400 Bad Request, mật khẩu trong DB giữ nguyên."""
    req_data = ChangePasswordRequest(
        old_password="SaiMatKhauCu999",
        new_password="MatKhauMoi@456",
    )
    with pytest.raises(BadRequestException) as exc_info:
        change_password_endpoint(
            request=_make_request(),
            data=req_data,
            db=db,
            current_user=active_user,
        )

    resp = _run_async(app_exception_handler(_make_request(), exc_info.value))
    assert resp.status_code == 400
    body = json.loads(resp.body.decode("utf-8"))
    assert body["status_code"] == 400
    assert body["message"] == "Mật khẩu hiện tại không chính xác."
    assert body["data"] is None

    db.refresh(active_user)
    assert verify_password("MatKhauCu@123", active_user.hashed_password)


@pytest.mark.parametrize(
    "weak_password,expected_keyword",
    [
        ("123", "Mật khẩu mới quá yếu vui lòng chọn mật khẩu mạnh hơn!"),
        ("12345678", "Mật khẩu mới quá yếu vui lòng chọn mật khẩu mạnh hơn!"),
        ("matkhaumoi123", "Mật khẩu mới quá yếu vui lòng chọn mật khẩu mạnh hơn!"),
        ("MATKHAUMOI@123", "Mật khẩu mới quá yếu vui lòng chọn mật khẩu mạnh hơn!"),
        ("MatKhauMoi@abc", "Mật khẩu mới quá yếu vui lòng chọn mật khẩu mạnh hơn!"),
        ("MatKhauMoi123", "Mật khẩu mới quá yếu vui lòng chọn mật khẩu mạnh hơn!"),
        ("        ", "không được để trống"),
        ("", "không được để trống"),
    ],
)
def test_api_change_password_weak_new_password(db, active_user, weak_password, expected_keyword):
    """TC_CPW_03: Mật khẩu mới yếu -> 422 Validation Error, bắt nhập lại mật khẩu khỏe hơn và không lưu DB."""
    with pytest.raises(ValidationError) as exc_info:
        ChangePasswordRequest(old_password="MatKhauCu@123", new_password=weak_password)

    raw_errors = [dict(err, loc=("body",) + tuple(err["loc"])) for err in exc_info.value.errors()]
    resp = _run_async(
        validation_exception_handler(_make_request(), RequestValidationError(raw_errors))
    )
    assert resp.status_code == 422
    body = json.loads(resp.body.decode("utf-8"))
    assert body["status_code"] == 422
    assert body["message"] == "Dữ liệu yêu cầu không hợp lệ (Validation Error)"
    assert any(
        err["field"] == "new_password" and expected_keyword in err["message"]
        for err in body["errors"]
    )

    # Đảm bảo mật khẩu cũ trong DB không bị thay đổi
    db.refresh(active_user)
    assert verify_password("MatKhauCu@123", active_user.hashed_password)


def test_api_change_password_same_as_old():
    """TC_CPW_04: Mật khẩu mới trùng với mật khẩu cũ -> 422 Validation Error."""
    with pytest.raises(ValidationError) as exc_info:
        ChangePasswordRequest(old_password="MatKhauCu@123", new_password="MatKhauCu@123")

    raw_errors = [dict(err, loc=("body",) + tuple(err["loc"])) for err in exc_info.value.errors()]
    resp = _run_async(
        validation_exception_handler(_make_request(), RequestValidationError(raw_errors))
    )
    assert resp.status_code == 422
    body = json.loads(resp.body.decode("utf-8"))
    assert any("không được trùng" in err["message"] for err in body["errors"])


def test_api_change_password_confirm_mismatch():
    """TC_CPW_05: Xác nhận mật khẩu mới không khớp -> 422 Validation Error."""
    with pytest.raises(ValidationError) as exc_info:
        ChangePasswordRequest(
            old_password="MatKhauCu@123",
            new_password="MatKhauMoi@456",
            confirm_password="MatKhauKhac@789",
        )

    raw_errors = [dict(err, loc=("body",) + tuple(err["loc"])) for err in exc_info.value.errors()]
    resp = _run_async(
        validation_exception_handler(_make_request(), RequestValidationError(raw_errors))
    )
    assert resp.status_code == 422
    body = json.loads(resp.body.decode("utf-8"))
    assert any("không khớp" in err["message"] for err in body["errors"])


def test_api_change_password_unauthorized(db):
    """TC_CPW_06: Không có token hoặc token không hợp lệ -> 401 Unauthorized."""
    with pytest.raises(UnauthorizedException) as exc_info:
        get_current_user(credentials=None, db=db)

    resp = _run_async(app_exception_handler(_make_request(), exc_info.value))
    assert resp.status_code == 401
    body = json.loads(resp.body.decode("utf-8"))
    assert body["status_code"] == 401

