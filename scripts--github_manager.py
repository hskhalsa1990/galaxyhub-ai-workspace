#!/usr/bin/env python3
"""GalaxyHub GitHub Manager (terminal). The shell version is modules/github_manager.sh.

Repositories live in $GALAXYHUB_HOME/repos/github. URLs must be http(s), git, ssh or git@host:path,
a leading '-' is refused, and deleting asks first.
"""

import os
import re
import shutil
import subprocess

BASE = os.environ.get("GALAXYHUB_HOME") or os.path.expanduser("~/storage/shared/GalaxyHub")
REPO_DIR = os.path.join(BASE, "repos", "github")

URL_OK = re.compile(r"^(https?://|git://|ssh://)\S+$|^git@\S+:\S+$")


def valid_url(url):
    return bool(URL_OK.match(url))


def repos():
    os.makedirs(REPO_DIR, exist_ok=True)
    return sorted(d for d in os.listdir(REPO_DIR) if os.path.isdir(os.path.join(REPO_DIR, d)))


def ask(prompt):
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        return None


def pause():
    if ask("\nPress Enter...") is None:
        raise SystemExit(0)


def git(*args):
    if not shutil.which("git"):
        print("git is not installed. Run: pkg install git")
        return
    subprocess.run(["git", *args])


def main():
    while True:
        os.system("clear")
        print("=" * 50)
        print("      GalaxyHub GitHub Manager v3")
        print("=" * 50)
        print("1. List Repositories")
        print("2. Clone Repository")
        print("3. Update All")
        print("4. Delete Repository")
        print("0. Exit")

        choice = ask("\nSelect Option: ")
        if choice is None or choice in ("0", "q", "Q"):
            return

        if choice == "1":
            found = repos()
            if found:
                for i, r in enumerate(found, 1):
                    print(f"{i}. {r}")
            else:
                print("No repositories found.")
            pause()

        elif choice == "2":
            url = (ask("Repository URL: ") or "").strip()
            if valid_url(url):
                os.makedirs(REPO_DIR, exist_ok=True)
                # protocol.ext.allow=never blocks the ext:: helper; "--" stops option parsing
                git("-c", "protocol.ext.allow=never", "-C", REPO_DIR, "clone", "--", url)
            else:
                print("Invalid URL. Use https://..., git://..., ssh://... or git@host:path")
            pause()

        elif choice == "3":
            for r in repos():
                print(f"\nUpdating {r}...")
                git("-C", os.path.join(REPO_DIR, r), "pull", "--ff-only")
            pause()

        elif choice == "4":
            found = repos()
            if not found:
                print("No repositories found.")
                pause()
                continue
            for i, r in enumerate(found, 1):
                print(f"{i}. {r}")
            raw = (ask("Delete Number: ") or "").strip()
            if raw.isdigit() and 1 <= int(raw) <= len(found):
                name = found[int(raw) - 1]
                if (ask(f"Delete '{name}' and all its files? (y/N): ") or "").lower() == "y":
                    shutil.rmtree(os.path.join(REPO_DIR, name))
                    print("Repository deleted.")
                else:
                    print("Kept.")
            else:
                print("Invalid selection.")
            pause()

        else:
            print("Invalid option.")
            pause()


if __name__ == "__main__":
    main()
