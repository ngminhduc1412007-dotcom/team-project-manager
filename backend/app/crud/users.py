"""Module xử lý nghiệp vụ và thao tác cơ sở dữ liệu liên quan đến người dùng (Users)."""
from pathlib import Path
from typing import List, Optional
import uuid
from fastapi import UploadFile
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    NotFoundException,
)
from app.core.security import get_password_strength_error, hash_password, verify_password
from app.models.users import User
from app.schemas.users import UserProfileUpdate

# Cấu hình upload ảnh đại diện
AVATAR_UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "uploads" / "avatars"
AVATAR_URL_PREFIX = "/uploads/avatars/"
MAX_AVATAR_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_AVATAR_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
ALLOWED_AVATAR_MIME_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}


# Lấy thông tin người dùng theo ID trong DB.
def get_user_by_id(db: Session, user_id: int) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise NotFoundException(message=f"Không tìm thấy người dùng với id={user_id}.")
    return user


# Cập nhật thông tin cá nhân của người dùng (họ và tên, email, avatar_url, bio).
def update_user_profile(
    db: Session,
    user_id: int,
    profile_data: UserProfileUpdate,
) -> User:
    user = get_user_by_id(db, user_id)

    # 1. Cập nhật họ và tên nếu có
    if profile_data.full_name is not None:
        cleaned_name = profile_data.full_name.strip()
        if not cleaned_name:
            raise BadRequestException(message="Họ và tên không được để trống.")
        user.full_name = cleaned_name

    # 2. Cập nhật email nếu có và kiểm tra trùng lặp
    if profile_data.email is not None:
        normalized_email = profile_data.email.strip().lower()
        if normalized_email != user.email:
            existing_user = db.query(User).filter(
                User.email == normalized_email,
                User.id != user_id,
            ).first()
            if existing_user:
                raise ConflictException(message="Email này đã được sử dụng bởi một tài khoản khác.")
            user.email = normalized_email

    # 3. Cập nhật ảnh đại diện (avatar_url) nếu có
    if profile_data.avatar_url is not None:
        cleaned_avatar = profile_data.avatar_url.strip()
        user.avatar_url = cleaned_avatar if cleaned_avatar else None

    # 4. Cập nhật mô tả bản thân (bio) nếu có
    if profile_data.bio is not None:
        cleaned_bio = profile_data.bio.strip()
        user.bio = cleaned_bio if cleaned_bio else None

    # 5. Lưu thay đổi vào DB
    try:
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError:
        db.rollback()
        raise ConflictException(message="Email này đã được sử dụng bởi một tài khoản khác.")
    except Exception:
        db.rollback()
        raise


# Đổi mật khẩu người dùng: kiểm tra mật khẩu cũ, kiểm tra ràng buộc mật khẩu mới.
def change_user_password(
    db: Session,
    user_id: int,
    old_password: str,
    new_password: str,
) -> bool:
    user = get_user_by_id(db, user_id)

    # 1. Kiểm tra mật khẩu cũ có chính xác không
    if not verify_password(old_password, user.hashed_password):
        raise BadRequestException(message="Mật khẩu hiện tại không chính xác.")

    # 2. Kiểm tra mật khẩu mới không được trùng mật khẩu cũ
    if verify_password(new_password, user.hashed_password):
        raise BadRequestException(message="Mật khẩu mới không được trùng với mật khẩu hiện tại.")

    # 3. Kiểm tra độ mạnh mật khẩu mới (không cho lưu nếu mật khẩu yếu)
    strength_error = get_password_strength_error(new_password)
    if strength_error:
        raise BadRequestException(message=strength_error)

    # 4. Băm mật khẩu mới và cập nhật
    user.hashed_password = hash_password(new_password)
    try:
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise


def _is_valid_image_magic_bytes(content: bytes) -> bool:
    """Kiểm tra magic bytes thực tế để xác nhận file là ảnh hợp lệ (JPG/PNG/GIF/WEBP)."""
    if content.startswith(b"\xff\xd8\xff"):
        return True
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return True
    if content.startswith((b"GIF87a", b"GIF89a")):
        return True
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return True
    return False


def _remove_old_avatar_file(
    avatar_url: Optional[str], upload_dir: Path, owner_user_id: int
) -> None:
    """Xóa file ảnh đại diện cũ trên ổ đĩa nếu file thuộc đúng user và nằm trong thư mục upload cục bộ."""
    if not avatar_url or not avatar_url.startswith(AVATAR_URL_PREFIX):
        return
    old_filename = Path(avatar_url).name
    if not old_filename.startswith(f"user_{owner_user_id}_"):
        return
    old_path = upload_dir / old_filename
    if old_path.is_file():
        try:
            old_path.unlink()
        except OSError:
            pass


# Upload file ảnh đại diện cho người dùng và (tùy chọn) cập nhật kèm họ tên, bio.
def upload_user_avatar(
    db: Session,
    user_id: int,
    file: UploadFile,
    full_name: Optional[str] = None,
    bio: Optional[str] = None,
    upload_dir: Optional[Path] = None,
) -> User:
    user = get_user_by_id(db, user_id)

    if not file or not file.filename:
        raise BadRequestException(message="Vui lòng chọn file ảnh để tải lên.")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_AVATAR_EXTENSIONS:
        raise BadRequestException(
            message="Định dạng ảnh không hợp lệ. Chỉ chấp nhận JPG, JPEG, PNG, GIF hoặc WEBP."
        )

    if file.content_type and file.content_type.lower() not in ALLOWED_AVATAR_MIME_TYPES:
        raise BadRequestException(
            message="Loại file không hợp lệ. Chỉ chấp nhận file ảnh (image/jpeg, image/png, image/gif, image/webp)."
        )

    content = file.file.read(MAX_AVATAR_SIZE_BYTES + 1)
    if not content:
        raise BadRequestException(message="File ảnh tải lên bị rỗng.")

    if len(content) > MAX_AVATAR_SIZE_BYTES:
        raise BadRequestException(
            message="Kích thước ảnh đại diện không được vượt quá 5MB."
        )

    if not _is_valid_image_magic_bytes(content):
        raise BadRequestException(
            message="Nội dung file không phải là ảnh hợp lệ (JPG, PNG, GIF, WEBP)."
        )

    if full_name is not None:
        cleaned_name = full_name.strip()
        if not cleaned_name:
            raise BadRequestException(message="Họ và tên không được để trống.")
        if len(cleaned_name) > 100:
            raise BadRequestException(message="Họ và tên không được vượt quá 100 ký tự.")
        user.full_name = cleaned_name

    if bio is not None:
        cleaned_bio = bio.strip()
        if len(cleaned_bio) > 1000:
            raise BadRequestException(message="Mô tả bản thân không được vượt quá 1000 ký tự.")
        user.bio = cleaned_bio if cleaned_bio else None

    target_dir = upload_dir or AVATAR_UPLOAD_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    new_filename = f"user_{user_id}_{uuid.uuid4().hex}{ext}"
    target_path = target_dir / new_filename
    target_path.write_bytes(content)

    old_avatar_url = user.avatar_url
    user.avatar_url = f"{AVATAR_URL_PREFIX}{new_filename}"

    try:
        db.commit()
        db.refresh(user)
    except Exception:
        db.rollback()
        if target_path.is_file():
            target_path.unlink()
        raise

    _remove_old_avatar_file(old_avatar_url, target_dir, owner_user_id=user_id)
    return user


def search_active_users(db: Session, query: str = "", limit: int = 10) -> List[User]:
    """Tìm kiếm người dùng đang hoạt động theo email hoặc họ tên (phục vụ mời thành viên)."""
    safe_limit = max(1, min(limit, 20))
    q = db.query(User).filter(User.is_active.is_(True))
    kw = (query or "").strip()
    if kw:
        escaped = kw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        q = q.filter(
            or_(
                User.email.ilike(pattern, escape="\\"),
                User.full_name.ilike(pattern, escape="\\"),
            )
        )
    return q.order_by(User.full_name.asc()).limit(safe_limit).all()

