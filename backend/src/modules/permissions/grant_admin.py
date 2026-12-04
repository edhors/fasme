"""Grant platform admin. Run from backend/src:  python -m modules.permissions.grant_admin <user_id>"""
import sys

from core.config import settings
from core.spice import build_spice_client
from modules.permissions.access_guard_writer import AccessGuardWriter


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python -m modules.permissions.grant_admin <user_id>")
        return 2
    AccessGuardWriter().write_platform_admins([sys.argv[1]], build_spice_client(settings))
    print(f"'{sys.argv[1]}' is now a platform admin")
    return 0


if __name__ == "__main__":
    sys.exit(main())
