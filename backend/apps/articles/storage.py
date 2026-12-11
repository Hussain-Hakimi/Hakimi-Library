from hashlib import sha256
from pathlib import PurePosixPath
from uuid import uuid4

import boto3
from botocore.exceptions import ClientError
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
    return client().head_object(Bucket=settings.OBJECT_STORAGE_BUCKET, Key=key)


def article_object_prefix(key: str) -> bool:
    return key.startswith(("articles/covers/", "articles/inline/"))


def article_object_signature(key: str) -> bytes:
    response = client().get_object(
        Bucket=settings.OBJECT_STORAGE_BUCKET,
        Key=key,
        Range="bytes=0-11",
    )
    body = response["Body"]
    try:
        return body.read()
    finally:
        body.close()


def article_object_sha256(key: str) -> str:
    """Stream an article image from private storage and return its SHA-256 digest."""
    response = client().get_object(Bucket=settings.OBJECT_STORAGE_BUCKET, Key=key)
    body = response["Body"]
    digest = sha256()
    try:
        for chunk in body.iter_chunks(chunk_size=256 * 1024):
            if chunk:
                digest.update(chunk)
    finally:
        body.close()
    return digest.hexdigest()


def delete_article_object(key: str) -> None:
    """Delete one validated article object from the configured bucket."""
    if not article_object_prefix(key):
        raise ValueError("Refusing to delete an object outside article media prefixes.")
    client().delete_object(Bucket=settings.OBJECT_STORAGE_BUCKET, Key=key)


def read_article_object(key: str) -> bytes:
    response = client().get_object(Bucket=settings.OBJECT_STORAGE_BUCKET, Key=key)
    body = response["Body"]
    try:
        return body.read()
    finally:
        body.close()


def image_type_matches(content_type: str, signature: bytes) -> bool:
    if content_type == "image/jpeg":
        return signature.startswith(b"\xff\xd8\xff")
    if content_type == "image/png":
        return signature.startswith(b"\x89PNG\r\n\x1a\n")
    if content_type == "image/webp":
        return (
            len(signature) >= 12
            and signature.startswith(b"RIFF")
            and signature[8:12] == b"WEBP"
        )
    return False


def media_object_prefix(key: str) -> bool:
    return article_object_prefix(key) or key.startswith(
        ("book-assets/covers/", "book-assets/rights-evidence/")
    )


def delete_media_object(key: str) -> None:
    """Delete one allow-listed article or book media object."""
    if not media_object_prefix(key):
        raise ValueError("Refusing to delete an object outside approved media prefixes.")
    try:
        client().delete_object(Bucket=settings.OBJECT_STORAGE_BUCKET, Key=key)
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code not in {"404", "NoSuchKey", "NotFound"}:
            raise
