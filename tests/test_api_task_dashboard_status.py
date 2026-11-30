import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.exception_handlers import register_exception_handlers
from app.db.session import Base
from app.models.project_members import ProjectMember
from app.models.projects import Project
from app.models.tasks import Task, TaskPriority, TaskStatus
from app.models.users import User
from app.routers import projects as project_routes
from app.routers import tasks
from app.schemas.project_members import ProjectMemberRole
from app.schemas.users import UserRole


class TaskApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(cls.engine)
        cls.Session = sessionmaker(bind=cls.engine)

    def setUp(self):
        self.db = self.Session()
        for table in reversed(Base.metadata.sorted_tables):
            self.db.execute(table.delete())
        self.db.commit()

        self.owner = User(
            email="owner@example.com",
            hashed_password="x",
            full_name="Dự án Chủ",
            role=UserRole.STUDENT,
        )
        self.member = User(
            email="member@example.com",
            hashed_password="x",
            full_name="Thành viên",
            role=UserRole.STUDENT,
        )
        self.viewer = User(
            email="viewer@example.com",
            hashed_password="x",
            full_name="Người xem",
            role=UserRole.STUDENT,
        )
        self.outsider = User(
            email="outsider@example.com",
            hashed_password="x",
            full_name="Người ngoài",
            role=UserRole.STUDENT,
        )
        self.db.add_all([self.owner, self.member, self.viewer, self.outsider])
        self.db.flush()

        self.project = Project(name="Dự án kiểm thử", owner_id=self.owner.id)
        self.empty_project = Project(name="Dự án rỗng", owner_id=self.owner.id)
        self.db.add_all([self.project, self.empty_project])
        self.db.flush()

        self.db.add_all([
            ProjectMember(
                project_id=self.project.id,
                user_id=self.member.id,
                role=ProjectMemberRole.MEMBER,
            ),
            ProjectMember(
                project_id=self.project.id,
                user_id=self.viewer.id,
                role=ProjectMemberRole.VIEWER,
            ),
        ])

        self.todo_task = Task(
            title="Việc cần làm",
            project_id=self.project.id,
            assignee_id=self.member.id,
            status=TaskStatus.TODO,
            priority=TaskPriority.MEDIUM,
            due_date=date.today(),
        )
        self.in_progress_task = Task(
            title="Việc đang làm",
            project_id=self.project.id,
            assignee_id=None,
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.HIGH,
            due_date=date.today() + timedelta(days=7),
        )
        self.done_task = Task(
            title="Việc hoàn thành",
            project_id=self.project.id,
            assignee_id=self.member.id,
            status=TaskStatus.DONE,
            priority=TaskPriority.LOW,
            due_date=date.today(),
        )
        self.db.add_all([self.todo_task, self.in_progress_task, self.done_task])
        self.db.commit()

        self.current_user = self.owner
        app = FastAPI()
        register_exception_handlers(app)
        app.include_router(project_routes.router, prefix="/api")
        app.include_router(tasks.router, prefix="/api")
        app.dependency_overrides[tasks.get_db] = self._override_db
        app.dependency_overrides[tasks.get_current_user] = self._override_current_user
        app.dependency_overrides[project_routes.get_db] = self._override_db
        app.dependency_overrides[project_routes.get_current_user] = self._override_current_user
        self.client = TestClient(app)

    def tearDown(self):
        self.db.close()

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()

    def _override_db(self):
        yield self.db

    def _override_current_user(self):
        return self.current_user

    def test_statistics_have_correct_project_scoped_data(self):
        response = self.client.get(
            f"/api/projects/{self.project.id}/tasks/statistics"
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        data = body["data"]

        self.assertEqual(data["total_tasks"], 3)
        self.assertEqual(
            data["tasks_by_status"],
            {"todo": 1, "in_progress": 1, "done": 1, "cancelled": 0},
        )
        self.assertEqual(data["unassigned_task_count"], 1)
        self.assertEqual(data["due_soon_count"], 2)
        due_ids = {task["task_id"] for task in data["due_soon"]}
        self.assertEqual(due_ids, {self.todo_task.id, self.in_progress_task.id})
        member_stat = next(
            item for item in data["tasks_by_member"]
            if item["member_id"] == self.member.id
        )
        self.assertEqual(member_stat["task_count"], 2)

    def test_empty_project_statistics_return_zero(self):
        response = self.client.get(
            f"/api/projects/{self.empty_project.id}/tasks/statistics"
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["total_tasks"], 0)
        self.assertEqual(
            data["tasks_by_status"],
            {"todo": 0, "in_progress": 0, "done": 0, "cancelled": 0},
        )
        self.assertEqual(data["due_soon_count"], 0)
        self.assertEqual(data["due_soon"], [])

    def test_statistics_reject_user_not_in_project(self):
        self.current_user = self.outsider
        response = self.client.get(
            f"/api/projects/{self.project.id}/tasks/statistics"
        )
        self.assertEqual(response.status_code, 403)

    def test_member_only_project_list_includes_owned_and_joined_projects(self):
        self.current_user = self.member
        response = self.client.get("/api/projects", params={"member_only": True})
        self.assertEqual(response.status_code, 200)
        project_ids = {
            project["id"] for project in response.json()["data"]["items"]
        }
        self.assertEqual(project_ids, {self.project.id})

    def test_member_changes_status_and_viewer_cannot(self):
        self.current_user = self.member
        response = self.client.patch(
            f"/api/projects/{self.project.id}/tasks/{self.todo_task.id}",
            json={"status": "in_progress"},
        )
        self.assertEqual(response.status_code, 200)
        self.db.refresh(self.todo_task)
        self.assertEqual(self.todo_task.status, TaskStatus.IN_PROGRESS)

        self.current_user = self.viewer
        response = self.client.patch(
            f"/api/projects/{self.project.id}/tasks/{self.done_task.id}",
            json={"status": "cancelled"},
        )
        self.assertEqual(response.status_code, 403)
        self.db.refresh(self.done_task)
        self.assertEqual(self.done_task.status, TaskStatus.DONE)

    def test_outsider_cannot_change_status(self):
        self.current_user = self.outsider
        original_status = self.todo_task.status
        response = self.client.patch(
            f"/api/projects/{self.project.id}/tasks/{self.todo_task.id}",
            json={"status": "done"},
        )
        self.assertEqual(response.status_code, 403)
        self.db.refresh(self.todo_task)
        self.assertEqual(self.todo_task.status, original_status)


if __name__ == "__main__":
    unittest.main()
