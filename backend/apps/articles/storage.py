from pathlib import PurePosixPath
from uuid import uuid4

import boto3
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def client():
    if not all((
        settings.OBJECT_STORAGE_ENDPOINT_URL,
        settings.OBJECT_STORAGE_ACCESS_KEY_ID,
        settings.OBJECT_STORAGE_SECRET_ACCESS_KEY,
        settings.OBJECT_STORAGE_BUCKET,
    )):
        raise ImproperlyConfigured("Private object storage is not configured.")
    return boto3.client(
        "s3",
        endpoint_url=settings.OBJECT_STORAGE_ENDPOINT_URL,
        aws_access_key_id=settings.OBJECT_STORAGE_ACCESS_KEY_ID,
        aws_secret_access_key=settings.OBJECT_STORAGE_SECRET_ACCESS_KEY,
        region_name=settings.OBJECT_STORAGE_REGION,
    )


def article_storage_key(filename: str, namespace: str = "articles/inline") -> str:
    safe_name = PurePosixPath(filename.replace("\\", "/")).name
    return f"{namespace}/{uuid4()}/{safe_name}"


def article_upload_url(key: str, content_type: str) -> str:
    if content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise ValueError("Only JPEG, PNG, and WebP images are allowed.")
    return client().generate_presigned_url(
        "put_object",
        Params={
            "Bucket": settings.OBJECT_STORAGE_BUCKET,
            "Key": key,
            "ContentType": content_type,
        },
        ExpiresIn=900,
        HttpMethod="PUT",
    )


def head_article_object(key: str):
    return client().head_object(
        Bucket=settings.OBJECT_STORAGE_BUCKET,
        Key=key,
    )
