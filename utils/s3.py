"""Upload files to S3."""

import sys

import boto3
from boto3.exceptions import S3UploadFailedError
from botocore.exceptions import BotoCoreError, ClientError


def upload(path: str, bucket: str, key: str) -> None:
    try:
        boto3.client("s3").upload_file(path, bucket, key)
    except (BotoCoreError, ClientError, S3UploadFailedError) as err:
        sys.exit(f"Upload failed: {err}")
