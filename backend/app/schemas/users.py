from datetime import datetime
import enum
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.core.security import get_password_strength_error


# Các vai trò người dùng trong hệ thống.
class UserRole(str, enum.Enum):
    STUDENT = "STUDENT"
    LECTURER = "LECTURER"
    ADMIN = "ADMIN"


# Schema cơ sở chứa các trường thông tin chung của người dùng.
class UserBase(BaseModel):
    email: EmailStr = Field(..., max_length=255, description="Email người dùng")
    full_name: str = Field(..., min_length=1, max_length=100, description="Họ và tên người dùng")
    role: UserRole = Field(default=UserRole.STUDENT, description="Vai trò (STUDENT, LECTURER, ADMIN)")
    avatar_url: Optional[str] = Field(default=None, max_length=500, description="Đường dẫn / URL ảnh đại diện")
    bio: Optional[str] = Field(default=None, max_length=1000, description="Mô tả bản thân / tiểu sử")


# Schema nhận dữ liệu khi tạo/đăng ký tài khoản người dùng mới.
class UserCreate(UserBase):
    password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="Mật khẩu chưa băm (tối thiểu 8 ký tự, gồm chữ hoa, chữ thường, số và ký tự đặc biệt)",
    )

    @field_validator("password", mode="before")
    @classmethod
    def validate_password(cls, v):
        err = get_password_strength_error(v, is_new_password=False)
        if err:
            raise ValueError(err)
        return v


# Schema cập nhật thông tin người dùng (tất cả các trường đều là tùy chọn).
class UserUpdate(BaseModel):
    email: Optional[EmailStr] = Field(default=None, max_length=255, description="Email mới")
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=100, description="Họ và tên mới")
    avatar_url: Optional[str] = Field(default=None, max_length=500, description="Đường dẫn / URL ảnh đại diện mới")
    bio: Optional[str] = Field(default=None, max_length=1000, description="Mô tả bản thân mới")
    role: Optional[UserRole] = Field(default=None, description="Vai trò mới")
    is_active: Optional[bool] = Field(default=None, description="Trạng thái kích hoạt tài khoản")
    password: Optional[str] = Field(default=None, min_length=8, max_length=100, description="Mật khẩu mới nếu muốn đổi")

    @field_validator("password", mode="before")
    @classmethod
    def validate_password(cls, v):
        if v is None:
            return None
        err = get_password_strength_error(v, is_new_password=False)
        if err:
            raise ValueError(err)
        return v


# Schema cập nhật thông tin cá nhân của người dùng đang đăng nhập.
class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=100, description="Họ và tên mới")
    email: Optional[EmailStr] = Field(default=None, max_length=255, description="Email mới")
    avatar_url: Optional[str] = Field(default=None, max_length=500, description="Đường dẫn / URL ảnh đại diện mới")
    bio: Optional[str] = Field(default=None, max_length=1000, description="Mô tả bản thân / tiểu sử mới")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v):
        if isinstance(v, str):
            cleaned = v.strip().lower()
            return cleaned if cleaned else None
        return v

    @field_validator("avatar_url", mode="before")
    @classmethod
    def validate_avatar_url(cls, v):
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("URL ảnh đại diện phải là chuỗi ký tự.")
        cleaned = v.strip()
        if not cleaned:
            return ""
        lower = cleaned.lower()
        if not (
            lower.startswith("http://")
            or lower.startswith("https://")
            or cleaned.startswith("/uploads/avatars/")
        ):
            raise ValueError(
                "URL ảnh đại diện chỉ chấp nhận giao thức http://, https:// hoặc đường dẫn /uploads/avatars/."
            )
        return cleaned


# Schema đổi mật khẩu tài khoản (yêu cầu mật khẩu cũ và mật khẩu mới đủ mạnh).
class ChangePasswordRequest(BaseModel):
    old_password: str = Field(..., min_length=1, description="Mật khẩu hiện tại cần xác thực")
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="Mật khẩu mới (tối thiểu 8 ký tự, gồm chữ hoa, chữ thường, số và ký tự đặc biệt)",
    )
    confirm_password: Optional[str] = Field(default=None, description="Xác nhận mật khẩu mới (tùy chọn)")

    @field_validator("old_password", mode="before")
    @classmethod
    def validate_old_password(cls, v):
        if v is None or not isinstance(v, str) or not v.strip():
            raise ValueError("Mật khẩu hiện tại không được để trống.")
        return v

    @field_validator("new_password", mode="before")
    @classmethod
    def validate_new_password(cls, v):
        strength_error = get_password_strength_error(v)
        if strength_error:
            raise ValueError(strength_error)
        return v

    @model_validator(mode="after")
    def validate_passwords_match(self) -> "ChangePasswordRequest":
        if self.new_password == self.old_password:
            raise ValueError("Mật khẩu mới không được trùng với mật khẩu hiện tại.")
        if self.confirm_password is not None and self.confirm_password != self.new_password:
            raise ValueError("Xác nhận mật khẩu mới không khớp.")
        return self


# Schema trả về thông tin người dùng an toàn ra API (không chứa mật khẩu).
class UserResponse(UserBase):
    id: int = Field(..., description="ID định danh duy nhất của người dùng")
    is_active: bool = Field(default=True, description="Trạng thái tài khoản đang hoạt động hay bị khóa")
    created_at: datetime = Field(..., description="Thời gian tạo tài khoản")
    updated_at: datetime = Field(..., description="Thời gian cập nhật tài khoản gần nhất")

    model_config = ConfigDict(from_attributes=True)


# Schema đầy đủ khi lấy dữ liệu người dùng từ Database (bao gồm chuỗi mật khẩu đã hash).
class UserInDB(UserResponse):
    hashed_password: str = Field(..., description="Chuỗi băm mật khẩu bảo mật trong DB")

    model_config = ConfigDict(from_attributes=True)
