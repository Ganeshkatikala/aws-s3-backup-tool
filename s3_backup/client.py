"""Thin wrapper around the boto3 S3 client.

The wrapper takes an already-constructed S3 client, which makes it fully
unit-testable with a fake client — no AWS account or network needed for tests.
boto3 is only imported when a real client is created.
"""

from __future__ import annotations

import os
from pathlib import Path


class S3Backup:
    def __init__(self, s3_client, bucket: str):
        if not bucket:
            raise ValueError("bucket name is required")
        self._s3 = s3_client
        self.bucket = bucket

    def upload_file(self, local_path: str | Path, key: str | None = None) -> str:
        """Upload one file. Returns the S3 key used."""
        path = Path(local_path)
        if not path.is_file():
            raise FileNotFoundError(f"not a file: {path}")
        key = key or path.name
        self._s3.upload_file(str(path), self.bucket, key)
        return key

    def upload_directory(self, local_dir: str | Path, prefix: str = "") -> list[str]:
        """Recursively upload a directory, preserving relative paths as keys."""
        root = Path(local_dir)
        if not root.is_dir():
            raise NotADirectoryError(f"not a directory: {root}")
        keys = []
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            relative = path.relative_to(root).as_posix()
            key = f"{prefix.rstrip('/')}/{relative}" if prefix else relative
            keys.append(self.upload_file(path, key))
        return keys

    def list_objects(self, prefix: str = "") -> list[dict]:
        """List objects in the bucket (handles S3 pagination)."""
        objects = []
        paginator = self._s3.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix):
            for item in page.get("Contents", []):
                objects.append({"key": item["Key"], "size": item["Size"]})
        return objects

    def download_file(self, key: str, local_path: str | Path) -> Path:
        """Download one object, creating parent directories if needed."""
        path = Path(local_path)
        if path.parent and not path.parent.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
        self._s3.download_file(self.bucket, key, str(path))
        return path


def create_backup(bucket: str, region: str | None = None) -> S3Backup:
    """Create an S3Backup backed by a real boto3 client.

    Credentials are resolved by boto3's default chain (environment variables,
    shared config, or an IAM role) — never hard-coded.
    """
    import boto3  # imported lazily so tests don't need boto3 installed

    session = boto3.session.Session(region_name=region or os.getenv("AWS_REGION"))
    return S3Backup(session.client("s3"), bucket)
