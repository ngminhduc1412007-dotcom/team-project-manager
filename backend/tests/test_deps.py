"""
Bộ kiểm thử các Dependency dùng chung trong `app/core/deps.py`:
- get_current_user (401/403)
- get_current_admin & require_system_roles (403)
- require_project_member, require_project_leader, require_project_editor, require_project_roles (403/404)
"""
from datetime import timedelta
import pytest
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.requests import Request

from app import models as _models  # noqa: F401
from app.core.deps import (
    get_current_admin,
    get_current_user,
    require_project_editor,
    require_project_leader,
    require_project_member,
    require_project_roles,
    require_system_roles,
)
from app.core.exceptions import (
    BadRequestException,
    ForbiddenException,
    NotFoundException,
    UnauthorizedException,
)
from app.core.security import create_access_token, hash_password
from app.db.session import Base
from app.models.project_members import ProjectMember
from app.models.projects import Project
from app.models.users import User
from app.schemas.project_members import ProjectMemberRole
from app.schemas.users import UserRole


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
def sample_env(db):
    owner = User(
        email="deps_owner@ptit.edu.vn",
        full_name="Owner",
        hashed_password=hash_password("123456"),
        role=UserRole.STUDENT,
        is_active=True,
    )
    member = User(
        email="deps_member@ptit.edu.vn",
        full_name="Member",
        hashed_password=hash_password("123456"),
        role=UserRole.STUDENT,
        is_active=True,
    )
    viewer = User(
        email="deps_viewer@ptit.edu.vn",
        full_name="Viewer",
        hashed_password=hash_password("123456"),
        role=UserRole.LECTURER,
        is_active=True,
    )
    stranger = User(
        email="deps_stranger@ptit.edu.vn",
        full_name="Stranger",
        hashed_password=hash_password("123456"),
        role=UserRole.STUDENT,
        is_active=True,
    )
    sys_admin = User(
        email="deps_admin@ptit.edu.vn",
        full_name="System Admin",
        hashed_password=hash_password("123456"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    inactive = User(
        email="deps_inactive@ptit.edu.vn",
        full_name="Inactive",
        hashed_password=hash_password("123456"),
        role=UserRole.STUDENT,
        is_active=False,
    )
    db.add_all([owner, member, viewer, stranger, sys_admin, inactive])
    db.commit()
    for u in (owner, member, viewer, stranger, sys_admin, inactive):
        db.refresh(u)

    project = Project(name="Deps Test Project", owner_id=owner.id)
    db.add(project)
    db.commit()
    db.refresh(project)

    db.add_all([
        ProjectMember(project_id=project.id, user_id=member.id, role=ProjectMemberRole.MEMBER),
        ProjectMember(project_id=project.id, user_id=viewer.id, role=ProjectMemberRole.VIEWER),
    ])
    db.commit()

    return {
        "owner": owner,
        "member": member,
        "viewer": viewer,
        "stranger": stranger,
        "admin": sys_admin,
        "inactive": inactive,
        "project": project,
    }


def _make_request(project_id=None) -> Request:
    path_params = {}
    if project_id is not None:
        path_params["project_id"] = str(project_id)
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": f"/api/projects/{project_id or ''}",
            "path_params": path_params,
            "headers": [],
            "query_string": b"",
            "client": ("127.0.0.1", 8000),
            "server": ("127.0.0.1", 8000),
        }
    )


# ─────────────────────── 1. Token & User Tests (401/403) ───────────────────

def test_get_current_user_missing_or_invalid_token_returns_401(db):
    """Thiếu token, token rỗng hoặc token sai -> 401 UnauthorizedException."""
    with pytest.raises(UnauthorizedException) as exc1:
        get_current_user(credentials=None, db=db)
    assert exc1.value.status_code == 401

    with pytest.raises(UnauthorizedException) as exc2:
        get_current_user(
            credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid.jwt.token"),
            db=db,
        )
    assert exc2.value.status_code == 401


def test_get_current_user_expired_token_returns_401(db, sample_env):
    """Token hết hạn -> 401 UnauthorizedException."""
    owner = sample_env["owner"]
    expired_token = create_access_token(
        data={"sub": str(owner.id), "email": owner.email},
        expires_minutes=-1,
    )
    with pytest.raises(UnauthorizedException) as exc:
        get_current_user(
            credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials=expired_token),
            db=db,
        )
    assert exc.value.status_code == 401
    assert "hết hạn" in exc.value.message


def test_get_current_user_inactive_returns_403(db, sample_env):
    """Tài khoản bị vô hiệu hóa -> 403 ForbiddenException."""
    inactive = sample_env["inactive"]
    token = create_access_token(data={"sub": str(inactive.id), "email": inactive.email})
    with pytest.raises(ForbiddenException) as exc:
        get_current_user(
            credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials=token),
            db=db,
        )
    assert exc.value.status_code == 403


def test_get_current_user_success(db, sample_env):
    """Token hợp lệ -> trả về đối tượng User đúng."""
    owner = sample_env["owner"]
    token = create_access_token(data={"sub": str(owner.id), "email": owner.email})
    user = get_current_user(
        credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials=token),
        db=db,
    )
    assert user.id == owner.id
    assert user.email == owner.email


# ─────────────────────── 2. System Role Tests (403) ────────────────────────

def test_get_current_admin_and_require_system_roles(sample_env):
    """Kiểm tra get_current_admin và require_system_roles."""
    assert get_current_admin(sample_env["admin"]).id == sample_env["admin"].id

    with pytest.raises(ForbiddenException) as exc:
        get_current_admin(sample_env["owner"])
    assert exc.value.status_code == 403

    lecturer_or_admin = require_system_roles(UserRole.LECTURER, UserRole.ADMIN)
    assert lecturer_or_admin(sample_env["viewer"]).id == sample_env["viewer"].id
    assert lecturer_or_admin(sample_env["admin"]).id == sample_env["admin"].id
    with pytest.raises(ForbiddenException):
        lecturer_or_admin(sample_env["member"])


# ─────────────────────── 3. Project Permission Tests (403/404) ─────────────

def test_require_project_member(db, sample_env):
    """Thành viên dự án và Admin hệ thống được phép; người ngoài -> 403; dự án không có -> 404."""
    proj = sample_env["project"]
    req = _make_request(proj.id)

    for key in ("owner", "member", "viewer", "admin"):
        res = require_project_member(request=req, current_user=sample_env[key], db=db)
        assert res.id == proj.id

    with pytest.raises(ForbiddenException) as exc_403:
        require_project_member(request=req, current_user=sample_env["stranger"], db=db)
    assert exc_403.value.status_code == 403

    with pytest.raises(NotFoundException) as exc_404:
        require_project_member(request=_make_request(999999), current_user=sample_env["owner"], db=db)
    assert exc_404.value.status_code == 404

    with pytest.raises(BadRequestException):
        require_project_member(request=_make_request(None), current_user=sample_env["owner"], db=db)


def test_require_project_leader(db, sample_env):
    """Chỉ chủ dự án (owner) hoặc Admin hệ thống được phép; member/viewer/stranger -> 403."""
    proj = sample_env["project"]
    req = _make_request(proj.id)

    assert require_project_leader(request=req, current_user=sample_env["owner"], db=db).id == proj.id
    assert require_project_leader(request=req, current_user=sample_env["admin"], db=db).id == proj.id

    for key in ("member", "viewer", "stranger"):
        with pytest.raises(ForbiddenException) as exc:
            require_project_leader(request=req, current_user=sample_env[key], db=db)
        assert exc.value.status_code == 403


def test_require_project_editor_and_custom_roles(db, sample_env):
    """require_project_editor cho phép owner/member/admin, chặn viewer và người ngoài."""
    proj = sample_env["project"]
    req = _make_request(proj.id)

    for key in ("owner", "member", "admin"):
        assert require_project_editor(request=req, current_user=sample_env[key], db=db).id == proj.id

    for key in ("viewer", "stranger"):
        with pytest.raises(ForbiddenException) as exc:
            require_project_editor(request=req, current_user=sample_env[key], db=db)
        assert exc.value.status_code == 403

    strict_owner_only = require_project_roles(ProjectMemberRole.OWNER, allow_system_admin=False)
    assert strict_owner_only(request=req, current_user=sample_env["owner"], db=db).id == proj.id
    with pytest.raises(ForbiddenException):
        strict_owner_only(request=req, current_user=sample_env["admin"], db=db)
