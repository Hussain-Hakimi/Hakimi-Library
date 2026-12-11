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


def asset_storage_key(filename: str, kind: str) -> str:
    safe_name = PurePosixPath(filename.replace("\\\\", "/")).name
    namespace = "book-assets/covers" if kind == "cover" else "book-assets/rights-evidence"
    return f"{namespace}/{uuid4()}/{safe_name}"


def asset_upload_url(key: str, content_type: str) -> str:
    if content_type not in {"image/jpeg", "image/png", "image/webp", "application/pdf"}:
        raise ValueError("Unsupported book asset content type.")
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


def asset_signature(key: str) -> bytes:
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


def asset_download_url(key: str, content_type: str) -> str:
    return client().generate_presigned_url(
        "get_object",
        Params={
            "Bucket": settings.OBJECT_STORAGE_BUCKET,
            "Key": key,
            "ResponseContentType": content_type,
            "ResponseContentDisposition": "inline",
        },
        ExpiresIn=300,
    )


def asset_key_is_valid(key: str) -> bool:
    return key.startswith(("book-assets/covers/", "book-assets/rights-evidence/"))


def image_signature_matches(content_type: str, signature: bytes) -> bool:
    if content_type == "image/jpeg":
        return signature.startswith(b"\\xff\\xd8\\xff")
    if content_type == "image/png":
        return signature.startswith(b"\\x89PNG\\r\\n\\x1a\\n")
    if content_type == "image/webp":
        return len(signature) >= 12 and signature.startswith(b"RIFF") and signature[8:12] == b"WEBP"
    return False


def pdf_page_count(key: str) -> int | None:
    """Extract a PDF page count without loading the entire object into RAM."""
    from tempfile import SpooledTemporaryFile
    from pypdf import PdfReader

    response = client().get_object(Bucket=settings.OBJECT_STORAGE_BUCKET, Key=key)
    body = response["Body"]
    try:
        with SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b") as temporary:
            for chunk in body.iter_chunks(chunk_size=1024 * 1024):
                if chunk:
                    temporary.write(chunk)
            temporary.seek(0)
            try:
                return len(PdfReader(temporary, strict=False).pages)
            except Exception:
                # Some valid PDFs are encrypted or malformed enough that
                # page-count extraction is unavailable. Upload verification
                # must still be based on the independent PDF checksums.
                return None
    finally:
        body.close()
