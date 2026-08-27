"""Application configuration loaded from environment variables."""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    APP_NAME: str = "Sentinel"
    ENV: str = "development"
    API_V1_PREFIX: str = "/api/v1"
    SECRET_KEY: str = "change-me-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 12
    ALGORITHM: str = "HS256"
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # Database
    DATABASE_URL: str = "postgresql://sentinel:sentinel@localhost:5432/sentinel"

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # Storage (S3-compatible; MinIO for local dev)
    S3_ENDPOINT_URL: str = "http://localhost:9000"
    S3_ACCESS_KEY: str = "sentinel"
    S3_SECRET_KEY: str = "sentinel123"
    S3_BUCKET: str = "sentinel-media"
    S3_REGION: str = "us-east-1"
    S3_USE_SSL: bool = False
    S3_PUBLIC_URL: str = "http://localhost:9000"

    # AI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4.1"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-large"
    EMBEDDING_DIM: int = 3072

    # Vision pipeline
    FRAME_SAMPLE_FPS: float = 1.0
    ENABLE_GPU_MODELS: bool = False  # flips on YOLOv11/SAM/Grounding DINO/Depth Anything if weights present
    YOLO_WEIGHTS_PATH: str = ""
    SAM_CHECKPOINT_PATH: str = ""
    GROUNDING_DINO_CONFIG: str = ""
    GROUNDING_DINO_WEIGHTS: str = ""
    DEPTH_ANYTHING_WEIGHTS: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
