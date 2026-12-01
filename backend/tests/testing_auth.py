import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models as _models  # noqa: F401 - Đăng ký các model vào Base.metadata
from app.db.session import Base, get_db
from app.main import app


# Cấu hình SQLite in-memory dùng riêng cho test để không phụ thuộc MySQL bên ngoài
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def assert_response_envelope(body: dict, expected_status: int, expected_path: str) -> None:
    """Kiểm tra cấu trúc ResponseModel chuẩn chung của hệ thống."""
    assert body["status_code"] == expected_status
    assert isinstance(body["message"], str) and len(body["message"]) > 0
    assert body["path"] == expected_path
    assert "timestamp" in body and body["timestamp"] is not None
    assert "data" in body
    assert "errors" in body


@pytest.fixture()
def client():
    """Khởi tạo DB test sạch cho mỗi test case và override dependency get_db."""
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


def test_register_success(client: TestClient) -> None:
    """Trường hợp 1: Đăng ký tài khoản hợp lệ trả về 201 và không lộ mật khẩu."""
    payload = {
        "email": "student1@example.com",
        "password": "Password@123",
        "full_name": "Nguyen Van A",
        "role": "STUDENT",
    }

    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201

    body = response.json()
    assert_response_envelope(body, 201, "/api/auth/register")
    assert body["message"] == "Đăng ký tài khoản thành công"
    assert body["errors"] is None

    user_data = body["data"]
    assert user_data["email"] == payload["email"]
    assert user_data["full_name"] == payload["full_name"]
    assert user_data["role"] == "STUDENT"
    assert user_data["is_active"] is True
    assert "id" in user_data
    assert "password" not in user_data
    assert "hashed_password" not in user_data


def test_register_duplicate_email(client: TestClient) -> None:
    """Trường hợp 2: Đăng ký trùng email trả về lỗi 400 với thông báo rõ ràng."""
    payload = {
        "email": "duplicate@example.com",
        "password": "Password@123",
        "full_name": "Nguyen Van B",
        "role": "STUDENT",
    }

    first_res = client.post("/api/auth/register", json=payload)
    assert first_res.status_code == 201

    second_res = client.post("/api/auth/register", json=payload)
    assert second_res.status_code == 400

    body = second_res.json()
    assert_response_envelope(body, 400, "/api/auth/register")
    assert body["data"] is None
    assert body["message"] == "Email này đã được sử dụng. Vui lòng chọn email khác."
    assert body["errors"] == "Email này đã được sử dụng. Vui lòng chọn email khác."


def test_register_missing_fields(client: TestClient) -> None:
    """Trường hợp 3: Đăng ký thiếu trường bắt buộc trả về lỗi 422 (Validation Error)."""
    incomplete_payload = {
        "email": "missing@example.com",
    }

    response = client.post("/api/auth/register", json=incomplete_payload)
    assert response.status_code == 422

    body = response.json()
    assert_response_envelope(body, 422, "/api/auth/register")
    assert body["data"] is None
    assert body["message"] == "Dữ liệu yêu cầu không hợp lệ (Validation Error)"
    assert isinstance(body["errors"], list) and len(body["errors"]) >= 2

    missing_fields = {err["field"] for err in body["errors"]}
    assert "password" in missing_fields
    assert "full_name" in missing_fields


def test_login_success(client: TestClient) -> None:
    """Trường hợp 4: Đăng nhập đúng email và mật khẩu trả về 200 kèm bộ token."""
    register_payload = {
        "email": "login_ok@example.com",
        "password": "Secret@123",
        "full_name": "Tran Thi C",
        "role": "STUDENT",
    }
    reg_res = client.post("/api/auth/register", json=register_payload)
    assert reg_res.status_code == 201

    login_payload = {
        "email": "login_ok@example.com",
        "password": "Secret@123",
    }
    response = client.post("/api/auth/login", json=login_payload)
    assert response.status_code == 200

    body = response.json()
    assert_response_envelope(body, 200, "/api/auth/login")
    assert body["message"] == "Đăng nhập thành công"
    assert body["errors"] is None

    token_data = body["data"]
    assert isinstance(token_data["access_token"], str) and len(token_data["access_token"]) > 0
    assert isinstance(token_data["refresh_token"], str) and len(token_data["refresh_token"]) > 0
    assert token_data["token_type"] == "bearer"
    assert token_data["user"]["email"] == register_payload["email"]
    assert "hashed_password" not in token_data["user"]


def test_login_wrong_password(client: TestClient) -> None:
    """Trường hợp 5: Đăng nhập sai mật khẩu trả về lỗi 401."""
    register_payload = {
        "email": "wrong_pass@example.com",
        "password": "Correct@Password123",
        "full_name": "Le Van D",
        "role": "STUDENT",
    }
    reg_res = client.post("/api/auth/register", json=register_payload)
    assert reg_res.status_code == 201

    login_payload = {
        "email": "wrong_pass@example.com",
        "password": "incorrect_password",
    }
    response = client.post("/api/auth/login", json=login_payload)
    assert response.status_code == 401

    body = response.json()
    assert_response_envelope(body, 401, "/api/auth/login")
    assert body["data"] is None
    assert body["message"] == "Email hoặc mật khẩu không chính xác."
    assert body["errors"] == "Email hoặc mật khẩu không chính xác."
