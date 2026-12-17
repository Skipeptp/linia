from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import BytesIO
from types import SimpleNamespace
from uuid import uuid4

import jwt
import pytest
from PIL import Image
from starlette.websockets import WebSocketDisconnect

from app.config import settings
from app.core.security import ACCESS, REFRESH, now
from app.services.lesson import can_enter
from conftest import PASSWORD


def png():
    output = BytesIO()
    Image.new("RGB", (18, 18), "white").save(output, "PNG")
    return output.getvalue()


def test_registration_login_and_token_rotation(project):
    tutor = project.register("tutor")
    assert project.request("GET", "/users/me", tutor).json()["role"] == "tutor"
    assert project.request("POST", "/auth/login", json={"email": tutor.data["email"], "password": "ошибка"}).status_code == 401
    logged = project.request("POST", "/auth/login", json={"email": tutor.data["email"], "password": PASSWORD})
    assert logged.status_code == 200
    claims = jwt.decode(logged.cookies[ACCESS], settings.secret_key, algorithms=["HS256"])
    old = jwt.encode({**claims, "exp": 1}, settings.secret_key, algorithm="HS256")
    assert project.request("GET", "/users/me", headers={"Cookie": f"{ACCESS}={old}"}).status_code == 401
    refresh_header = {"Cookie": f"{REFRESH}={logged.cookies[REFRESH]}"}
    refreshed = project.request("POST", "/auth/refresh", headers=refresh_header)
    assert refreshed.status_code == 200
    assert project.request("POST", "/auth/refresh", headers=refresh_header).status_code == 401
    assert project.request("POST", "/auth/logout", headers={"Cookie": f"{ACCESS}={refreshed.cookies[ACCESS]}"}).status_code == 204
    assert project.request("GET", "/users/me", headers={"Cookie": f"{ACCESS}={refreshed.cookies[ACCESS]}"}).status_code == 401


def test_link_in_each_direction_and_profile_scope(project):
    tutor, student, other = project.register("tutor"), project.register(), project.register()
    link = project.link(tutor, student)
    same = project.request("POST", "/users/link", tutor, json={"code": student.data["code"]})
    assert same.json() == link
    assert project.request("POST", "/users/link", tutor, json={"code": "00000000"}).status_code == 404
    assert project.request("GET", "/users/connections/" + str(link["id"]), other).status_code == 404
    uploaded = project.request("POST", "/users/me/avatar", student, files={"file": ("profile.png", png(), "image/png")})
    assert uploaded.status_code == 200
    path = uploaded.json()["avatar_url"].removeprefix("/api/v1")
    assert project.request("GET", path, other).status_code == 404
    assert project.request("GET", path, tutor).is_success


def test_slot_overlap_adjacent_and_edit(project):
    tutor = project.register("tutor")
    time = now() + timedelta(days=2)
    assert project.create_slot(tutor, time).status_code == 201
    assert project.create_slot(tutor, time + timedelta(minutes=30)).status_code == 409
    adjacent = project.create_slot(tutor, time + timedelta(hours=1))
    assert adjacent.status_code == 201
    assert project.request("PATCH", f"/slots/{adjacent.json()['id']}", tutor,
                           json={"start": (time + timedelta(minutes=59)).isoformat()}).status_code == 409


def test_concurrent_booking_cancel_and_rebook(project):
    tutor, first, second = project.register("tutor"), project.register(), project.register()
    for student in (first, second):
        project.link(tutor, student)
    slot = project.create_slot(tutor).json()["id"]

    def book(account):
        return project.request("POST", f"/slots/{slot}/book", account)

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(book, [first, second]))
    assert sorted(result.status_code for result in results) == [201, 409]
    winner = next(response.json() for response in results if response.status_code == 201)
    loser = second if winner["student_id"] == first.id else first
    assert project.request("POST", f"/lessons/{winner['id']}/cancel", tutor).json()["status"] == "cancelled"
    assert book(loser).status_code == 201


def test_room_window_and_private_access(project):
    tutor, student, other = project.register("tutor"), project.register(), project.register()
    lesson_id = project.live(tutor, student, now() + timedelta(minutes=20))
    for account, code in ((student, 4409), (other, 4403)):
        with project.room(account, lesson_id) as room, pytest.raises(WebSocketDisconnect) as error:
            room.receive_json()
        assert error.value.code == code
    starts = now()
    lesson = SimpleNamespace(start_at=starts, end_at=starts + timedelta(hours=1), status="planned")
    assert not can_enter(lesson, starts - timedelta(minutes=11))
    assert can_enter(lesson, starts - timedelta(minutes=10))
    assert not can_enter(lesson, lesson.end_at)


def test_board_delivery_and_idempotent_reconnect(project):
    tutor, student = project.register("tutor"), project.register()
    lesson = project.live(tutor, student)
    data = {"type": "board", "op_id": str(uuid4()), "action": "add",
            "element": {"id": str(uuid4()), "kind": "line", "points": [[.1, .2], [.4, .5]],
                        "width": 4, "color": "#38664c"}}
    with project.room(tutor, lesson) as one, project.room(student, lesson) as two:
        assert one.receive_json()["type"] == two.receive_json()["type"] == "snapshot"
        one.send_json(data)
        assert one.receive_json() == two.receive_json()
        one.send_json(data)
        assert one.receive_json()["revision"] == two.receive_json()["revision"] == 1
    with project.room(student, lesson) as two:
        assert two.receive_json()["elements"] == [data["element"]]


def test_room_file_scope(project):
    tutor, student, outside = project.register("tutor"), project.register(), project.register()
    lesson = project.live(tutor, student)
    result = project.request("POST", f"/lessons/{lesson}/files", student,
                             files={"file": ("draw.png", png(), "image/png")})
    assert result.status_code == 201
    file_id = result.json()["id"]
    assert project.request("GET", f"/files/{file_id}", student).is_success
    assert project.request("GET", f"/files/{file_id}", outside).status_code == 404
    assert project.request("GET", f"/files/{file_id}", tutor).status_code == 404
    with project.room(student, lesson) as room:
        room.receive_json()
        room.send_json({"type": "board", "op_id": str(uuid4()), "action": "add",
                        "element": {"id": str(uuid4()), "kind": "image", "points": [[.1, .1], [.5, .5]],
                                    "file_id": file_id, "width": 4, "color": "#38664c"}})
        assert room.receive_json()["type"] == "board.state"
        assert project.request("GET", f"/files/{file_id}", tutor).content.startswith(b"\x89PNG")


def test_complete_once_and_readonly_history(project):
    tutor, student, other = project.register("tutor"), project.register(), project.register()
    project.link(tutor, student)
    package = project.request("POST", "/subscriptions", tutor,
                              json={"title": "Пакет", "price": 3000, "lessons": 3}).json()
    payload = {"subscription_id": package["id"], "request_id": str(uuid4())}
    assert project.request("POST", "/payments/mock", student, json=payload).json()["balance"] == 3
    assert project.request("POST", "/payments/mock", student, json=payload).json()["balance"] == 3
    lesson = project.live(tutor, student)

    def complete(_):
        return project.request("POST", f"/lessons/{lesson}/complete", tutor)

    with ThreadPoolExecutor(2) as pool:
        responses = list(pool.map(complete, range(2)))
    assert all(result.status_code == 200 for result in responses)
    assert [result.json()["balance"] for result in responses] == [2, 2]
    assert project.request("GET", "/subscriptions", student).json()["balances"][0]["balance"] == 2
    for account in (tutor, student):
        history = project.request("GET", "/lessons/history", account, params={"status": "completed"}).json()
        assert history["items"][0]["id"] == lesson
        assert history["summary"]["completed"] == 1
        assert project.request("GET", f"/lessons/{lesson}/board", account).is_success
    assert project.request("GET", f"/lessons/{lesson}/board", other).status_code == 404
    assert project.request("POST", f"/lessons/{lesson}/files", student, files={"file": ("x.png", png())}).status_code == 409
    assert project.request("GET", "/lessons/history.csv", tutor).content.startswith(b"\xef\xbb\xbf")


def test_homework_file_only_response_and_review(project):
    tutor, student, outsider = project.register("tutor"), project.register(), project.register()
    project.link(tutor, student)
    assignment = project.request("POST", "/homeworks", tutor, data={"student_id": student.id, "title": "Дроби",
                                 "text": "Решить пример", "due_at": (now() + timedelta(days=1)).isoformat()},
                                 files={"files": ("task.png", png(), "image/png")})
    assert assignment.status_code == 201
    path = f"/homeworks/{assignment.json()['id']}"
    response = project.request("POST", path + "/submission", student, files={"files": ("answer.png", png(), "image/png")})
    answer = response.json()["submission"]
    assert answer["text"] == "" and answer["files"]
    assert project.request("GET", "/files/" + str(answer["files"][0]["id"]), outsider).status_code == 404
    assert project.request("POST", path + "/review", tutor, json={"passed": True, "grade": 5, "comment": "Верно"}).is_success
    assert project.request("GET", "/homeworks", student).json()["items"][0]["submission"]["grade"] == 5


def test_direct_chat_outside_room_and_unread(project):
    tutor, student, other = project.register("tutor"), project.register(), project.register()
    relation = project.link(tutor, student)
    path = f"/chat/dialogs/{student.id}"
    assert project.request("POST", f"/chat/dialogs/{tutor.id}", other, json={"text": "Привет"}).status_code == 404
    with project.feed(student) as stream:
        assert stream.receive_json()["type"] == "ready"
        assert project.request("POST", path, tutor, json={"text": "Привет"}).status_code == 201
        notification = stream.receive_json()
        assert notification["item"]["kind"] == "direct_message"
        assert stream.receive_json()["item"]["text"] == "Привет"
    assert project.request("GET", "/chat/dialogs", student).json()["items"][0]["unread"] == 1
    assert project.request("POST", f"/chat/dialogs/{tutor.id}/read", student).json()["unread"] == 0
    assert project.request("POST", "/users/connections/" + str(relation["id"]) + "/notes", tutor,
                           json={"text": "Приватная заметка"}).status_code == 201
    assert "notes" not in project.request("GET", "/users/connections/" + str(relation["id"]), student).json()
