from typing import Annotated

from pydantic import StringConstraints

# Ids that end up in SpiceDB: trimmed, and never empty or whitespace-only.
NonBlankStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

# SpiceDB's object id alphabet. Anything else would be rejected only after indexing.
ObjectId = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=128,
        pattern=r"^[a-zA-Z0-9/_|\-=+]+$",
    ),
]
