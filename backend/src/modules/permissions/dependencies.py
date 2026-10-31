from functools import lru_cache

from modules.permissions.access_guard_writer import AccessGuardWriter


@lru_cache
def get_access_writer() -> AccessGuardWriter:
    return AccessGuardWriter()
