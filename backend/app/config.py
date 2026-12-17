from pathlib import Path
from secrets import token_urlsafe
from zoneinfo import ZoneInfo
from pydantic_settings import BaseSettings
from sqlalchemy import URL


class Settings(BaseSettings):
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "linia"
    postgres_password: str = "linia-local"
    postgres_db: str = "linia"
    database_url: str = ""
    secret_key: str = ""
    cookie_secure: bool = False
    cors_origins: str = "http://localhost,http://localhost:5173"
    default_timezone: str = "Europe/Moscow"
    room_early_minutes: int = 10
    max_file_mb: int = 10
    access_ttl_minutes: int = 15
    refresh_ttl_days: int = 14
    reminder_interval_seconds: int = 20
    stun_url: str = ""
    turn_url: str = ""
    turn_username: str = ""
    turn_password: str = ""
    upload_dir: Path = Path("app/media/uploads")

    @property
    def db_url(self):
        return self.database_url or URL.create(
            "postgresql+asyncpg", self.postgres_user, self.postgres_password,
            self.postgres_host, self.postgres_port, self.postgres_db,
        )

    @property
    def origins(self):
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def ice_servers(self):
        servers = []
        if self.stun_url:
            servers.append({"urls": self.stun_url})
        if self.turn_url:
            servers.append({"urls": self.turn_url, "username": self.turn_username,
                            "credential": self.turn_password})
        return servers


BOARD_KINDS = ("pencil", "marker", "line", "arrow", "rect", "circle", "text", "image")
BOARD_BACKGROUNDS = ("blank", "grid", "lines", "dots")
IMAGE_FORMATS = ("PNG", "JPEG", "WEBP")
MAX_PDF_PAGES = 100
settings = Settings()
ZoneInfo(settings.default_timezone)
if not settings.secret_key:
    settings.secret_key = token_urlsafe(48)

NOTIFICATION_TEXT = {
    "booking": "Новая запись: {title}",
    "cancellation": "Отменено занятие: {title}",
    "slot_changed": "Время или тема занятия изменены: {title}",
    "slot_deleted": "Слот удалён: {title}",
    "connected": "Добавлена связь с пользователем {title}",
    "direct_message": "Новое сообщение от {title}",
    "homework_new": "Новое домашнее задание: {title}",
    "homework_reviewed": "Проверено домашнее задание: {title}",
    "reminder": "Занятие в ближайший час: {title}",
    "lesson_started": "Занятие началось: {title}",
}
