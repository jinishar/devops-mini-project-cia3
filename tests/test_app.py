import pytest

from app.main import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_index(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "version" in res.get_json()


def test_health_and_ready(client):
    assert client.get("/health").get_json() == {"status": "ok"}
    assert client.get("/ready").status_code == 200


def test_task_crud(client):
    res = client.post("/api/tasks", json={"title": "Write Dockerfile"})
    assert res.status_code == 201
    task_id = res.get_json()["id"]

    assert len(client.get("/api/tasks").get_json()) == 1

    res = client.put(f"/api/tasks/{task_id}", json={"done": True})
    assert res.get_json()["done"] is True

    assert client.delete(f"/api/tasks/{task_id}").status_code == 204
    assert client.delete(f"/api/tasks/{task_id}").status_code == 404


def test_create_task_validation(client):
    assert client.post("/api/tasks", json={}).status_code == 400


def test_metrics_exposed(client):
    client.get("/health")
    res = client.get("/metrics")
    assert res.status_code == 200
    assert b"app_requests_total" in res.data
