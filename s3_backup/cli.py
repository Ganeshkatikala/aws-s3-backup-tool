"""Command-line interface: upload / list / download."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .client import create_backup


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="s3-backup",
        description="Back up files to Amazon S3, list them, and download them back.",
    )
    parser.add_argument("--bucket", required=True, help="S3 bucket name")
    parser.add_argument("--region", default=None, help="AWS region (default: AWS_REGION / config)")
    sub = parser.add_subparsers(dest="command", required=True)

    up = sub.add_parser("upload", help="upload a file or directory")
    up.add_argument("path", help="local file or directory to upload")
    up.add_argument("--prefix", default="", help="key prefix for directory uploads")

    ls = sub.add_parser("list", help="list objects in the bucket")
    ls.add_argument("--prefix", default="", help="only list keys with this prefix")

    down = sub.add_parser("download", help="download one object")
    down.add_argument("key", help="S3 key to download")
    down.add_argument("path", help="local destination path")
    return parser


def main(argv: list[str] | None = None, backup_factory=create_backup) -> int:
    args = build_parser().parse_args(argv)
    backup = backup_factory(args.bucket, args.region)

    try:
        if args.command == "upload":
            if Path(args.path).is_dir():
                keys = backup.upload_directory(args.path, args.prefix)
            else:
                keys = [backup.upload_file(args.path)]
            for key in keys:
                print(f"uploaded s3://{args.bucket}/{key}")
        elif args.command == "list":
            for obj in backup.list_objects(args.prefix):
                print(f"{obj['size']:>12}  {obj['key']}")
        elif args.command == "download":
            path = backup.download_file(args.key, args.path)
            print(f"downloaded s3://{args.bucket}/{args.key} -> {path}")
    except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
