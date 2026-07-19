"""应用配置 - 从环境变量加载"""
import os
import secrets
from pathlib import Path


class Settings:
    # 数据目录
    DATA_DIR: Path = Path(os.getenv("DATA_DIR", "/data"))

    # 子目录（懒计算，确保 DATA_DIR 已就绪）
    @property
    def DB_PATH(self) -> Path:
        return self.DATA_DIR / "db" / "app.db"

    @property
    def DB_DIR(self) -> Path:
        return self.DATA_DIR / "db"

    @property
    def FILES_DIR(self) -> Path:
        return self.DATA_DIR / "files"

    @property
    def ICONS_DIR(self) -> Path:
        return self.DATA_DIR / "icons"

    @property
    def CONFIG_DIR(self) -> Path:
        return self.DATA_DIR / "config"

    @property
    def DATABASE_URL(self) -> str:
        return f"sqlite+aiosqlite:///{self.DB_PATH}"

    # 安全
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 天

    # 首次启动引导
    ADMIN_BOOTSTRAP_USERNAME: str = os.getenv("ADMIN_BOOTSTRAP_USERNAME", "admin")
    ADMIN_BOOTSTRAP_PASSWORD: str = os.getenv("ADMIN_BOOTSTRAP_PASSWORD", "changeme123")

    # 上传限制
    MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "2048"))

    @property
    def MAX_UPLOAD_SIZE_BYTES(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    # 下载
    DOWNLOAD_CHUNK_SIZE: int = int(os.getenv("DOWNLOAD_CHUNK_SIZE", "65536"))

    # Cookie
    SESSION_COOKIE_NAME: str = "yinshen_session"
    VERIFIED_COOKIE_PREFIX: str = "verified_"
    VERIFIED_COOKIE_TTL_SECONDS: int = 3600  # 1 小时

    # 登录防爆破
    LOGIN_MAX_FAILURES: int = 5
    LOGIN_LOCK_MINUTES: int = 15

    def ensure_directories(self) -> None:
        """启动时确保所有数据目录存在"""
        for d in (self.DB_DIR, self.FILES_DIR, self.ICONS_DIR, self.CONFIG_DIR):
            d.mkdir(parents=True, exist_ok=True)
        # 平台子目录
        for code in ("windows", "macos", "ios", "android", "linux"):
            (self.FILES_DIR / code).mkdir(parents=True, exist_ok=True)

    def ensure_secret_key(self) -> None:
        """若未提供 SECRET_KEY，则从配置文件读取或生成新的并持久化"""
        if self.SECRET_KEY:
            return
        key_file = self.CONFIG_DIR / "secret_key"
        if key_file.exists():
            self.SECRET_KEY = key_file.read_text().strip()
        else:
            self.SECRET_KEY = secrets.token_urlsafe(48)
            self.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            key_file.write_text(self.SECRET_KEY)


settings = Settings()
