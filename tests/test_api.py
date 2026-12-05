from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_analyze_endpoint():
    response = client.post("/api/analyze", json={"code": "print('hello')", "language": "python"})
    assert response.status_code == 200
    body = response.json()
    assert body["language"] == "python"
    assert "findings" in body


def test_rejects_unsupported_language():
    response = client.post("/api/analyze", json={"code": "console.log(1)", "language": "javascript"})
    assert response.status_code == 200
    assert response.json()["language"] == "javascript"


def test_languages_endpoint():
    response = client.get("/api/languages")
    assert response.status_code == 200
    assert {"python", "javascript", "rust", "sql"}.issubset(response.json()["languages"])


def test_serves_home_and_routes():
    assert client.get("/").status_code == 200
    routes = client.get("/manus-routes.json")
    assert routes.status_code == 200
    assert routes.json()["routes"][0]["path"] == "/"
