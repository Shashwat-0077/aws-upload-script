"""Single entry point for the CSV pipeline."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(*command: str) -> None:
    try:
        result = subprocess.run(command, cwd=ROOT, check=False)
    except FileNotFoundError:
        sys.exit(f"Command not found: {command[0]}")
    except KeyboardInterrupt:
        sys.exit("\nCancelled.")
    if result.returncode != 0:
        sys.exit(result.returncode)


def configure(aws: bool) -> str:
    """Point the environment at LocalStack or real AWS. Return the resource name."""
    env = os.environ
    env.setdefault("AWS_DEFAULT_REGION", "ap-south-1")

    if not aws:
        for key in ("AWS_PROFILE", "AWS_SESSION_TOKEN"):
            env.pop(key, None)
        env["AWS_ENDPOINT_URL"] = "http://localhost.localstack.cloud:4566"
        env["AWS_ACCESS_KEY_ID"] = env["AWS_SECRET_ACCESS_KEY"] = "test"
        name = "csv-pipeline"
    else:
        # drop the LocalStack values that direnv may have loaded from .env
        env.pop("AWS_ENDPOINT_URL", None)
        if env.get("AWS_ACCESS_KEY_ID") == "test":
            del env["AWS_ACCESS_KEY_ID"]
            env.pop("AWS_SECRET_ACCESS_KEY", None)

        import boto3
        from botocore.exceptions import BotoCoreError, ClientError

        try:
            account = boto3.client("sts").get_caller_identity()["Account"]
        except (BotoCoreError, ClientError) as err:
            sys.exit(f"No usable AWS credentials: {err}")
        # bucket names are global, so the account ID keeps yours unique
        name = f"csv-pipeline-{account}"

    env["BUCKET_NAME"] = f"{name}-data"
    return name


def terraform(aws: bool, action: str, name: str) -> None:
    command = "terraform" if aws else "tflocal"
    workspace = "aws" if aws else "default"
    run(command, "-chdir=infra", "init")
    # separate workspaces keep LocalStack and real AWS state apart
    run("terraform", "-chdir=infra", "workspace", "select", "-or-create", workspace)
    run(
        command,
        "-chdir=infra",
        action,
        f"-var=name={name}",
        f"-var=region={os.environ['AWS_DEFAULT_REGION']}",
    )


def upload(path: str | None) -> None:
    # resolve against your current folder, not the project root
    target = Path(path or ".").expanduser().resolve()
    run(sys.executable, "-m", "scripts.upload", str(target))


def status(database: str) -> None:
    import boto3  # imported here so other commands work without .venv
    from botocore.exceptions import BotoCoreError, ClientError

    try:
        pages = (
            boto3.client("glue")
            .get_paginator("get_tables")
            .paginate(DatabaseName=database)
        )
        tables = [table for page in pages for table in page["TableList"]]
    except (BotoCoreError, ClientError) as err:
        sys.exit(f"Could not read tables: {err}")

    if not tables:
        print("No tables yet.")
    for table in tables:
        columns = table["StorageDescriptor"]["Columns"]
        listed = ", ".join(f"{c['Name']}:{c['Type']}" for c in columns)
        print(f"{table['Name']}: {listed}")


def main() -> None:
    target = argparse.ArgumentParser(add_help=False)
    target.add_argument("--aws", action="store_true", help="use real AWS")

    parser = argparse.ArgumentParser(description="CSV to Glue pipeline")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("up", parents=[target], help="deploy")
    upload_parser = commands.add_parser("upload", parents=[target], help="upload a CSV")
    upload_parser.add_argument("path", nargs="?", help="file or folder")
    commands.add_parser("status", parents=[target], help="show tables and columns")
    commands.add_parser(
        "down", parents=[target], help="stop LocalStack, or destroy with --aws"
    )
    commands.add_parser("reset", help="reset the local project")
    args = parser.parse_args()

    if args.command == "reset":
        run(sys.executable, "scripts/reset.py")
        return

    name = configure(args.aws)

    match args.command:
        case "up":
            if not args.aws:
                run("docker", "compose", "up", "-d", "--wait")
            terraform(args.aws, "apply", name)
        case "upload":
            upload(args.path)
        case "status":
            status(f"{name}_db".replace("-", "_"))
        case "down":
            if args.aws:
                terraform(True, "destroy", name)
            else:
                run("docker", "compose", "stop")


if __name__ == "__main__":
    main()
