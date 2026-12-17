from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class Register(Login):
    password: Password
    first_name: Name
    last_name: Name
    role: Literal["tutor", "student"]


class PasswordChange(Input):
    current_password: Password
    new_password: Password


class ProfileUpdate(Input):
    first_name: Name | None = None
    last_name: Name | None = None
    email: EmailStr | None = None
    timezone: str | None = Field(default=None, max_length=100)
    subjects: list[Name] | None = Field(default=None, max_length=20)
    bio: str | None = Field(default=None, max_length=1000)
    grade: int | None = Field(default=None, ge=1, le=11)

    @field_validator("timezone")
    @classmethod
    def validate_zone(cls, value):
        if value is not None:
            try:
                ZoneInfo(value)
            except (ValueError, ZoneInfoNotFoundError):
                raise ValueError("Выберите часовой пояс IANA") from None
        return value


class LinkCode(Input):
    code: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Z0-9]{8}$")]
