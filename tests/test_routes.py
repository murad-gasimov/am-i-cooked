import pytest

from src.app import app as flask_app
from src.store import CourseStore


@pytest.fixture(autouse=True)
def fresh_store():
    """Reset the shared CourseStore singleton before and after each test."""
    store = CourseStore.get_instance()
    store.reset()
    yield store
    store.reset()


@pytest.fixture
def client():
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as c:
        yield c


def test_home_page_renders(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Software Engineering (UE606)" in resp.data


def test_health_returns_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "service": "am-i-cooked"}


def test_list_courses_returns_seed_data(client):
    resp = client.get("/courses")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["summary"]["total"] == 3
    assert len(body["courses"]) == 3


def test_create_course_json_valid(client):
    resp = client.post("/courses", json={"name": "Physics", "system": "gpa", "score": 3.5})
    assert resp.status_code == 201
    entry = resp.get_json()
    assert entry["id"] == 4
    assert entry["name"] == "Physics"
    assert entry["level"] == "safe"
    assert client.get("/courses").get_json()["summary"]["total"] == 4


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "system": "french", "score": 12},
        {"name": "X", "system": "french"},
        {"name": "X", "system": "french", "score": "abc"},
        {"name": "X", "system": "french", "score": 25},
        {"name": "X", "system": "ects", "score": 12},
    ],
)
def test_create_course_json_invalid(client, payload):
    resp = client.post("/courses", json=payload)
    assert resp.status_code == 400
    assert "error" in resp.get_json()
    assert client.get("/courses").get_json()["summary"]["total"] == 3


def test_create_course_form_valid_redirects_to_view(client):
    resp = client.post("/courses", data={"name": "Chemistry", "system": "french", "score": "11"})
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/courses/4/view")


def test_create_course_form_invalid_redirects_home_with_error(client):
    resp = client.post("/courses", data={"name": "", "system": "french", "score": "11"})
    assert resp.status_code == 302
    assert "error=" in resp.headers["Location"]


def test_store_isolated_between_tests(client):
    assert client.get("/courses").get_json()["summary"]["total"] == 3


def test_api_evaluate_valid(client):
    resp = client.post("/api/evaluate", json={"system": "percent", "score": 45, "remaining_weight": 40})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["level"] == "warn"
    assert body["needed_on_final"] == 57.5


@pytest.mark.parametrize(
    "payload",
    [{}, {"system": "percent", "score": 150}, {"system": "nope", "score": 10}],
)
def test_api_evaluate_invalid(client, payload):
    resp = client.post("/api/evaluate", json=payload)
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_get_course_found(client):
    resp = client.get("/courses/1")
    assert resp.status_code == 200
    assert resp.get_json()["name"] == "Software Engineering (UE606)"


def test_get_course_not_found(client):
    resp = client.get("/courses/999")
    assert resp.status_code == 404
    assert resp.get_json() == {"error": "Course not found"}


def test_view_course_found(client):
    resp = client.get("/courses/1/view")
    assert resp.status_code == 200
    assert b"Software Engineering (UE606)" in resp.data


def test_view_course_not_found(client):
    resp = client.get("/courses/999/view")
    assert resp.status_code == 404
    assert b"Course not found." in resp.data


def test_delete_course(client):
    resp = client.post("/courses/1/delete", json={})
    assert resp.status_code == 200
    assert client.get("/courses/1").status_code == 404
    assert client.post("/courses/1/delete", json={}).status_code == 404


@pytest.mark.parametrize(
    "system,score,level",
    [("french", "15", "safe"), ("percent", "55", "pass"), ("gpa", "1.6", "warn"), ("FRENCH", "5", "cooked")],
)
def test_verdict_json_valid_scales(client, system, score, level):
    resp = client.get(f"/verdict/{system}/{score}?format=json")
    assert resp.status_code == 200
    assert resp.get_json()["level"] == level


def test_verdict_html_valid(client):
    resp = client.get("/verdict/french/12")
    assert resp.status_code == 200
    assert resp.content_type.startswith("text/html")


def test_verdict_with_remaining_weight(client):
    resp = client.get("/verdict/french/8?remaining_weight=50&format=json")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["remaining_weight"] == 50.0
    assert body["needed_on_final"] == 12.0
    assert body["impossible"] is False


@pytest.mark.parametrize(
    "path",
    [
        "/verdict/invalid/99",
        "/verdict/french/abc",
        "/verdict/french/25",
        "/verdict/gpa/3?remaining_weight=150",
    ],
)
def test_verdict_invalid_returns_400(client, path):
    assert client.get(path).status_code == 400
    sep = "&" if "?" in path else "?"
    resp = client.get(f"{path}{sep}format=json")
    assert resp.status_code == 400
    assert "error" in resp.get_json()
