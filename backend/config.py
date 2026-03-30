import os
from pathlib import Path
from typing import Type


def _load_local_env_file():
    env_path = Path(__file__).with_name(".env")
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


_load_local_env_file()


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class BaseConfig:
    """Shared Flask config loaded from environment variables."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///mental_health.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    DEBUG = _as_bool(os.getenv("DEBUG"), False)
    TESTING = False

    EMERGENCY_NOTIFY_MODE = os.getenv("EMERGENCY_NOTIFY_MODE", "mock")
    EMERGENCY_NOTIFY_WEBHOOK_URL = os.getenv("EMERGENCY_NOTIFY_WEBHOOK_URL")
    EMERGENCY_NOTIFY_TIMEOUT = int(os.getenv("EMERGENCY_NOTIFY_TIMEOUT", "10"))
    EMERGENCY_NOTIFY_RETRIES = int(os.getenv("EMERGENCY_NOTIFY_RETRIES", "2"))

    # AI provider is fixed to SiliconFlow in runtime config
    AI_PROVIDER = "siliconflow"
    AI_API_BASE_URL = "https://api.siliconflow.cn/v1"
    AI_MODEL = os.getenv("AI_MODEL", os.getenv("SILICONFLOW_MODEL", "deepseek-chat"))
    AI_API_KEY = os.getenv("AI_API_KEY", os.getenv("SILICONFLOW_API_KEY", ""))
    AI_REQUEST_TIMEOUT = int(os.getenv("AI_REQUEST_TIMEOUT", "120"))
    AI_STREAM_TIMEOUT = int(os.getenv("AI_STREAM_TIMEOUT", "240"))


class DevelopmentConfig(BaseConfig):
    DEBUG = _as_bool(os.getenv("DEBUG"), True)


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False


class ProductionConfig(BaseConfig):
    DEBUG = False


CONFIG_MAP: dict[str, Type[BaseConfig]] = {
    "development": DevelopmentConfig,
    "dev": DevelopmentConfig,
    "testing": TestingConfig,
    "test": TestingConfig,
    "production": ProductionConfig,
    "prod": ProductionConfig,
}


def get_config(config_name: str | None = None) -> Type[BaseConfig]:
    name = (config_name or os.getenv("APP_ENV") or "development").strip().lower()
    return CONFIG_MAP.get(name, DevelopmentConfig)
