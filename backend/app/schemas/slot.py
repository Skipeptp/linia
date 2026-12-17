from typing import Annotated

from pydantic import AwareDatetime, StringConstraints

from app.schemas.user import Input

Topic = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class SlotCreate(Input):
    start: AwareDatetime
    end: AwareDatetime
    topic: Topic


class SlotUpdate(Input):
    start: AwareDatetime | None = None
    end: AwareDatetime | None = None
    topic: Topic | None = None
