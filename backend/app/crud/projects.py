from typing import List, Optional, Tuple, Union

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import (
    BadRequestException,
    ForbiddenException,
    NotFoundException,
    UnauthorizedException,
)
from app.crud.project_members import get_user_project_role
from app.models.project_members import ProjectMember
from app.models.projects import Project
from app.models.users import User
from app.schemas.projects import ProjectCreate, ProjectStatus, ProjectUpdate
from app.schemas.users import UserRole

# Các trường hợp lệ cho phép sắp xếp danh sách dự án
SORT_FIELDS = {
    "id": Project.id,
    "name": Project.name,
    "start_date": Project.start_date,
    "deadline": Project.deadline,
    "status": Project.status,
    "created_at": Project.created_at,
    "updated_at": Project.updated_at,
}


# ─────────────────────────── helpers ────────────────────────────

def _get_project_or_404(db: Session, project_id: int) -> Project:
    """Tìm dự án theo id; ném 404 rõ ràng nếu không có."""
    project = (
        db.query(Project)
        .options(joinedload(Project.owner), joinedload(Project.members))
        .filter(Project.id == project_id)
        .first()
    )
    if not project:
        raise NotFoundException(
            message=f"Không tìm thấy dự án với id={project_id}."
        )
    return project


def _is_owner_or_admin(db: Session, project: Project, user: User) -> bool:
    """Kiểm tra người dùng có phải chủ dự án (owner) hoặc quản trị viên (admin) không."""
    # 1. Admin hệ thống (role == 'ADMIN')
    if getattr(user, "role", None) in (UserRole.ADMIN, "ADMIN"):
        return True

    # 2. Chủ sở hữu dự án (owner_id)
    if project.owner_id == user.id:
        return True

    # 3. Vai trò trong dự án (owner hoặc admin trong bảng project_members)
    role = get_user_project_role(db=db, project_id=project.id, user_id=user.id)
    if role in ("owner", "admin"):
        return True

    return False


def _require_owner_or_admin(
    db: Session,
    project: Project,
    user: User,
    action_description: str = "thực hiện thao tác này",
) -> None:
    """Kiểm tra quyền owner hoặc admin; ném 403 nếu không đủ quyền."""
    if not _is_owner_or_admin(db=db, project=project, user=user):
        raise ForbiddenException(
            message=f"Chỉ chủ dự án (owner) và quản trị viên (admin) mới có quyền {action_description}."
        )


def _require_owner(project: Project, current_user_id: int) -> None:
    """Kiểm tra người dùng hiện tại có phải chủ dự án không; ném 403 nếu không."""
    if project.owner_id != current_user_id:
        raise ForbiddenException(
            message="Chỉ chủ dự án mới có quyền thực hiện thao tác này."
        )


# ─────────────────────────── CRUD ───────────────────────────────

def create_project(db: Session, data: ProjectCreate, owner_id: int) -> Project:
    """Tạo dự án mới; người dùng hiện tại trở thành chủ sở hữu."""
    status_val = data.status.value if hasattr(data.status, "value") else str(data.status)
    project = Project(
        name=data.name,
        description=data.description,
        start_date=data.start_date,
        deadline=data.deadline,
        status=status_val,
        owner_id=owner_id,
    )
    try:
        db.add(project)
        db.commit()
        db.refresh(project)
    except Exception:
        db.rollback()
        raise

    # Tải lại kèm quan hệ để schema serialize đúng
    return _get_project_or_404(db, project.id)


def get_project_by_id(db: Session, project_id: int) -> Project:
    """Lấy chi tiết một dự án, bao gồm owner và members."""
    return _get_project_or_404(db, project_id)


def get_projects(
    db: Session,
    page: int = 1,
    page_size: int = 10,
    owner_id: Optional[int] = None,
    member_id: Optional[int] = None,
    name: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
) -> Tuple[List[Project], int]:
    """
    Lấy danh sách dự án có hỗ trợ tìm kiếm theo tên, phân trang và sắp xếp.
    - owner_id: lọc theo chủ dự án (tuỳ chọn).
    - name / search: tìm kiếm theo tên dự án (chứa từ khoá, không phân biệt hoa thường).
    - sort_by: trường sắp xếp (id, name, created_at, updated_at, deadline).
    - sort_order: thứ tự sắp xếp (asc hoặc desc).
    Trả về (danh_sách, tổng_số_bản_ghi).
    """
    if page < 1:
        page = 1
    if page_size < 1:
        page = 10

    query = db.query(Project).options(
        joinedload(Project.owner), joinedload(Project.members)
    )
    if owner_id is not None:
        query = query.filter(Project.owner_id == owner_id)
    if member_id is not None:
        project_ids = db.query(ProjectMember.project_id).filter(
            ProjectMember.user_id == member_id
        )
        query = query.filter(
            or_(Project.owner_id == member_id, Project.id.in_(project_ids))
        )

    # Lọc tìm kiếm theo tên dự án (hỗ trợ cả param name lẫn search)
    search_keyword = (name or search)
    if search_keyword and search_keyword.strip():
        kw = search_keyword.strip()
        query = query.filter(Project.name.ilike(f"%{kw}%"))

    # Kiểm tra trường sắp xếp hợp lệ
    sort_by_lower = (sort_by or "created_at").strip().lower()
    if sort_by_lower not in SORT_FIELDS:
        valid_cols = ", ".join(SORT_FIELDS.keys())
        raise BadRequestException(
            message=f"Trường sắp xếp '{sort_by}' không hợp lệ. Các trường hợp lệ: {valid_cols}."
        )

    # Kiểm tra thứ tự sắp xếp hợp lệ (asc hoặc desc)
    sort_order_lower = (sort_order or "desc").strip().lower()
    if sort_order_lower not in ("asc", "desc"):
        raise BadRequestException(
            message="Thứ tự sắp xếp chỉ chấp nhận 'asc' hoặc 'desc'."
        )

    sort_col = SORT_FIELDS[sort_by_lower]
    order_clause = sort_col.asc() if sort_order_lower == "asc" else sort_col.desc()

    total = query.count()
    items = (
        query.order_by(order_clause, Project.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def update_project(
    db: Session,
    project_id: int,
    data: ProjectUpdate,
    current_user_id: Optional[int] = None,
    current_user: Optional[User] = None,
) -> Project:
    """
    Cập nhật thông tin dự án.
    - Status chỉ cho phép chủ dự án (owner) và admin chỉnh sửa.
    - Cập nhật thông tin dự án cho phép chủ dự án (owner) và admin.
    - Ném 404 nếu không tìm thấy dự án.
    - Ném 403 nếu không có quyền.
    """
    project = _get_project_or_404(db, project_id)

    user = current_user
    if user is None and current_user_id is not None:
        user = db.query(User).filter(User.id == current_user_id).first()

    if user is None:
        raise UnauthorizedException(message="Không tìm thấy người dùng thực hiện thao tác.")

    update_data = data.model_dump(exclude_unset=True)

    # Nếu có cập nhật trạng thái (status): chỉ owner dự án và admin được phép
    if "status" in update_data:
        _require_owner_or_admin(
            db=db,
            project=project,
            user=user,
            action_description="chỉnh sửa trạng thái dự án",
        )
        val = update_data["status"]
        update_data["status"] = val.value if hasattr(val, "value") else str(val)

    # Quyền chung để chỉnh sửa dự án: chỉ owner hoặc admin
    _require_owner_or_admin(
        db=db,
        project=project,
        user=user,
        action_description="chỉnh sửa dự án",
    )

    for field, value in update_data.items():
        setattr(project, field, value)

    try:
        db.commit()
        db.refresh(project)
    except Exception:
        db.rollback()
        raise

    return _get_project_or_404(db, project_id)


def update_project_status(
    db: Session,
    project_id: int,
    new_status: Union[ProjectStatus, str],
    current_user: User,
) -> Project:
    """
    Cập nhật riêng trạng thái dự án (chỉ cho phép chủ dự án và admin).
    """
    project = _get_project_or_404(db, project_id)

    _require_owner_or_admin(
        db=db,
        project=project,
        user=current_user,
        action_description="chỉnh sửa trạng thái dự án",
    )

    status_val = new_status.value if hasattr(new_status, "value") else str(new_status)
    project.status = status_val

    try:
        db.commit()
        db.refresh(project)
    except Exception:
        db.rollback()
        raise

    return _get_project_or_404(db, project_id)


def delete_project(
    db: Session,
    project_id: int,
    current_user_id: Optional[int] = None,
    current_user: Optional[User] = None,
) -> None:
    """
    Xoá dự án.
    - Ném 404 nếu không tìm thấy dự án.
    - Ném 403 nếu người dùng không phải chủ dự án hoặc admin.
    """
    project = _get_project_or_404(db, project_id)

    user = current_user
    if user is None and current_user_id is not None:
        user = db.query(User).filter(User.id == current_user_id).first()

    if user is None:
        raise UnauthorizedException(message="Không tìm thấy người dùng thực hiện thao tác.")

    _require_owner_or_admin(
        db=db,
        project=project,
        user=user,
        action_description="xoá dự án",
    )

    try:
        db.delete(project)
        db.commit()
    except Exception:
        db.rollback()
        raise

