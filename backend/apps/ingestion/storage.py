from hashlib import sha256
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


def storage_key(filename: str) -> str:
    safe_name = PurePosixPath(filename.replace("\\", "/")).name
    return f"books/{uuid4()}/{safe_name}"


def upload_url(key: str) -> str:
    return client().generate_presigned_url(
        "put_object",
        Params={
            "Bucket": settings.OBJECT_STORAGE_BUCKET,
            "Key": key,
            "ContentType": "application/pdf",
        },
        ExpiresIn=900,
        HttpMethod="PUT",
    )


def download_url(key: str) -> str:
    return client().generate_presigned_url(
        "get_object",
        Params={
            "Bucket": settings.OBJECT_STORAGE_BUCKET,
            "Key": key,
            "ResponseContentType": "application/pdf",
        },
        ExpiresIn=300,
    )


def head_object(key: str):
    return client().head_object(Bucket=settings.OBJECT_STORAGE_BUCKET, Key=key)


def pdf_signature(key: str) -> bytes:
    response = client().get_object(
        Bucket=settings.OBJECT_STORAGE_BUCKET,
        Key=key,
        Range="bytes=0-4",
    )
    body = response["Body"]
    try:
        return body.read()
    finally:
        body.close()


def sha256_object(key: str) -> str:
    """Stream an object from private storage and return its SHA-256 digest."""
    response = client().get_object(Bucket=settings.OBJECT_STORAGE_BUCKET, Key=key)
    body = response["Body"]
    digest = sha256()
    try:
        for chunk in body.iter_chunks(chunk_size=1024 * 1024):
            if chunk:
                digest.update(chunk)
    finally:
        body.close()
    return digest.hexdigest()


def delete_object(key: str) -> None:
    """Delete a single object. Callers must validate the key namespace first."""
    client().delete_object(Bucket=settings.OBJECT_STORAGE_BUCKET, Key=key)
