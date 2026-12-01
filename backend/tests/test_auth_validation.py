"""
Bộ kiểm thử Validation dữ liệu & Chuẩn hóa lỗi API:
- Đăng ký (Register)
- Đăng nhập (Login)
- Đổi mật khẩu (Change Password)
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
from app.core.exception_handlers import app_exception_handler, validation_exception_handler
from app.core.exceptions import BadRequestException, ForbiddenException, UnauthorizedException
from app.core.security import hash_password, verify_password
from app.crud.auth import login_user_service, refresh_token_service, register_user_service
from app.crud.users import change_user_password
from app.db.session import Base
from app.models.users import User
from app.schemas.auth import LoginRequest, RefreshTokenRequest, RegisterRequest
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


def _run_async(coro):
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    finally:
        coro.close()


def _make_request(path: str = "/api/auth/register") -> Request:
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


# ─────────────────────── 1. Register Validation Tests ──────────────────────

def test_register_normalizes_email_and_fullname(db):
    """Đăng ký tự động chuẩn hóa email về chữ thường, trim khoảng trắng họ tên."""
    req = RegisterRequest(
        email="  Student1@PTIT.EDU.VN  ",
        password="Password@123",
        full_name="  Nguyễn Văn An  ",
        role="student",
    )
    assert req.email == "student1@ptit.edu.vn"
    assert req.full_name == "Nguyễn Văn An"
    assert req.role == UserRole.STUDENT

    user = register_user_service(db=db, register_data=req)
    assert user.email == "student1@ptit.edu.vn"
    assert user.full_name == "Nguyễn Văn An"


def test_register_invalid_inputs_validation_errors():
    """Đăng ký với email sai, tên rỗng, mật khẩu yếu, role sai -> ValidationError."""
    # 1. Tên rỗng / chỉ chứa khoảng trắng
    for bad_name in ["", "   ", None]:
        with pytest.raises(ValidationError) as exc_info:
            RegisterRequest(email="a@ptit.edu.vn", password="Password@123", full_name=bad_name)
        assert any("Họ và tên không được để trống" in err["msg"] for err in exc_info.value.errors())

    # 2. Mật khẩu toàn khoảng trắng hoặc mật khẩu yếu (ngắn, thiếu hoa/thường/số/ký tự đặc biệt)
    with pytest.raises(ValidationError) as exc_pw_space:
        RegisterRequest(email="a@ptit.edu.vn", password="        ", full_name="An")
    assert any("không được để trống" in err["msg"] for err in exc_pw_space.value.errors())

    for weak_pw in ["123", "123456", "12345678", "password123", "PASSWORD@123", "Password123", "Password@abc"]:
        with pytest.raises(ValidationError) as exc_pw_weak:
            RegisterRequest(email="a@ptit.edu.vn", password=weak_pw, full_name="An")
        assert any("Mật khẩu quá yếu" in err["msg"] for err in exc_pw_weak.value.errors())

    # 3. Role không hợp lệ
    with pytest.raises(ValidationError) as exc_role:
        RegisterRequest(email="a@ptit.edu.vn", password="Password@123", full_name="An", role="SUPERADMIN")
    assert any("Vai trò không hợp lệ" in err["msg"] for err in exc_role.value.errors())


def test_register_invalid_email_localized_handler():
    """Lỗi email không hợp lệ được chuẩn hóa sang tiếng Việt qua validation_exception_handler."""
    with pytest.raises(ValidationError) as exc_info:
        RegisterRequest(email="not-an-email", password="Password@123", full_name="An")

    raw_errors = [dict(err, loc=("body",) + tuple(err["loc"])) for err in exc_info.value.errors()]
    resp = _run_async(
        validation_exception_handler(_make_request("/api/auth/register"), RequestValidationError(raw_errors))
    )
    assert resp.status_code == 422
    body = json.loads(resp.body.decode("utf-8"))
    assert body["status_code"] == 422
    assert body["message"] == "Dữ liệu yêu cầu không hợp lệ (Validation Error)"
    assert body["errors"][0]["field"] == "email"
    assert "email hợp lệ" in body["errors"][0]["message"]


def test_register_duplicate_email_unified_error(db):
    """Đăng ký trùng email (kể cả khác hoa/thường) -> BadRequestException 400 chuẩn hóa."""
    req1 = RegisterRequest(email="dup@ptit.edu.vn", password="Password@123", full_name="User 1")
    register_user_service(db=db, register_data=req1)

    req2 = RegisterRequest(email="DUP@ptit.edu.vn", password="Password@123", full_name="User 2")
    with pytest.raises(BadRequestException) as exc_info:
        register_user_service(db=db, register_data=req2)

    resp = _run_async(app_exception_handler(_make_request("/api/auth/register"), exc_info.value))
    assert resp.status_code == 400
    body = json.loads(resp.body.decode("utf-8"))
    assert body["status_code"] == 400
    assert body["message"] == "Email này đã được sử dụng. Vui lòng chọn email khác."
    assert body["errors"] == "Email này đã được sử dụng. Vui lòng chọn email khác."


# ─────────────────────── 2. Login Validation Tests ─────────────────────────

def test_login_normalizes_email_and_succeeds(db):
    """Đăng nhập hỗ trợ email có khoảng trắng hoặc chữ hoa."""
    register_user_service(
        db=db,
        register_data=RegisterRequest(email="login@ptit.edu.vn", password="Secret@123", full_name="Login User"),
    )
    login_req = LoginRequest(email="  LOGIN@PTIT.EDU.VN ", password="Secret@123")
    res = login_user_service(db=db, login_data=login_req)
    assert "access_token" in res
    assert "refresh_token" in res
    assert res["user"]["email"] == "login@ptit.edu.vn"


def test_login_empty_password_validation_error():
    """Đăng nhập với mật khẩu rỗng hoặc toàn khoảng trắng -> ValidationError."""
    for bad_pw in ["", "   "]:
        with pytest.raises(ValidationError) as exc_info:
            LoginRequest(email="login@ptit.edu.vn", password=bad_pw)
        assert any("không được để trống" in err["msg"] for err in exc_info.value.errors())


def test_login_wrong_credentials_and_inactive_user(db):
    """Sai mật khẩu -> 401; Tài khoản bị khóa -> 403 với cấu trúc thống nhất."""
    user = register_user_service(
        db=db,
        register_data=RegisterRequest(email="locked@ptit.edu.vn", password="Secret@123", full_name="Locked"),
    )

    # Sai mật khẩu -> 401
    with pytest.raises(UnauthorizedException) as exc_401:
        login_user_service(db=db, login_data=LoginRequest(email="locked@ptit.edu.vn", password="wrong"))
    resp_401 = _run_async(app_exception_handler(_make_request("/api/auth/login"), exc_401.value))
    assert resp_401.status_code == 401
    assert json.loads(resp_401.body.decode("utf-8"))["message"] == "Email hoặc mật khẩu không chính xác."

    # Tài khoản bị vô hiệu hóa -> 403
    user.is_active = False
    db.commit()
    with pytest.raises(ForbiddenException) as exc_403:
        login_user_service(db=db, login_data=LoginRequest(email="locked@ptit.edu.vn", password="Secret@123"))
    resp_403 = _run_async(app_exception_handler(_make_request("/api/auth/login"), exc_403.value))
    assert resp_403.status_code == 403
    assert json.loads(resp_403.body.decode("utf-8"))["message"] == "Tài khoản đã bị vô hiệu hóa."


# ─────────────────────── 3. Change Password Validation Tests ───────────────

def test_change_password_schema_validations():
    """Kiểm tra validate đầu vào ChangePasswordRequest."""
    # 1. Mật khẩu cũ rỗng / toàn khoảng trắng
    with pytest.raises(ValidationError) as exc_old:
        ChangePasswordRequest(old_password="   ", new_password="NewPassword@123")
    assert any("Mật khẩu hiện tại không được để trống" in err["msg"] for err in exc_old.value.errors())

    # 2. Mật khẩu mới toàn khoảng trắng hoặc yếu
    with pytest.raises(ValidationError) as exc_new_space:
        ChangePasswordRequest(old_password="oldpassword123", new_password="        ")
    assert any("không được để trống" in err["msg"] for err in exc_new_space.value.errors())

    with pytest.raises(ValidationError) as exc_new_short:
        ChangePasswordRequest(old_password="oldpassword123", new_password="123")
    assert any("Mật khẩu mới quá yếu" in err["msg"] for err in exc_new_short.value.errors())

    # 3. Mật khẩu mới trùng mật khẩu cũ
    with pytest.raises(ValidationError) as exc_same:
        ChangePasswordRequest(old_password="SamePassword@123", new_password="SamePassword@123")
    assert any("không được trùng" in err["msg"] for err in exc_same.value.errors())

    # 4. Xác nhận mật khẩu không khớp (khi có truyền confirm_password)
    with pytest.raises(ValidationError) as exc_confirm:
        ChangePasswordRequest(
            old_password="oldpassword123",
            new_password="NewPassword@123",
            confirm_password="OtherPassword@123",
        )
    assert any("không khớp" in err["msg"] for err in exc_confirm.value.errors())


def test_change_password_success_and_wrong_old_password(db):
    """Đổi mật khẩu thành công và chặn mật khẩu cũ sai ở tầng CRUD."""
    user = register_user_service(
        db=db,
        register_data=RegisterRequest(email="cpw@ptit.edu.vn", password="OldPassword@123", full_name="CPW User"),
    )

    with pytest.raises(BadRequestException) as exc_wrong:
        change_user_password(db=db, user_id=user.id, old_password="wrongpassword", new_password="NewPassword@123")
    assert exc_wrong.value.status_code == 400
    assert "không chính xác" in exc_wrong.value.message

    req = ChangePasswordRequest(
        old_password="OldPassword@123",
        new_password="NewPassword@123",
        confirm_password="NewPassword@123",
    )
    ok = change_user_password(db=db, user_id=user.id, old_password=req.old_password, new_password=req.new_password)
    assert ok is True
    db.refresh(user)
    assert verify_password("NewPassword@123", user.hashed_password)

