from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.schemas.user import Input


class Description(Input):
    type: Literal["offer", "answer"]
    sdp: str = Field(max_length=18000)

    @field_validator("sdp")
    @classmethod
    def audio_only(cls, value):
        tracks = [line.split()[0] for line in value.splitlines() if line.startswith("m=")]
        if tracks != ["m=audio"]:
            raise ValueError("Разрешена одна аудиодорожка")
        return value


class Candidate(Input):
    candidate: str = Field(max_length=2000)
    sdpMid: str | None = Field(default=None, max_length=50)
    sdpMLineIndex: int | None = Field(default=None, ge=0, le=1)
    usernameFragment: str | None = Field(default=None, max_length=120)


class Signal(Input):
    description: Description | None = None
    candidate: Candidate | None = None
    mic: bool | None = None
    ready: Literal[True] | None = None

    @model_validator(mode="after")
    def one_value(self):
        if len(self.model_dump(exclude_none=True)) != 1:
            raise ValueError("Выберите один сигнал")
        return self


class RtcCommand(Input):
    type: Literal["rtc"]
    call_id: UUID | None = None
    signal: Signal

    @model_validator(mode="after")
    def call_for_negotiation(self):
        if (self.signal.description is not None or self.signal.candidate is not None) and not self.call_id:
            raise ValueError("Укажите идентификатор соединения")
        return self
