import os

import boto3

glue = boto3.client("glue")
s3 = boto3.client("s3")


def handler(event, context):
    bucket = os.environ["BUCKET_NAME"]
    name = os.environ["CRAWLER_NAME"]

    pages = s3.get_paginator("list_objects_v2").paginate(
        Bucket=bucket, Prefix="data/", Delimiter="/"
    )
    targets = [
        {"Path": f"s3://{bucket}/{p['Prefix']}"}
        for page in pages
        for p in page.get("CommonPrefixes", [])
    ]
    if not targets:
        return

    # Both calls fail while the crawler is running, so SQS retries later.
    glue.update_crawler(Name=name, Targets={"S3Targets": targets})
    glue.start_crawler(Name=name)
