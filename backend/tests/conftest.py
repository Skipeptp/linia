from dataclasses import dataclass
from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

from app.config import settings
from app.core.security import ACCESS, REFRESH, now
from app.database import Session
from app.main import app
from app.models import Lesson, LessonParticipant, Slot

PASSWORD = "Linia-test-2026"


@dataclass
class Account:
    data: dict
    access: str
    refresh: str

    @property
    def headers(self):
        return {"Cookie": f"{ACCESS}={self.access}"}

    @property
    def id(self):
        return self.data["id"]


class Project:
    def __init__(self, client):
        self.client = client

    def request(self, method, path, account=None, **options):
        headers = options.pop("headers", account.headers if account else {"Cookie": ""})
        return self.client.request(method, "/api/v1" + path, headers=headers, **options)

    def register(self, role="student"):
        data = {"email": f"test-{uuid4().hex}@example.com", "password": PASSWORD,
                "role": role, "first_name": "Аня" if role == "student" else "Елена", "last_name": "Петрова"}
        response = self.request("POST", "/auth/register", json=data)
        assert response.status_code == 201, response.text
        return Account(response.json(), response.cookies[ACCESS], response.cookies[REFRESH])

    def link(self, tutor, student):
        response = self.request("POST", "/users/link", student, json={"code": tutor.data["code"]})
        assert response.status_code == 200, response.text
        return response.json()

    def create_slot(self, tutor, start=None, **extra):
        start = start or now() + timedelta(days=1)
        end = start + timedelta(hours=1)
        values = {"start": start.isoformat(), "end": end.isoformat(), "topic": "Уравнения", **extra}
        return self.request("POST", "/slots", tutor, json=values)

    def live(self, tutor, student, start=None):
        async def create():
            async with Session() as db:
                beginning = start or now() - timedelta(minutes=1)
                end = beginning + timedelta(hours=1)
                slot = Slot(tutor_id=tutor.id, start_at=beginning, end_at=end, topic="Занятие")
                db.add(slot)
                await db.flush()
                lesson = Lesson(slot_id=slot.id, tutor_id=tutor.id, start_at=beginning, end_at=end,
                                booked_at=beginning - timedelta(days=1), topic="Занятие",
                                participants=[LessonParticipant(user_id=student.id)])
                db.add(lesson)
                await db.commit()
                return lesson.id
        return self.client.portal.call(create)

    def room(self, account, lesson_id):
        return self.client.websocket_connect(f"/ws/room/{lesson_id}", headers=account.headers)

    def feed(self, account):
        return self.client.websocket_connect("/ws/user", headers=account.headers)


@pytest.fixture
def project(tmp_path, monkeypatch):
    database = make_url(settings.db_url).database or ""
    if not database.endswith("_test"):
        pytest.fail("Запускайте проверки в отдельной БД с суффиксом _test")
    monkeypatch.setattr(settings, "upload_dir", tmp_path)
    with TestClient(app) as client:
        yield Project(client)
