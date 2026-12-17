from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, StringConstraints, field_validator, model_validator

from app.config import BOARD_BACKGROUNDS, BOARD_KINDS
from app.schemas.user import Input

Axis = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]


class Element(Input):
    id: UUID
    kind: str
    points: list[tuple[Axis, Axis]] = Field(min_length=1, max_length=2000)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    width: int = Field(ge=1, le=96)
    text: str | None = Field(default=None, max_length=2000)
    file_id: int | None = Field(default=None, ge=1)
    page: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def check_shape(self):
        if self.kind not in BOARD_KINDS:
            raise ValueError("Неизвестный инструмент")
        if self.kind == "text" and (len(self.points) != 1 or not self.text or not self.text.strip()):
            raise ValueError("Введите текст")
        if self.kind in {"image", "line", "arrow", "rect", "circle"} and len(self.points) != 2:
            raise ValueError("Укажите две точки")
        if self.kind == "image" and self.file_id is None:
            raise ValueError("Выберите файл")
        if self.kind != "image" and (self.file_id is not None or self.page is not None):
            raise ValueError("Файл можно вставить как изображение")
        return self


class BoardCommand(Input):
    type: Literal["board"]
    op_id: UUID
    action: Literal["add", "update", "remove", "undo", "redo", "clear", "background"]
    element: Element | None = None
    element_id: UUID | None = None
    background: str | None = None

    @field_validator("background")
    @classmethod
    def check_background(cls, value):
        if value is not None and value not in BOARD_BACKGROUNDS:
            raise ValueError("Фон не найден")
        return value


class ChatCommand(Input):
    type: Literal["chat.send"]
    op_id: UUID
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
