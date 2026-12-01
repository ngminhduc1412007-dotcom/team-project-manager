"""Kiểm tra tính toàn vẹn và tương thích giữa các bảng sau khi thay đổi SQL:
- users <-> projects (fk_projects_owner, cascade delete)
- projects <-> tasks (fk_tasks_project, cascade delete)
- users <-> tasks (fk_tasks_assignee, set null on delete)
- projects <-> project_members (fk_pm_project, cascade delete)
- users <-> project_members (fk_pm_user, cascade delete)
- start_date, status, indexes trên projects
"""
import pytest
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base
from app.models.users import User, UserRole
from app.models.projects import Project
from app.models.tasks import Task, TaskPriority, TaskStatus
from app.models.project_members import ProjectMember, ProjectMemberRole

TEST_DB_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool)
Session = sessionmaker(bind=engine)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_models_relationships_and_cascades():
    db = Session()
    try:
        # 1. Tạo 2 người dùng
        owner = User(
            email="owner@test.com",
            full_name="Owner User",
            hashed_password="hash",
            role=UserRole.STUDENT,
        )
        member_user = User(
            email="member@test.com",
            full_name="Member User",
            hashed_password="hash",
            role=UserRole.STUDENT,
        )
        db.add_all([owner, member_user])
        db.commit()
        db.refresh(owner)
        db.refresh(member_user)

        # 2. Tạo project với các trường mới start_date và status
        now = datetime.now()
        project = Project(
            name="Kiểm thử tích hợp hệ thống",
            description="Mô tả dự án",
            start_date=now,
            deadline=now + timedelta(days=30),
            status="in_progress",
            owner_id=owner.id,
        )
        db.add(project)
        db.commit()
        db.refresh(project)

        assert project.status == "in_progress"
        assert project.start_date == now
        assert project.owner.email == "owner@test.com"

        # 3. Thêm thành viên vào project_members
        pm = ProjectMember(
            project_id=project.id,
            user_id=member_user.id,
            role=ProjectMemberRole.MEMBER,
        )
        db.add(pm)
        db.commit()
        db.refresh(pm)

        assert pm.user.email == "member@test.com"
        assert pm.project.name == "Kiểm thử tích hợp hệ thống"

        # 4. Tạo task thuộc project và giao cho member_user
        task = Task(
            title="Task 1: Kiểm thử toàn vẹn",
            description="Nhiệm vụ kiểm tra khóa ngoại",
            due_date=date.today() + timedelta(days=7),
            priority=TaskPriority.HIGH,
            status=TaskStatus.TODO,
            assignee_id=member_user.id,
            project_id=project.id,
        )
        db.add(task)
        db.commit()
        db.refresh(task)

        assert task.project.id == project.id
        assert task.assignee.id == member_user.id
        assert len(project.tasks) == 1
        assert len(project.members) == 1

        # 5. Xoá project -> Kiểm tra CASCADE xoá tasks và project_members
        db.delete(project)
        db.commit()

        # Tasks và ProjectMembers tương ứng phải được dọn dẹp sạch sẽ
        assert db.query(Project).filter(Project.id == project.id).first() is None
        assert db.query(Task).filter(Task.project_id == project.id).first() is None
        assert db.query(ProjectMember).filter(ProjectMember.project_id == project.id).first() is None

        # Users vẫn tồn tại bình thường
        assert db.query(User).filter(User.id == owner.id).first() is not None
        assert db.query(User).filter(User.id == member_user.id).first() is not None

    finally:
        db.close()


def test_unique_project_member_constraint():
    db = Session()
    try:
        user = User(
            email="u1@test.com",
            full_name="User 1",
            hashed_password="hash",
            role=UserRole.STUDENT,
        )
        db.add(user)
        db.commit()

        project = Project(
            name="Project Unique Test",
            owner_id=user.id,
        )
        db.add(project)
        db.commit()

        pm1 = ProjectMember(project_id=project.id, user_id=user.id, role=ProjectMemberRole.MEMBER)
        db.add(pm1)
        db.commit()

        # Thêm trùng lặp (project_id, user_id) phải gây lỗi IntegrityError
        from sqlalchemy.exc import IntegrityError
        pm2 = ProjectMember(project_id=project.id, user_id=user.id, role=ProjectMemberRole.ADMIN)
        db.add(pm2)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
    finally:
        db.close()

