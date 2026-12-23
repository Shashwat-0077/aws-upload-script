"""Pick a CSV file and upload it to S3 as data/<table>/<table>.csv"""

import os
import sys

from utils.files import clean_name, find_csvs, table_name
from utils.picker import pick_file
from utils.s3 import upload


def choose_csv(target: str) -> str:
    if os.path.isdir(target):
        files = find_csvs(target)
        if not files:
            sys.exit(f"No CSV files found in {target}")
        return pick_file(files)
    if not os.path.isfile(target) or not target.lower().endswith(".csv"):
        sys.exit(f"Not a CSV file: {target}")
    return target


def main() -> None:
    bucket = os.environ.get("BUCKET_NAME") or input("S3 bucket name: ").strip()
    target = os.path.expanduser(sys.argv[1]) if len(sys.argv) > 1 else "."
    path = choose_csv(target)
    if os.path.getsize(path) == 0:
        sys.exit(f"File is empty: {path}")

    default = table_name(path)
    answer = input(f"Table name [{default}]: ").strip()
    table = clean_name(answer) if answer else default
    key = f"data/{table}/{table}.csv"

    upload(path, bucket, key)
    print(f"Uploaded {path} to s3://{bucket}/{key}")
    print("The crawler will start automatically.")


if __name__ == "__main__":
    main()
