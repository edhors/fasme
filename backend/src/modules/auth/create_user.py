"""Create a user. Run from backend/src:  python -m modules.auth.create_user <user_id>"""
import getpass
import sys

from core.config import settings
from modules.auth.user_store import UserExistsError, UserStore


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python -m modules.auth.create_user <user_id>")
        return 2
    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Repeat password: "):
        print("Passwords do not match")
        return 1
    try:
        UserStore(settings.auth_db_path).create_user(sys.argv[1], password)
    except (ValueError, UserExistsError) as exc:
        print(f"Error: {exc}")
        return 1
    print(f"User '{sys.argv[1]}' created in {settings.auth_db_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
