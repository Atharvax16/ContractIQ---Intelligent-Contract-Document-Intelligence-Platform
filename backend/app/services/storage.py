"""MinIO / S3-compatible object storage via boto3."""
from __future__ import annotations

from botocore.client import Config
from botocore.exceptions import ClientError

import boto3

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


def get_s3_client():
    """Build a boto3 S3 client pointed at the configured MinIO endpoint."""
    scheme = "https" if settings.minio_secure else "http"
    return boto3.client(
        "s3",
        endpoint_url=f"{scheme}://{settings.minio_endpoint}",
        aws_access_key_id=settings.minio_access_key,
        aws_secret_access_key=settings.minio_secret_key,
        config=Config(signature_version="s3v4"),
        region_name="us-east-1",
    )


def ensure_bucket() -> None:
    """Create the contracts bucket if it does not already exist."""
    client = get_s3_client()
    bucket = settings.minio_bucket
    try:
        client.head_bucket(Bucket=bucket)
    except ClientError:
        client.create_bucket(Bucket=bucket)
        logger.info("Created object-storage bucket '%s'", bucket)


def upload_bytes(key: str, data: bytes, content_type: str) -> str:
    """Upload raw bytes under ``key`` and return the storage key."""
    client = get_s3_client()
    client.put_object(
        Bucket=settings.minio_bucket,
        Key=key,
        Body=data,
        ContentType=content_type,
    )
    logger.info("Uploaded %d bytes to s3://%s/%s", len(data), settings.minio_bucket, key)
    return key


def download_bytes(key: str) -> bytes:
    """Download and return the object stored under ``key``."""
    client = get_s3_client()
    response = client.get_object(Bucket=settings.minio_bucket, Key=key)
    return response["Body"].read()
