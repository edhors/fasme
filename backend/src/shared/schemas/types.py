from typing import Annotated

from pydantic import StringConstraints

# Ids that end up in SpiceDB: trimmed, and never empty or whitespace-only.
NonBlankStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
