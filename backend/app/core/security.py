from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import bcrypt
import jwt

from app.core.config import settings

SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_DAYS = settings.REFRESH_TOKEN_EXPIRE_DAYS


# Kiểm tra độ mạnh của mật khẩu; trả về thông báo lỗi nếu mật khẩu yếu, None nếu đạt chuẩn.
def get_password_strength_error(password: object, is_new_password: bool = True) -> Optional[str]:
    label = "Mật khẩu mới" if is_new_password else "Mật khẩu"
    if not isinstance(password, str) or not password.strip():
        return f"{label} không được để trống hoặc chỉ chứa khoảng trắng."
    if len(password) > 100 or len(password.encode("utf-8")) > 72:
        return f"{label} không được vượt quá 72 byte."

    is_strong = (
        len(password) >= 8
        and any(c.isupper() for c in password)
        and any(c.islower() for c in password)
        and any(c.isdigit() for c in password)
        and any(not c.isalnum() and not c.isspace() for c in password)
    )
    if not is_strong:
        if is_new_password:
            return "Mật khẩu mới quá yếu vui lòng chọn mật khẩu mạnh hơn!"
        return "Mật khẩu quá yếu vui lòng chọn mật khẩu mạnh hơn! (Tối thiểu 8 ký tự, gồm chữ hoa, chữ thường, chữ số và ký tự đặc biệt)"
    return None


# Băm mật khẩu bằng bcrypt trước khi lưu vào cơ sở dữ liệu.
def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed_password = bcrypt.hashpw(password.encode(), salt)
    return hashed_password.decode()


# So sánh mật khẩu người dùng nhập với chuỗi bcrypt đã lưu.
def verify_password(plain_password: str, hash_password: str) -> bool:
    if not plain_password or not hash_password:
        return False
    try:
        password = plain_password.encode("utf-8")
        hashed_password = hash_password.encode("utf-8")
        return bcrypt.checkpw(password, hashed_password)
    except ValueError:
        # Chống lỗi 500 "Invalid salt" nếu chuỗi hash trong DB không hợp lệ hoặc mật khẩu > 72 bytes
        return False


# Tạo JWT access token có thời điểm hết hạn và thông tin định danh.
def create_access_token(data: dict, expires_minutes: Optional[int] = None) -> str:
    to_encode = data.copy()
    expire_duration = expires_minutes if expires_minutes is not None else ACCESS_TOKEN_EXPIRE_MINUTES
    expire = datetime.now(timezone.utc) + timedelta(minutes=expire_duration)
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# Tạo JWT refresh token có thời hạn dài hơn dùng để cấp lại access token.
def create_refresh_token(data: dict, expires_days: Optional[int] = None) -> str:
    to_encode = data.copy()
    expire_duration = expires_days if expires_days is not None else REFRESH_TOKEN_EXPIRE_DAYS
    expire = datetime.now(timezone.utc) + timedelta(days=expire_duration)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# Hàm dùng chung giải mã chuỗi JWT; chuyển lỗi thư viện thành ValueError.
def _decode_jwt(token: str) -> Dict[str, Any]:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise ValueError("The token has expired")
    except jwt.InvalidTokenError:
        raise ValueError("Invalid token")


# Giải mã access token và đảm bảo đúng loại token.
def decode_access_token(token: str) -> Dict[str, Any]:
    payload = _decode_jwt(token)
    if payload.get("type") != "access":
        raise ValueError("Invalid access token")
    return payload


# Giải mã refresh token và xác thực đúng loại refresh token.
def decode_refresh_token(token: str) -> Dict[str, Any]:
    payload = _decode_jwt(token)
    if payload.get("type") != "refresh":
        raise ValueError("Invalid refresh token")
    return payload
