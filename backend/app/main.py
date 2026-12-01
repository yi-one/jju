"""FastAPI 应用入口。"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from app.api import (
    admin,
    algorithm,
    alumni,
    applications,
    auth,
    enterprise,
    favorites,
    jobs,
    messages,
    notices,
    overview,
    recommend,
    resume,
    stats,
    student,
    system,
)
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.middleware.ip_whitelist import IPWhitelistMiddleware
from app.seed import seed_all

logger = logging.getLogger("jju")
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_all(db)
    if settings.SECRET_KEY.startswith("dev-only"):
        logger.warning("当前使用开发默认 SECRET_KEY，部署前请在 .env 中更换")
    if settings.TOKEN_STORE == "redis":
        logger.info("Token 失效名单使用 Redis：%s", settings.REDIS_URL)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="仅校园网可访问的学生就业服务平台（教学演示）",
    lifespan=lifespan,
)

# 中间件顺序：先加 IP 白名单（内层），再加 CORS（外层），保证 403 也带跨域头
app.add_middleware(IPWhitelistMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """基础安全响应头：禁止 MIME 嗅探、限制内嵌、收紧来源信息。"""
    response = await call_next(request)
    if settings.SECURITY_HEADERS_ENABLED:
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
        )
    return response


# ---------------------------------------------------------------------------
# 异常处理：统一 {code, message, data}
# ---------------------------------------------------------------------------
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.status_code, "message": str(exc.detail), "data": None},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(p) for p in first.get("loc", [])[1:]) or "参数"
    message = f"{field} 不合法：{first.get('msg', '请求参数有误')}"
    return JSONResponse(
        status_code=400,
        content={"code": 400, "message": message, "data": None},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": "服务器内部错误，请稍后重试", "data": None},
    )


# ---------------------------------------------------------------------------
# 路由
# ---------------------------------------------------------------------------
app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(system.router, prefix=settings.API_PREFIX)
app.include_router(overview.router, prefix=settings.API_PREFIX)
app.include_router(stats.router, prefix=settings.API_PREFIX)
app.include_router(alumni.router, prefix=settings.API_PREFIX)
app.include_router(algorithm.router, prefix=settings.API_PREFIX)
app.include_router(student.router, prefix=settings.API_PREFIX)
app.include_router(resume.router, prefix=settings.API_PREFIX)
app.include_router(recommend.router, prefix=settings.API_PREFIX)
app.include_router(jobs.router, prefix=settings.API_PREFIX)
app.include_router(favorites.router, prefix=settings.API_PREFIX)
app.include_router(applications.router, prefix=settings.API_PREFIX)
app.include_router(enterprise.router, prefix=settings.API_PREFIX)
app.include_router(admin.router, prefix=settings.API_PREFIX)
app.include_router(notices.router, prefix=settings.API_PREFIX)
app.include_router(messages.router, prefix=settings.API_PREFIX)


# ---------------------------------------------------------------------------
# 前端打包产物托管（V5 部署时启用；本地有 dist 也会自动托管）
# ---------------------------------------------------------------------------
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(full_path: str):
        if full_path.startswith("api"):
            raise HTTPException(status_code=404, detail="接口不存在")
        root = FRONTEND_DIST.resolve()
        file = (root / full_path).resolve()
        if full_path and file.is_file() and file.is_relative_to(root):
            return FileResponse(file)
        return FileResponse(root / "index.html")


@app.get("/", include_in_schema=False)
async def root():
    return JSONResponse(
        content={
            "code": 0,
            "message": "后端服务已启动",
            "data": {"docs": "/docs", "health": "/api/system/health"},
        }
    )
