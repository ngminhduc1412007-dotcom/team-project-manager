"""
Kiểm thử chức năng quản lý thành viên dự án:
- API Xóa thành viên khỏi dự án
- API Đổi vai trò thành viên: chỉ có thể đổi thành owner, member, viewer;
  admin là quyền của admin hệ thống có thể truy cập tất cả
- Chặn không cho xóa chủ dự án
- Chặn không cho đổi vai trò thành 'admin'
- Chuyển giao vai trò 'owner' cho thành viên khác
- Quyền truy cập của Admin hệ thống và Chủ dự án
"""
import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.exceptions import BadRequestException, ForbiddenException, NotFoundException
from app.core.security import hash_password
from app.crud.project_members import (
    add_project_member_by_email,
    get_project_members,
    remove_project_member,
    update_project_member_role,
)
from app.crud.projects import get_project_by_id
from app.crud.tasks import create_task_service
from app.db.session import Base
from app.models.project_members import ProjectMember
from app.models.projects import Project
from app.models.tasks import Task
from app.models.users import User
from app.schemas.project_members import ProjectMemberRole
from app.schemas.tasks import TaskCreate
from app.schemas.users import UserRole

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
def sample_data(db):
    owner = User(email="owner@test.com", full_name="Owner User", hashed_password=hash_password("123"), role=UserRole.STUDENT, is_active=True)
    member = User(email="member@test.com", full_name="Member User", hashed_password=hash_password("123"), role=UserRole.STUDENT, is_active=True)
    stranger = User(email="stranger@test.com", full_name="Stranger User", hashed_password=hash_password("123"), role=UserRole.STUDENT, is_active=True)
    sys_admin = User(email="sysadmin@test.com", full_name="System Admin", hashed_password=hash_password("123"), role=UserRole.ADMIN, is_active=True)
    db.add_all([owner, member, stranger, sys_admin])
    db.commit()

    project = Project(name="Project Test", description="Testing members", owner_id=owner.id)
    db.add(project)
    db.commit()

    pm = ProjectMember(project_id=project.id, user_id=member.id, role=ProjectMemberRole.MEMBER)
    db.add(pm)
    db.commit()

    return {
        "project": project,
        "owner": owner,
        "member": member,
        "stranger": stranger,
        "sys_admin": sys_admin,
        "pm": pm,
    }


def test_update_member_role_to_viewer(db, sample_data):
    """Đổi vai trò thành viên thành viewer thành công."""
    project = sample_data["project"]
    owner = sample_data["owner"]
    member = sample_data["member"]

    updated = update_project_member_role(
        db=db,
        project_id=project.id,
        user_id=member.id,
        role=ProjectMemberRole.VIEWER,
        current_user=owner,
    )
    assert updated.role == ProjectMemberRole.VIEWER


def test_cannot_update_member_role_to_admin(db, sample_data):
    """Chặn không cho đổi vai trò thành viên thành 'admin' (vì admin là quyền của admin hệ thống)."""
    project = sample_data["project"]
    owner = sample_data["owner"]
    member = sample_data["member"]

    with pytest.raises(BadRequestException) as exc_info:
        update_project_member_role(
            db=db,
            project_id=project.id,
            user_id=member.id,
            role="admin",
            current_user=owner,
        )
    assert "quản trị viên hệ thống" in str(exc_info.value.message) or "admin" in str(exc_info.value.message)


def test_transfer_ownership_to_member(db, sample_data):
    """Đổi vai trò thành viên thành owner (chuyển giao quyền chủ dự án)."""
    project = sample_data["project"]
    owner = sample_data["owner"]
    member = sample_data["member"]

    updated = update_project_member_role(
        db=db,
        project_id=project.id,
        user_id=member.id,
        role=ProjectMemberRole.OWNER,
        current_user=owner,
    )
    assert updated.role == ProjectMemberRole.OWNER

    # Dự án có chủ sở hữu mới là member
    db.refresh(project)
    assert project.owner_id == member.id

    # Chủ dự án cũ được chuyển thành member
    old_owner_pm = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == owner.id)
        .first()
    )
    assert old_owner_pm is not None
    assert old_owner_pm.role == ProjectMemberRole.MEMBER


def test_cannot_demote_owner_without_transfer(db, sample_data):
    """Không thể tự hạ vai trò của chủ dự án thành member/viewer mà không chuyển giao owner."""
    project = sample_data["project"]
    owner = sample_data["owner"]

    with pytest.raises(BadRequestException) as exc_info:
        update_project_member_role(
            db=db,
            project_id=project.id,
            user_id=owner.id,
            role=ProjectMemberRole.MEMBER,
            current_user=owner,
        )
    assert "chủ sở hữu" in str(exc_info.value.message)


def test_system_admin_can_update_member_role(db, sample_data):
    """Admin hệ thống có quyền truy cập tất cả và đổi vai trò thành viên của bất kỳ dự án nào."""
    project = sample_data["project"]
    sys_admin = sample_data["sys_admin"]
    member = sample_data["member"]

    updated = update_project_member_role(
        db=db,
        project_id=project.id,
        user_id=member.id,
        role="viewer",
        current_user=sys_admin,
    )
    assert updated.role == ProjectMemberRole.VIEWER


def test_system_admin_can_remove_member(db, sample_data):
    """Admin hệ thống có quyền xóa thành viên trong dự án."""
    project = sample_data["project"]
    sys_admin = sample_data["sys_admin"]
    member = sample_data["member"]

    result = remove_project_member(
        db=db,
        project_id=project.id,
        user_id=member.id,
        current_user=sys_admin,
    )
    assert result["project_id"] == project.id
    assert result["user_id"] == member.id


def test_cannot_remove_project_owner_even_by_admin(db, sample_data):
    """Không cho phép xóa chủ dự án (kể cả admin hệ thống thực hiện cũng bị chặn)."""
    project = sample_data["project"]
    owner = sample_data["owner"]
    sys_admin = sample_data["sys_admin"]

    # 1. Chủ dự án tự xóa mình -> Bị chặn
    with pytest.raises(BadRequestException) as exc_info1:
        remove_project_member(
            db=db,
            project_id=project.id,
            user_id=owner.id,
            current_user=owner,
        )
    assert "Không thể xóa chủ sở hữu" in str(exc_info1.value.message)

    # 2. Admin hệ thống cố xóa chủ dự án -> Cũng bị chặn
    with pytest.raises(BadRequestException) as exc_info2:
        remove_project_member(
            db=db,
            project_id=project.id,
            user_id=owner.id,
            current_user=sys_admin,
        )
    assert "Không thể xóa chủ sở hữu" in str(exc_info2.value.message)


def test_stranger_cannot_remove_or_update(db, sample_data):
    """Người ngoài không phải chủ dự án và không phải Admin hệ thống -> 403 Forbidden."""
    project = sample_data["project"]
    stranger = sample_data["stranger"]
    member = sample_data["member"]

    with pytest.raises(ForbiddenException):
        remove_project_member(
            db=db,
            project_id=project.id,
            user_id=member.id,
            current_user=stranger,
        )

    with pytest.raises(ForbiddenException):
        update_project_member_role(
            db=db,
            project_id=project.id,
            user_id=member.id,
            role="viewer",
            current_user=stranger,
        )


def test_remove_member_success_and_unbind_tasks(db, sample_data):
    """Xóa thành viên thành công: gỡ gán task tự động."""
    project = sample_data["project"]
    owner = sample_data["owner"]
    member = sample_data["member"]

    task = Task(title="Task kiểm thử", project_id=project.id, assignee_id=member.id)
    db.add(task)
    db.commit()

    result = remove_project_member(
        db=db,
        project_id=project.id,
        user_id=member.id,
        current_user=owner,
    )
    assert result["user_id"] == member.id

    # Thành viên không còn trong danh sách
    members = get_project_members(db, project.id)
    assert not any(m.user_id == member.id for m in members)

    # Task được gỡ gán (assignee_id = None)
    db.refresh(task)
    assert task.assignee_id is None


def test_stranger_cannot_view_project_detail_or_members(db, sample_data):
    """
    1. Xem chi tiết dự án (GET /api/projects/{id}): Stranger bị chặn (403), thành viên & Admin HT xem được.
    2. Xem danh sách thành viên (GET /api/projects/{id}/members): Stranger bị chặn (403), thành viên & Admin HT xem được.
    """
    project = sample_data["project"]
    owner = sample_data["owner"]
    member = sample_data["member"]
    sys_admin = sample_data["sys_admin"]
    stranger = sample_data["stranger"]

    # Người ngoài (Stranger) xem chi tiết dự án -> 403 Forbidden
    with pytest.raises(ForbiddenException) as exc_proj:
        get_project_by_id(db=db, project_id=project.id, current_user=stranger)
    assert exc_proj.value.status_code == 403
    assert "không thuộc dự án" in exc_proj.value.message

    # Người ngoài (Stranger) xem danh sách thành viên -> 403 Forbidden
    with pytest.raises(ForbiddenException) as exc_mem:
        get_project_members(db=db, project_id=project.id, current_user=stranger)
    assert exc_mem.value.status_code == 403
    assert "không thuộc dự án" in exc_mem.value.message

    # Owner, Member, System Admin đều xem được bình thường
    for allowed_user in (owner, member, sys_admin):
        p = get_project_by_id(db=db, project_id=project.id, current_user=allowed_user)
        assert p.id == project.id
        m_list = get_project_members(db=db, project_id=project.id, current_user=allowed_user)
        assert len(m_list) >= 1


def test_viewer_and_stranger_cannot_create_task(db, sample_data):
    """
    3. Tạo công việc (POST /api/tasks):
       - Viewer chỉ có quyền xem, không được tạo task mới -> 403 Forbidden.
       - Stranger không thuộc dự án -> 403 Forbidden.
       - Owner, Member, System Admin -> tạo task thành công.
    """
    project = sample_data["project"]
    owner = sample_data["owner"]
    member = sample_data["member"]
    sys_admin = sample_data["sys_admin"]
    stranger = sample_data["stranger"]

    # Tạo thêm 1 user có vai trò Viewer trong dự án
    viewer_user = User(
        email="viewer_task_test@ptit.edu.vn",
        full_name="Viewer User",
        hashed_password=hash_password("123456"),
        role=UserRole.STUDENT,
        is_active=True,
    )
    db.add(viewer_user)
    db.commit()
    db.refresh(viewer_user)
    db.add(ProjectMember(project_id=project.id, user_id=viewer_user.id, role=ProjectMemberRole.VIEWER))
    db.commit()

    # Viewer vẫn xem được chi tiết dự án & danh sách thành viên
    assert get_project_by_id(db=db, project_id=project.id, current_user=viewer_user).id == project.id
    assert len(get_project_members(db=db, project_id=project.id, current_user=viewer_user)) >= 2

    # Nhưng Viewer cố tạo task -> 403 Forbidden
    with pytest.raises(ForbiddenException) as exc_viewer:
        create_task_service(
            db=db,
            data=TaskCreate(title="Task do Viewer tạo", project_id=project.id),
            current_user_id=viewer_user.id,
        )
    assert exc_viewer.value.status_code == 403
    assert "Viewer" in exc_viewer.value.message

    # Stranger cố tạo task -> 403 Forbidden
    with pytest.raises(ForbiddenException) as exc_stranger:
        create_task_service(
            db=db,
            data=TaskCreate(title="Task do Stranger tạo", project_id=project.id),
            current_user_id=stranger.id,
        )
    assert exc_stranger.value.status_code == 403

    # Owner, Member, System Admin tạo task thành công
    for creator in (owner, member, sys_admin):
        created = create_task_service(
            db=db,
            data=TaskCreate(title=f"Task hợp lệ của {creator.email}", project_id=project.id),
            current_user_id=creator.id,
        )
        assert created.project_id == project.id


def test_regular_member_can_view_only_cannot_add_or_remove(db, sample_data):
    """
    Chỉ chủ dự án được thêm/xóa thành viên; thành viên thường (member/viewer) chỉ được xem,
    trả 403 Forbidden khi cố thêm hoặc xóa thành viên.
    """
    project = sample_data["project"]
    owner = sample_data["owner"]
    member = sample_data["member"]
    stranger = sample_data["stranger"]

    # Tạo thêm 1 user mới để test thêm thành viên
    extra_user = User(
        email="extra_member@ptit.edu.vn",
        full_name="Extra User",
        hashed_password=hash_password("123456"),
        role=UserRole.STUDENT,
        is_active=True,
    )
    db.add(extra_user)
    db.commit()
    db.refresh(extra_user)

    # 1. Thành viên thường được phép xem danh sách thành viên
    members_seen_by_member = get_project_members(db=db, project_id=project.id, current_user=member)
    assert len(members_seen_by_member) >= 1

    # 2. Thành viên thường cố thêm thành viên -> 403 Forbidden
    with pytest.raises(ForbiddenException) as exc_add:
        add_project_member_by_email(
            db=db,
            project_id=project.id,
            email=extra_user.email,
            role="member",
            current_user_id=member.id,
        )
    assert exc_add.value.status_code == 403

    # 3. Thành viên thường cố xóa thành viên -> 403 Forbidden
    with pytest.raises(ForbiddenException) as exc_remove:
        remove_project_member(
            db=db,
            project_id=project.id,
            user_id=member.id,
            current_user=member,
        )
    assert exc_remove.value.status_code == 403

    # 4. Chủ dự án thêm thành viên thành công -> xóa thành viên thành công
    added = add_project_member_by_email(
        db=db,
        project_id=project.id,
        email=extra_user.email,
        role="member",
        current_user_id=owner.id,
    )
    assert added.user_id == extra_user.id

    removed = remove_project_member(
        db=db,
        project_id=project.id,
        user_id=extra_user.id,
        current_user=owner,
    )
    assert removed["user_id"] == extra_user.id
