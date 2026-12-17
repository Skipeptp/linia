from typing import Annotated

from pydantic import StringConstraints

from app.schemas.user import Input


class DirectCreate(Input):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
