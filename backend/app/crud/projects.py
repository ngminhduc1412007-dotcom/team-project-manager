from typing import List, Optional, Tuple, Union

from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import (
    BadRequestException,
    ForbiddenException,
    NotFoundException,
    UnauthorizedException,
)
from app.crud.project_members import get_user_project_role, is_user_in_project
from app.models.project_members import ProjectMember
from app.models.projects import Project
from app.models.tasks import Task, TaskStatus
from app.models.users import User
from app.schemas.project_members import ProjectMemberRole
from app.schemas.projects import (
    ProjectCreate,
    ProjectStatus,
    ProjectUpdate,
    _normalize_project_status,
    _to_naive_datetime,
)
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
    """Kiểm tra người dùng có phải chủ dự án (owner) hoặc quản trị viên hệ thống (ADMIN) không."""
    # 1. Admin hệ thống (role == 'ADMIN')
    if getattr(user, "role", None) in (UserRole.ADMIN, "ADMIN", "admin"):
        return True

    # 2. Chủ sở hữu dự án (owner_id)
    if project.owner_id == user.id:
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
    """Tạo dự án mới; người dùng hiện tại trở thành chủ sở hữu và được thêm vào project_members."""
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
        db.flush()
        db.add(
            ProjectMember(
                project_id=project.id,
                user_id=owner_id,
                role=ProjectMemberRole.OWNER,
            )
        )
        db.commit()
        db.refresh(project)
    except Exception:
        db.rollback()
        raise

    # Tải lại kèm quan hệ để schema serialize đúng
    return _get_project_or_404(db, project.id)


def _require_project_view_permission(
    db: Session,
    project: Project,
    current_user: Optional[Union[User, int]] = None,
) -> None:
    """Kiểm tra quyền xem chi tiết dự án: chỉ thành viên thuộc dự án hoặc Admin hệ thống mới được xem."""
    if current_user is None:
        return
    if isinstance(current_user, User):
        user = current_user
    else:
        user = db.query(User).filter(User.id == current_user).first()
    if not user:
        raise ForbiddenException(message="Không xác định được danh tính người dùng.")

    if getattr(user, "role", None) in (UserRole.ADMIN, "ADMIN", "admin"):
        return

    if project.owner_id == user.id or is_user_in_project(
        db=db, project_id=project.id, user_id=user.id
    ):
        return

    raise ForbiddenException(
        message="Bạn không thuộc dự án này, không có quyền xem chi tiết dự án."
    )


def get_project_by_id(
    db: Session,
    project_id: int,
    current_user: Optional[Union[User, int]] = None,
) -> Project:
    """Lấy chi tiết một dự án, bao gồm owner và members (chặn người ngoài dự án -> 403)."""
    project = _get_project_or_404(db, project_id)
    _require_project_view_permission(db=db, project=project, current_user=current_user)
    return project


def _attach_task_counts(db: Session, projects: List[Project]) -> None:
    """Gắn thống kê total_tasks và done_tasks cho danh sách dự án bằng 1 truy vấn nhóm."""
    if not projects:
        return
    project_ids = [p.id for p in projects]
    rows = (
        db.query(
            Task.project_id,
            func.count(Task.id).label("total"),
            func.sum(case((Task.status == TaskStatus.DONE, 1), else_=0)).label("done"),
        )
        .filter(Task.project_id.in_(project_ids))
        .group_by(Task.project_id)
        .all()
    )
    stats_map = {r.project_id: (int(r.total or 0), int(r.done or 0)) for r in rows}
    for p in projects:
        total_t, done_t = stats_map.get(p.id, (0, 0))
        setattr(p, "total_tasks", total_t)
        setattr(p, "done_tasks", done_t)


def get_projects(
    db: Session,
    page: int = 1,
    page_size: int = 10,
    owner_id: Optional[int] = None,
    name: Optional[str] = None,
    search: Optional[str] = None,
    project_status: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    current_user: Optional[User] = None,
    my: bool = False,
) -> Tuple[List[Project], int]:
    """
    Lấy danh sách dự án có hỗ trợ tìm kiếm theo tên, lọc trạng thái, phân quyền xem, phân trang và sắp xếp.
    """
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 10

    query = db.query(Project).options(
        joinedload(Project.owner), joinedload(Project.members)
    )

    is_system_admin = current_user is not None and getattr(current_user, "role", None) in (
        UserRole.ADMIN,
        "ADMIN",
        "admin",
    )

    # Bảo vệ IDOR: user thường chỉ được xem các dự án mà mình là owner hoặc thành viên
    if current_user is not None and (not is_system_admin or my):
        member_project_ids = (
            db.query(ProjectMember.project_id)
            .filter(ProjectMember.user_id == current_user.id)
            .subquery()
        )
        query = query.filter(
            or_(
                Project.owner_id == current_user.id,
                Project.id.in_(member_project_ids),
            )
        )

    if owner_id is not None and not my:
        query = query.filter(Project.owner_id == owner_id)

    # Lọc theo trạng thái dự án (planning, in_progress, completed)
    if project_status and project_status.strip():
        try:
            normalized = _normalize_project_status(project_status, default_on_empty=False)
        except ValueError as exc:
            raise BadRequestException(message=str(exc))
        if normalized is not None:
            status_val = normalized.value if hasattr(normalized, "value") else str(normalized)
            query = query.filter(Project.status == status_val)

    # Lọc tìm kiếm theo tên dự án (hỗ trợ cả param name lẫn search, escape ký tự wildcard LIKE)
    search_keyword = (name or search)
    if search_keyword and search_keyword.strip():
        kw = (
            search_keyword.strip()
            .replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )
        query = query.filter(Project.name.ilike(f"%{kw}%", escape="\\"))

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
    _attach_task_counts(db, items)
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
        if val is None:
            raise BadRequestException(message="Trạng thái dự án không được để trống.")
        update_data["status"] = val.value if hasattr(val, "value") else str(val)

    # Quyền chung để chỉnh sửa dự án: chỉ owner hoặc admin
    _require_owner_or_admin(
        db=db,
        project=project,
        user=user,
        action_description="chỉnh sửa dự án",
    )

    # Kiểm tra tính hợp lệ của ngày bắt đầu và hạn chót khi kết hợp với dữ liệu hiện tại trong DB
    if "start_date" in update_data or "deadline" in update_data:
        effective_start = update_data.get("start_date", project.start_date)
        effective_deadline = update_data.get("deadline", project.deadline)
        if effective_start is not None and effective_deadline is not None:
            start_naive = _to_naive_datetime(effective_start)
            deadline_naive = _to_naive_datetime(effective_deadline)
            if deadline_naive < start_naive:
                raise BadRequestException(
                    message="Hạn chót (deadline) phải lớn hơn hoặc bằng ngày bắt đầu (start_date).",
                    errors=[
                        {
                            "field": "deadline",
                            "message": "Hạn chót (deadline) phải lớn hơn hoặc bằng ngày bắt đầu (start_date).",
                            "type": "value_error",
                        }
                    ],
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

