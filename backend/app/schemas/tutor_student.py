from typing import Annotated, Literal

from pydantic import StringConstraints

from app.schemas.user import Input, Name


class ConnectionUpdate(Input):
    status: Literal["active", "paused"] | None = None
    subject: Name | None = None


class NoteCreate(Input):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=3000)]
