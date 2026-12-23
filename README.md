# AWS S3 Backup Tool

A Python CLI for backing up files to **Amazon S3** — upload a file or a whole
directory, list what's stored, and download it back. Built with **boto3**,
unit-tested with a fake S3 client (no AWS account needed to run the tests),
containerised with Docker, and CI-tested with GitHub Actions.

## Architecture

```mermaid
flowchart LR
    User[CLI user] --> CLI[s3_backup.cli<br/>argparse: upload / list / download]
    CLI --> Core[s3_backup.client<br/>S3Backup wrapper]
    Core -->|boto3| S3[(Amazon S3 bucket)]
    Tests[pytest + FakeS3Client] -. inject fake .-> Core
    IAM[IAM user / role<br/>least-privilege policy] -. authorises .-> S3
```

The core logic depends on an injected S3 client, so tests substitute an
in-memory fake. boto3 is imported lazily, only when a real client is created.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Credentials are resolved by boto3's default chain — environment variables
(`AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_REGION`), the shared
config file (`aws configure`), or an IAM role. **Never hard-code credentials
in code or commit them to git.**

## Usage

```bash
# Upload a single file
python -m s3_backup --bucket my-backup-bucket upload ./notes.txt

# Upload a directory recursively, under a key prefix
python -m s3_backup --bucket my-backup-bucket upload ./documents --prefix backups/2026

# List objects (optionally filtered by prefix)
python -m s3_backup --bucket my-backup-bucket list --prefix backups/

# Download an object back
python -m s3_backup --bucket my-backup-bucket download backups/2026/notes.txt ./restored/notes.txt
```

## Run with Docker

```bash
docker build -t aws-s3-backup-tool .
docker run --rm \
  -e AWS_ACCESS_KEY_ID -e AWS_SECRET_ACCESS_KEY -e AWS_REGION=eu-west-2 \
  -v "$PWD/data:/data" \
  aws-s3-backup-tool --bucket my-backup-bucket upload /data
```

## IAM least-privilege policy

Attach this policy to the IAM user/role the tool runs as. It allows only the
actions the tool needs, only on one bucket (replace `my-backup-bucket`):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ListBackupBucket",
      "Effect": "Allow",
      "Action": ["s3:ListBucket"],
      "Resource": "arn:aws:s3:::my-backup-bucket"
    },
    {
      "Sid": "ReadWriteBackupObjects",
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:GetObject"],
      "Resource": "arn:aws:s3:::my-backup-bucket/*"
    }
  ]
}
```

Note there is deliberately **no `s3:DeleteObject`** — a backup tool that
cannot delete is safer against accidents and compromised credentials.

Bucket recommendations: enable versioning and default encryption (SSE-S3 or
SSE-KMS), and block all public access.

## Tests

```bash
pip install pytest
python -m pytest -q   # 10 tests, fake S3 client — no AWS calls
```

Tests cover upload/download round-trip, custom keys, recursive directory
upload with prefixes, paginated listing, and CLI behaviour/error handling.

## CI

GitHub Actions (`.github/workflows/ci.yml`) runs the test suite and builds
the Docker image on every push/PR to `main`. No AWS credentials are needed
in CI because the tests use a fake client.

## Roadmap

- Scheduled backups (cron / EventBridge + Lambda).
- Incremental sync: skip unchanged files using checksums.
- Optional client-side encryption before upload.

## Author

Ganesh Katikala — MSc Cloud Computing, University of East London (expected Jan 2027).
