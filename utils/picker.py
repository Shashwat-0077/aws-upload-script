"""Let the user choose a file, with fzf or by number."""

import shutil
import subprocess
import sys


def pick_file(files: list[str]) -> str:
    if shutil.which("fzf"):
        result = subprocess.run(
            [
                "fzf",
                "--prompt=CSV> ",
                "--height=50%",
                "--reverse",
                "--preview=head -n 10 {}",
            ],
            input="\n".join(files),
            stdout=subprocess.PIPE,
            text=True,
            check=False,  # non-zero just means the user cancelled
        )
        if result.returncode != 0:
            sys.exit("Cancelled.")
        return result.stdout.rstrip("\n")

    for number, file in enumerate(files, 1):
        print(f"{number}. {file}")
    while True:
        choice = input("File number (q to quit): ").strip()
        if choice.lower() == "q":
            sys.exit("Cancelled.")
        if choice.isdecimal() and 1 <= int(choice) <= len(files):
            return files[int(choice) - 1]
        print("Invalid number.")
