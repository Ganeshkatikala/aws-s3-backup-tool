"""CLI tests with the backup factory stubbed out — no AWS needed."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from s3_backup.cli import main  # noqa: E402
from tests.test_client import FakeS3Client  # noqa: E402
from s3_backup.client import S3Backup  # noqa: E402


def factory(bucket, region=None):
    return S3Backup(FakeS3Client(), bucket)


def test_cli_upload_file(tmp_path, capsys):
    f = tmp_path / "report.pdf"
    f.write_bytes(b"%PDF-fake")
    assert main(["--bucket", "b", "upload", str(f)], backup_factory=factory) == 0
    assert "uploaded s3://b/report.pdf" in capsys.readouterr().out


def test_cli_upload_missing_file_returns_error(tmp_path, capsys):
    code = main(["--bucket", "b", "upload", str(tmp_path / "nope")], backup_factory=factory)
    assert code == 1
    assert "error:" in capsys.readouterr().err


def test_cli_list_empty(capsys):
    assert main(["--bucket", "b", "list"], backup_factory=factory) == 0
    assert capsys.readouterr().out == ""
