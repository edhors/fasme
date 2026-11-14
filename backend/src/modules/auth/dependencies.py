from fastapi import Header, HTTPException


def get_current_user_id(x_user_id: str | None = Header(default=None)) -> str:
    # TODO(auth): placeholder until JWT auth lands (plan task 1.3).
    # The user id must come from a verified token, never a client header.
    if not x_user_id:
        raise HTTPException(status_code=401, detail="Missing X-User-Id header")
    return x_user_id
