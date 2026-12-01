"""Bộ kiểm thử tự động pytest:
Kiểm tra ràng buộc duy nhất của email và tất cả các khóa ngoại liên quan.
"""
import pytest
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base
from app.models.users import User, UserRole
from app.models.projects import Project
from app.models.project_members import ProjectMember, ProjectMemberRole
from app.models.tasks import Task, TaskPriority, TaskStatus

TEST_DB_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool)

# Bật ràng buộc khóa ngoại (foreign key enforcement) cho SQLite in-memory
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

TestingSession = sessionmaker(bind=engine)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


def test_tc01_unique_email_constraint(db):
    """TC-01: Chặn thêm tài khoản có email trùng lặp."""
    user1 = User(email="leader@test.com", full_name="Trưởng nhóm", hashed_password="pw", role=UserRole.STUDENT)
    db.add(user1)
    db.commit()

    user2 = User(email="leader@test.com", full_name="Trùng email", hashed_password="pw", role=UserRole.STUDENT)
    db.add(user2)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_tc02_fk_projects_owner(db):
    """TC-02: Chặn tạo project với owner_id không tồn tại."""
    project = Project(name="Project Fake Owner", owner_id=999999)
    db.add(project)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_tc03_fk_project_members_user(db):
    """TC-03: Chặn thêm project member với user_id không tồn tại."""
    user = User(email="u@test.com", full_name="User", hashed_password="pw", role=UserRole.STUDENT)
    db.add(user)
    db.commit()

    proj = Project(name="Proj Valid", owner_id=user.id)
    db.add(proj)
    db.commit()

    pm = ProjectMember(project_id=proj.id, user_id=999999, role=ProjectMemberRole.MEMBER)
    db.add(pm)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_tc04_fk_project_members_project(db):
    """TC-04: Chặn thêm member vào project_id không tồn tại."""
    user = User(email="u@test.com", full_name="User", hashed_password="pw", role=UserRole.STUDENT)
    db.add(user)
    db.commit()

    pm = ProjectMember(project_id=999999, user_id=user.id, role=ProjectMemberRole.MEMBER)
    db.add(pm)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_tc05_unique_project_member_pair(db):
    """TC-05: Chặn thêm 1 user vào cùng 1 project 2 lần."""
    user = User(email="u@test.com", full_name="User", hashed_password="pw", role=UserRole.STUDENT)
    db.add(user)
    db.commit()

    proj = Project(name="Proj Valid", owner_id=user.id)
    db.add(proj)
    db.commit()

    pm1 = ProjectMember(project_id=proj.id, user_id=user.id, role=ProjectMemberRole.MEMBER)
    db.add(pm1)
    db.commit()

    pm2 = ProjectMember(project_id=proj.id, user_id=user.id, role=ProjectMemberRole.ADMIN)
    db.add(pm2)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_tc06_fk_tasks_project(db):
    """TC-06: Chặn tạo task với project_id không tồn tại."""
    task = Task(title="Task Fake Proj", project_id=999999)
    db.add(task)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_tc07_fk_tasks_assignee(db):
    """TC-07: Chặn gán task cho assignee_id không tồn tại."""
    user = User(email="u@test.com", full_name="User", hashed_password="pw", role=UserRole.STUDENT)
    db.add(user)
    db.commit()

    proj = Project(name="Proj Valid", owner_id=user.id)
    db.add(proj)
    db.commit()

    task = Task(title="Task Fake Assignee", project_id=proj.id, assignee_id=999999)
    db.add(task)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_tc08_cascade_delete_project(db):
    """TC-08: Xóa project tự động xóa cascade tasks và project members."""
    user = User(email="u@test.com", full_name="User", hashed_password="pw", role=UserRole.STUDENT)
    db.add(user)
    db.commit()

    proj = Project(name="Proj To Delete", owner_id=user.id)
    db.add(proj)
    db.commit()

    pm = ProjectMember(project_id=proj.id, user_id=user.id, role=ProjectMemberRole.MEMBER)
    task = Task(title="Task In Proj", project_id=proj.id)
    db.add_all([pm, task])
    db.commit()

    p_id = proj.id
    db.delete(proj)
    db.commit()

    assert db.query(Project).filter(Project.id == p_id).first() is None
    assert db.query(ProjectMember).filter(ProjectMember.project_id == p_id).first() is None
    assert db.query(Task).filter(Task.project_id == p_id).first() is None
    assert db.query(User).filter(User.id == user.id).first() is not None


def test_tc09_set_null_assignee_on_delete_user(db):
    """TC-09: Xóa user được giao việc -> tasks.assignee_id tự động chuyển thành NULL."""
    owner = User(email="owner9@test.com", full_name="Owner", hashed_password="pw", role=UserRole.STUDENT)
    worker = User(email="worker9@test.com", full_name="Worker", hashed_password="pw", role=UserRole.STUDENT)
    db.add_all([owner, worker])
    db.commit()

    proj = Project(name="Proj 9", owner_id=owner.id)
    db.add(proj)
    db.commit()

    task = Task(title="Task Assigned", project_id=proj.id, assignee_id=worker.id)
    db.add(task)
    db.commit()

    # Xóa worker
    db.delete(worker)
    db.commit()

    # Task vẫn còn nhưng assignee_id được SET NULL
    db.refresh(task)
    assert task.assignee_id is None

