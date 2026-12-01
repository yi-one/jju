"""全局配置：所有可变项集中在这里，敏感项走 .env / 环境变量。"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # 基础信息
    APP_NAME: str = "九江学院学生就业服务平台"
    APP_VERSION: str = "V6"
    API_PREFIX: str = "/api"

    # 安全
    SECRET_KEY: str = "dev-only-secret-key-change-me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    PASSWORD_MIN_LENGTH: int = 6
    PASSWORD_MAX_LENGTH: int = 64

    # 数据库：本地开发默认 SQLite，改 DATABASE_URL 即可切 MySQL
    # MySQL 示例：mysql+pymysql://jju:jju123456@127.0.0.1:3306/jju_employment?charset=utf8mb4
    DATABASE_URL: str = "sqlite:///./data/jju_employment.db"

    # 退出登录失效名单：memory（内存，本地开发）/ redis（部署时启用）
    TOKEN_STORE: str = "memory"
    REDIS_URL: str = "redis://127.0.0.1:6379/0"

    # 附件简历（V5）：只允许 PDF / Word，单文件不超过 5MB
    RESUME_DIR: str = "data/resumes"
    RESUME_MAX_MB: int = 5
    RESUME_ALLOWED_EXT: str = ".pdf,.doc,.docx"
    RESUME_ALLOWED_CONTENT_TYPES: str = (
        "application/pdf,"
        "application/msword,"
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document,"
        "application/octet-stream"
    )

    # 安全响应头
    SECURITY_HEADERS_ENABLED: bool = True

    # IP 白名单
    IP_WHITELIST_ENABLED: bool = True
    # 默认放行：本机回环 + 私网网段（校内局域网）；校园出口 IP 段部署时补进这里
    IP_ALLOWED_NETWORKS: str = (
        "127.0.0.1/32,::1/128,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16"
    )
    IP_TRUST_FORWARDED: bool = True

    # 跨域（开发期前端 5173 直连后端）
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # 学号规则：11 位数字，前 4 位为入学年份
    STUDENT_NO_PATTERN: str = r"^\d{11}$"
    STUDENT_NO_MIN_YEAR: int = 2015

    # 学院 / 专业字典（V1 注册默认值，后续可改）
    DEFAULT_COLLEGE: str = "计算机与大数据科学学院"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def allowed_networks(self) -> list[str]:
        return [n.strip() for n in self.IP_ALLOWED_NETWORKS.split(",") if n.strip()]

    @property
    def resume_allowed_ext(self) -> set[str]:
        return {e.strip().lower() for e in self.RESUME_ALLOWED_EXT.split(",") if e.strip()}

    @property
    def resume_allowed_content_types(self) -> set[str]:
        return {
            c.strip().lower()
            for c in self.RESUME_ALLOWED_CONTENT_TYPES.split(",")
            if c.strip()
        }

    @property
    def resume_dir(self) -> Path:
        path = Path(self.RESUME_DIR)
        return path if path.is_absolute() else self.backend_root / path

    @property
    def backend_root(self) -> Path:
        """backend/ 目录，所有相对存储路径都以它为基准。"""
        return Path(__file__).resolve().parents[2]

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
