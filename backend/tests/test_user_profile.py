"""
Bộ kiểm thử chức năng:
- Xem thông tin cá nhân
- Sửa thông tin cá nhân (họ tên, email, chặn email trùng)
- Đổi mật khẩu (kiểm tra mật khẩu cũ, chặn mật khẩu mới trùng mật khẩu cũ, kiểm tra độ dài)
"""
import io
from pathlib import Path
import pytest
from fastapi import UploadFile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.datastructures import Headers
from starlette.requests import Request

from app.core.exceptions import BadRequestException, ConflictException, NotFoundException
from app.core.security import hash_password, verify_password
from app.crud.users import (
    change_user_password,
    get_user_by_id,
    update_user_profile,
    upload_user_avatar,
)
from app.db.session import Base
from app.models.users import User, UserRole
from app.routers.users import upload_current_user_avatar
from app.schemas.users import ChangePasswordRequest, UserProfileUpdate

TEST_DB_URL = "sqlite:///:memory:"
test_engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db():
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def sample_users(db):
    user1 = User(
        email="sinhvien1@ptit.edu.vn",
        full_name="Nguyễn Văn A",
        hashed_password=hash_password("matkhauCu123"),
        role=UserRole.STUDENT,
        is_active=True,
    )
    user2 = User(
        email="sinhvien2@ptit.edu.vn",
        full_name="Trần Thị B",
        hashed_password=hash_password("matkhauKhac123"),
        role=UserRole.STUDENT,
        is_active=True,
    )
    db.add_all([user1, user2])
    db.commit()
    db.refresh(user1)
    db.refresh(user2)
    return {"user1": user1, "user2": user2}


def test_get_user_profile(db, sample_users):
    """Xem thông tin cá nhân thành công."""
    user1 = sample_users["user1"]
    profile = get_user_by_id(db, user1.id)
    assert profile.id == user1.id
    assert profile.email == "sinhvien1@ptit.edu.vn"
    assert profile.full_name == "Nguyễn Văn A"


def test_update_profile_fullname_success(db, sample_users):
    """Cập nhật họ và tên thành công."""
    user1 = sample_users["user1"]
    updated = update_user_profile(
        db=db,
        user_id=user1.id,
        profile_data=UserProfileUpdate(full_name="Nguyễn Văn A (Đã cập nhật)"),
    )
    assert updated.full_name == "Nguyễn Văn A (Đã cập nhật)"
    assert updated.email == "sinhvien1@ptit.edu.vn"


def test_update_profile_email_success(db, sample_users):
    """Cập nhật email mới thành công khi không bị trùng."""
    user1 = sample_users["user1"]
    updated = update_user_profile(
        db=db,
        user_id=user1.id,
        profile_data=UserProfileUpdate(email="email_moi@ptit.edu.vn"),
    )
    assert updated.email == "email_moi@ptit.edu.vn"


def test_update_profile_duplicate_email(db, sample_users):
    """Chặn cập nhật email trùng với tài khoản khác -> ConflictException."""
    user1 = sample_users["user1"]
    user2 = sample_users["user2"]

    with pytest.raises(ConflictException) as exc_info:
        update_user_profile(
            db=db,
            user_id=user1.id,
            profile_data=UserProfileUpdate(email=user2.email),
        )
    assert "đã được sử dụng" in str(exc_info.value.message)


def test_update_profile_empty_name(db, sample_users):
    """Chặn cập nhật họ tên rỗng -> BadRequestException."""
    user1 = sample_users["user1"]

    with pytest.raises(BadRequestException):
        update_user_profile(
            db=db,
            user_id=user1.id,
            profile_data=UserProfileUpdate(full_name="   "),
        )


def test_update_profile_avatar_and_bio_success(db, sample_users):
    """Cập nhật avatar_url và bio thành công."""
    user1 = sample_users["user1"]
    avatar = "https://example.com/images/avatar.jpg"
    bio = "Sinh viên năm cuối ngành Công nghệ Thông tin PTIT."

    updated = update_user_profile(
        db=db,
        user_id=user1.id,
        profile_data=UserProfileUpdate(avatar_url=avatar, bio=bio),
    )
    assert updated.avatar_url == avatar
    assert updated.bio == bio

    # Kiểm tra dữ liệu được lưu bền vững trong DB
    user_in_db = get_user_by_id(db, user1.id)
    assert user_in_db.avatar_url == avatar
    assert user_in_db.bio == bio


def test_update_profile_clear_avatar_and_bio(db, sample_users):
    """Cho phép xóa avatar_url và bio bằng cách truyền chuỗi rỗng / khoảng trắng."""
    user1 = sample_users["user1"]
    # Trước tiên set giá trị
    update_user_profile(
        db=db,
        user_id=user1.id,
        profile_data=UserProfileUpdate(
            avatar_url="https://example.com/old.png",
            bio="Mô tả cũ",
        ),
    )
    # Sau đó cập nhật với chuỗi rỗng để xóa
    updated = update_user_profile(
        db=db,
        user_id=user1.id,
        profile_data=UserProfileUpdate(avatar_url="  ", bio=""),
    )
    assert updated.avatar_url is None
    assert updated.bio is None


def test_change_password_success(db, sample_users):
    """Đổi mật khẩu thành công khi cung cấp đúng mật khẩu cũ và mật khẩu mới đủ mạnh."""
    user1 = sample_users["user1"]
    result = change_user_password(
        db=db,
        user_id=user1.id,
        old_password="matkhauCu123",
        new_password="MatKhauMoi@456",
    )
    assert result is True

    # Xác nhận mật khẩu mới đã được cập nhật
    db.refresh(user1)
    assert verify_password("MatKhauMoi@456", user1.hashed_password)
    assert not verify_password("matkhauCu123", user1.hashed_password)


def test_change_password_wrong_old_password(db, sample_users):
    """Báo lỗi khi mật khẩu cũ không chính xác -> BadRequestException."""
    user1 = sample_users["user1"]

    with pytest.raises(BadRequestException) as exc_info:
        change_user_password(
            db=db,
            user_id=user1.id,
            old_password="saiMatKhauCu",
            new_password="MatKhauMoi@456",
        )
    assert "Mật khẩu hiện tại không chính xác" in str(exc_info.value.message)


def test_change_password_same_as_old(db, sample_users):
    """Chặn mật khẩu mới trùng mật khẩu cũ -> BadRequestException."""
    user1 = sample_users["user1"]

    with pytest.raises(BadRequestException) as exc_info:
        change_user_password(
            db=db,
            user_id=user1.id,
            old_password="matkhauCu123",
            new_password="matkhauCu123",
        )
    assert "không được trùng" in str(exc_info.value.message)


def test_change_password_weak_rejected_and_not_saved(db, sample_users):
    """Chặn mật khẩu mới yếu (thiếu độ dài/hoa/thường/số/ký tự đặc biệt) và không lưu vào DB."""
    user1 = sample_users["user1"]

    for weak_pw in ["123", "12345678", "matkhaumoi123", "MatKhauMoi456", "MatKhauMoi@abc"]:
        with pytest.raises(BadRequestException) as exc_info:
            change_user_password(
                db=db,
                user_id=user1.id,
                old_password="matkhauCu123",
                new_password=weak_pw,
            )
        assert exc_info.value.message == "Mật khẩu mới quá yếu vui lòng chọn mật khẩu mạnh hơn!"

        # Đảm bảo mật khẩu trong DB vẫn giữ nguyên mật khẩu cũ
        db.refresh(user1)
        assert verify_password("matkhauCu123", user1.hashed_password)
        assert not verify_password(weak_pw, user1.hashed_password)


def _make_upload_file(filename: str, content: bytes, content_type: str = "image/png") -> UploadFile:
    return UploadFile(
        file=io.BytesIO(content),
        filename=filename,
        headers=Headers({"content-type": content_type}),
    )


def test_upload_avatar_success_and_replaces_old_file(db, sample_users, tmp_path):
    """Upload file ảnh đại diện hợp lệ -> lưu file, cập nhật avatar_url & xóa file cũ khi đổi ảnh mới."""
    user1 = sample_users["user1"]
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32

    updated1 = upload_user_avatar(
        db=db,
        user_id=user1.id,
        file=_make_upload_file("avatar1.png", png_bytes, "image/png"),
        full_name="Nguyễn Văn A (Avatar)",
        bio="Đang học năm cuối PTIT",
        upload_dir=tmp_path,
    )
    assert updated1.avatar_url.startswith("/uploads/avatars/user_")
    assert updated1.avatar_url.endswith(".png")
    assert updated1.full_name == "Nguyễn Văn A (Avatar)"
    assert updated1.bio == "Đang học năm cuối PTIT"

    first_url = updated1.avatar_url
    old_file = tmp_path / Path(first_url).name
    assert old_file.is_file()

    # Upload ảnh thứ 2 (JPG) -> file cũ phải được dọn dẹp
    jpg_bytes = b"\xff\xd8\xff\xe0" + b"\x00" * 32
    updated2 = upload_user_avatar(
        db=db,
        user_id=user1.id,
        file=_make_upload_file("avatar2.jpg", jpg_bytes, "image/jpeg"),
        upload_dir=tmp_path,
    )
    assert updated2.avatar_url != first_url
    assert updated2.avatar_url.endswith(".jpg")
    new_file = tmp_path / Path(updated2.avatar_url).name
    assert new_file.is_file()
    assert not old_file.exists()


def test_upload_avatar_rejects_invalid_files(db, sample_users, tmp_path):
    """Chặn file sai định dạng, giả mạo đuôi ảnh, file rỗng hoặc quá 5MB."""
    user1 = sample_users["user1"]

    # 1. Sai phần mở rộng (.txt)
    with pytest.raises(BadRequestException) as exc_ext:
        upload_user_avatar(
            db=db,
            user_id=user1.id,
            file=_make_upload_file("malware.txt", b"hello", "text/plain"),
            upload_dir=tmp_path,
        )
    assert "Định dạng ảnh không hợp lệ" in exc_ext.value.message

    # 2. Đuôi .png nhưng nội dung không phải ảnh (fake magic bytes)
    with pytest.raises(BadRequestException) as exc_magic:
        upload_user_avatar(
            db=db,
            user_id=user1.id,
            file=_make_upload_file("fake.png", b"not-actually-a-png", "image/png"),
            upload_dir=tmp_path,
        )
    assert "Nội dung file không phải là ảnh hợp lệ" in exc_magic.value.message

    # 3. File rỗng
    with pytest.raises(BadRequestException) as exc_empty:
        upload_user_avatar(
            db=db,
            user_id=user1.id,
            file=_make_upload_file("empty.png", b"", "image/png"),
            upload_dir=tmp_path,
        )
    assert "bị rỗng" in exc_empty.value.message

    # 4. File vượt quá 5MB
    oversized = b"\x89PNG\r\n\x1a\n" + b"\x00" * (5 * 1024 * 1024 + 10)
    with pytest.raises(BadRequestException) as exc_size:
        upload_user_avatar(
            db=db,
            user_id=user1.id,
            file=_make_upload_file("huge.png", oversized, "image/png"),
            upload_dir=tmp_path,
        )
    assert "không được vượt quá 5MB" in exc_size.value.message


def test_upload_avatar_router_endpoint(db, sample_users, tmp_path, monkeypatch):
    """Kiểm tra endpoint router POST /api/users/me/avatar trả về ResponseModel 200 chuẩn."""
    import app.crud.users as crud_users

    monkeypatch.setattr(crud_users, "AVATAR_UPLOAD_DIR", tmp_path)
    user1 = sample_users["user1"]
    req = Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/users/me/avatar",
            "headers": [],
            "query_string": b"",
            "client": ("127.0.0.1", 8000),
            "server": ("127.0.0.1", 8000),
        }
    )
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
    resp = upload_current_user_avatar(
        request=req,
        file=_make_upload_file("profile.png", png_bytes, "image/png"),
        full_name="Trần Văn Router",
        bio="Bio mới qua upload",
        db=db,
        current_user=user1,
    )
    assert resp.status_code == 200
    assert resp.message == "Cập nhật ảnh đại diện thành công."
    assert resp.data["avatar_url"].startswith("/uploads/avatars/user_")
    assert resp.data["full_name"] == "Trần Văn Router"
    assert resp.data["bio"] == "Bio mới qua upload"

