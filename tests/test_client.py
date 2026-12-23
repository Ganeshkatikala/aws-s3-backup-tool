"""Unit tests using a fake in-memory S3 client — no AWS or boto3 needed."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from s3_backup.client import S3Backup  # noqa: E402


class FakePaginator:
    def __init__(self, objects):
        self._objects = objects

    def paginate(self, Bucket, Prefix=""):
        contents = [
            {"Key": k, "Size": len(v)}
            for k, v in sorted(self._objects.items())
            if k.startswith(Prefix)
        ]
        # Yield in two pages to prove pagination is handled.
        mid = (len(contents) + 1) // 2
        yield {"Contents": contents[:mid]}
        if contents[mid:]:
            yield {"Contents": contents[mid:]}


class FakeS3Client:
    """Minimal stand-in for the boto3 S3 client used by S3Backup."""

    def __init__(self):
        self.objects = {}  # key -> bytes

    def upload_file(self, filename, bucket, key):
        self.objects[key] = Path(filename).read_bytes()

    def download_file(self, bucket, key, filename):
        Path(filename).write_bytes(self.objects[key])

    def get_paginator(self, name):
        assert name == "list_objects_v2"
        return FakePaginator(self.objects)


@pytest.fixture()
def backup():
    return S3Backup(FakeS3Client(), "my-backup-bucket")


def test_upload_and_download_round_trip(backup, tmp_path):
    src = tmp_path / "notes.txt"
    src.write_text("hello s3")
    key = backup.upload_file(src)
    assert key == "notes.txt"

    dest = tmp_path / "restored" / "notes.txt"
    backup.download_file(key, dest)
    assert dest.read_text() == "hello s3"


def test_upload_with_custom_key(backup, tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("x")
    assert backup.upload_file(src, "backups/2026/a.txt") == "backups/2026/a.txt"
    assert [o["key"] for o in backup.list_objects()] == ["backups/2026/a.txt"]


def test_upload_missing_file_raises(backup, tmp_path):
    with pytest.raises(FileNotFoundError):
        backup.upload_file(tmp_path / "nope.txt")


def test_upload_directory_preserves_structure(backup, tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "top.txt").write_text("1")
    (tmp_path / "sub" / "deep.txt").write_text("22")

    keys = backup.upload_directory(tmp_path, prefix="backups")
    assert keys == ["backups/sub/deep.txt", "backups/top.txt"]

    listed = backup.list_objects(prefix="backups/")
    assert {o["key"]: o["size"] for o in listed} == {
        "backups/sub/deep.txt": 2,
        "backups/top.txt": 1,
    }


def test_upload_directory_rejects_file(backup, tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("x")
    with pytest.raises(NotADirectoryError):
        backup.upload_directory(f)


def test_list_empty_bucket(backup):
    assert backup.list_objects() == []


def test_bucket_name_required():
    with pytest.raises(ValueError):
        S3Backup(FakeS3Client(), "")
