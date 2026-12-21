"""S3-compatible object storage (works with real AWS S3 or local MinIO)."""
import uuid
from datetime import timedelta

import boto3
from botocore.client import Config as BotoConfig

from app.core.config import settings


def _client(endpoint_url: str | None = None):
    return boto3.client(
        "s3",
        endpoint_url=endpoint_url or settings.S3_ENDPOINT_URL,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        region_name=settings.S3_REGION,
        use_ssl=settings.S3_USE_SSL,
        config=BotoConfig(signature_version="s3v4"),
    )


def ensure_bucket() -> None:
    client = _client()
    existing = [b["Name"] for b in client.list_buckets().get("Buckets", [])]
    if settings.S3_BUCKET not in existing:
        client.create_bucket(Bucket=settings.S3_BUCKET)


def build_key(*parts: str) -> str:
    return "/".join(str(p).strip("/") for p in parts if p)


def new_media_key(org_id: uuid.UUID, inspection_id: uuid.UUID, filename: str) -> str:
    return build_key("media", str(org_id), str(inspection_id), f"{uuid.uuid4()}-{filename}")


def presigned_put_url(key: str, content_type: str, expires_seconds: int = 3600) -> str:
    return _client(settings.S3_PUBLIC_URL).generate_presigned_url(
        "put_object",
        Params={"Bucket": settings.S3_BUCKET, "Key": key, "ContentType": content_type},
        ExpiresIn=expires_seconds,
    )


def presigned_get_url(key: str, expires_seconds: int = 3600) -> str:
    if not key:
        return ""
    return _client(settings.S3_PUBLIC_URL).generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.S3_BUCKET, "Key": key},
        ExpiresIn=expires_seconds,
    )


def upload_bytes(key: str, data: bytes, content_type: str = "application/octet-stream") -> None:
    _client().put_object(Bucket=settings.S3_BUCKET, Key=key, Body=data, ContentType=content_type)


def download_bytes(key: str) -> bytes:
    obj = _client().get_object(Bucket=settings.S3_BUCKET, Key=key)
    return obj["Body"].read()


def download_to_file(key: str, local_path: str) -> None:
    _client().download_file(settings.S3_BUCKET, key, local_path)
