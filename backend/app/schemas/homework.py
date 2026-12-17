from pydantic import Field

from app.schemas.user import Input


class Review(Input):
    passed: bool
    grade: int = Field(ge=1, le=5)
    comment: str = Field(max_length=2000)
