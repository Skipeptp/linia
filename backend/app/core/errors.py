from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def fail(status: int, message: str):
    raise HTTPException(status, message)


async def validation_error(request: Request, exception: RequestValidationError):
    fields = {}
    for error in exception.errors():
        name = str(error["loc"][1] if len(error["loc"]) > 1 else error["loc"][0])
        if name == "email":
            message = "Введите корректный email"
        elif error["type"] == "missing":
            message = "Заполните поле"
        elif error["type"] == "string_too_short":
            message = f"Минимум {error['ctx']['min_length']} символов"
        elif error["type"] == "string_too_long":
            message = f"Максимум {error['ctx']['max_length']} символов"
        else:
            message = "Проверьте значение"
        fields[name] = message
    return JSONResponse({"detail": "Проверьте поля формы", "fields": fields}, status_code=422)
