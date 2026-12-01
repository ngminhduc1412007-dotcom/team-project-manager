"""Điểm khởi động của backend.

Chạy:  uvicorn app.main:app --reload
Tài liệu API tự sinh: http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager
import mimetypes
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import OperationalError

# Đảm bảo Windows luôn trả đúng Content-Type cho file CSS/JS tĩnh
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("application/javascript", ".js")


class DevStaticFiles(StaticFiles):
    """StaticFiles tắt cache trình duyệt ở môi trường dev để luôn nhận giao diện mới nhất."""

    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        if settings.DEBUG and response.status_code == 200:
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response

from app import models  # noqa: F401 - import để SQLAlchemy biết các bảng
from app.core.config import settings
from app.core.exception_handlers import register_exception_handlers
from app.db.migrate import migrate_projects_table, migrate_tasks_table, migrate_users_table
from app.db.session import Base, engine
from app.routers import auth, health, project_members, projects, tasks, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Tự tạo các bảng còn thiếu khi server khởi động (bảng đã có thì bỏ qua).
    try:
        Base.metadata.create_all(bind=engine)
        migrate_users_table()
        migrate_projects_table()
        migrate_tasks_table()
        print(f"[DB] Đã kết nối cơ sở dữ liệu ({settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME})")
    except OperationalError as error:
        print("[DB] KHÔNG kết nối được cơ sở dữ liệu! Kiểm tra cấu hình tại .env.")
        print(f"[DB] Chi tiết: {error.orig}")
    yield


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

# CORS: cho phép trang FE (khác cổng/khác domain) gọi được API này
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Đăng ký xử lý lỗi chung (Validation, AppException, 500)
register_exception_handlers(app)

# Mọi API đều bắt đầu bằng /api. Thêm router mới thì include ở đây.
app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(projects.router, prefix="/api")
app.include_router(project_members.router, prefix="/api")
app.include_router(tasks.router, prefix="/api")
app.include_router(users.router, prefix="/api")


# Phục vụ file upload tĩnh (ảnh đại diện, tài liệu...) tại /uploads
uploads_dir = Path(__file__).resolve().parent.parent / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

# Phục vụ giao diện Frontend tĩnh nếu thư mục frontend tồn tại
frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend"
if frontend_dir.is_dir():
    app.mount("/", DevStaticFiles(directory=str(frontend_dir), html=True), name="frontend")
else:
    @app.get("/")
    def root():
        return {"message": f"{settings.APP_NAME} đang chạy. Xem tài liệu API tại /docs"}

