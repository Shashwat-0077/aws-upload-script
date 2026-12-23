"""Reset the project to a fresh state."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PATTERNS = [
    ".env",
    ".venv",
    "infra/.terraform",
    "infra/build",
    "infra/*.tfstate*",
    "infra/terraform.tfstate.d",
    "scripts/**/__pycache__",
    "utils/__pycache__",
    "lambda/__pycache__",
    ".ruff_cache",
]


def has_real_aws_resources() -> bool:
    """LocalStack uses account 000000000000. Any other ID means real AWS."""
    # skip .backup files: they still list resources after a destroy
    states = [
        *ROOT.glob("infra/*.tfstate"),
        *ROOT.glob("infra/terraform.tfstate.d/*/*.tfstate"),
    ]
    for state in states:
        accounts = re.findall(
            r"arn:aws:[a-z0-9-]*:[a-z0-9-]*:(\d{12}):", state.read_text()
        )
        if any(account != "000000000000" for account in accounts):
            return True
    return False


def main() -> None:
    if has_real_aws_resources():
        sys.exit("State has real AWS resources. Run 'uv run main.py down --aws' first.")

    targets = [path for pattern in PATTERNS for path in ROOT.glob(pattern)]

    print("This will:")
    print("  - remove the LocalStack container and all its data")
    for path in targets:
        print(f"  - delete {path.relative_to(ROOT)}")

    if input("Type 'reset' to continue: ").strip() != "reset":
        sys.exit("Cancelled.")

    # compose refuses to run without a token value, even to shut down
    env = {**os.environ}
    env.setdefault("LOCALSTACK_AUTH_TOKEN", "dummy")
    result = subprocess.run(
        ["docker", "compose", "down", "-v"], cwd=ROOT, env=env, check=False
    )
    if result.returncode != 0:
        sys.exit("Could not stop LocalStack. Nothing was deleted.")

    for path in targets:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)

    print("Project reset.")


if __name__ == "__main__":
    main()
