import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import get_db
from app.main import app


def login(client, username):
    data = {"username": username, "password": "test-password"}
    assert client.post("/auth/register", json=data).status_code == 201
    token = client.post("/auth/login", data=data).json()["access_token"]
    client.headers["Authorization"] = "Bearer " + token


@pytest.fixture
def client(tmp_path):
    url = "sqlite:///" + (tmp_path / "test.db").as_posix()
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"],
                   env={**os.environ, "DATABASE_URL": url}, check=True)
    engine = create_engine(url)
    factory = sessionmaker(engine, expire_on_commit=False)

    def test_db():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = test_db
    try:
        with TestClient(app) as api:
            login(api, "alice")
            yield api
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_create_session(client):
    result = client.post("/chat/sessions")
    assert result.status_code == 201
    assert result.json()["id"] > 0
    assert result.json()["user_id"] == 1


def test_dialog(client):
    session = client.post("/chat/sessions").json()
    path = f"/chat/sessions/{session['id']}/messages"
    assert client.post(path, json={"content": "   "}).status_code == 422
    result = client.post(path, json={"content": "Как оплатить?"})
    assert result.status_code == 201
    pair = result.json()
    history = client.get(path).json()
    assert history == [pair["user_message"], pair["bot_message"]]
    assert [line["role"] for line in history] == ["user", "assistant"]
    assert history[0]["content"] == "Как оплатить?"
    assert "картой" in history[1]["content"]
    assert client.delete(path).status_code == 204
    assert client.get(path).json() == []


def test_private_history(client):
    session = client.post("/chat/sessions").json()
    path = f"/chat/sessions/{session['id']}/messages"
    del client.headers["Authorization"]
    assert client.get(path).status_code == 401
    login(client, "bob")
    assert client.get(path).status_code == 404
    assert client.post(path, json={"content": "Привет"}).status_code == 404
    assert client.delete(path).status_code == 404
    assert client.get("/chat/sessions/0/messages").status_code == 422
