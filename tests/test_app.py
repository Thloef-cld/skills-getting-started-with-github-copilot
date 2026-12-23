from copy import deepcopy
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

import src.app as app_module


CHESS_CLUB = "Chess Club"
INITIAL_ACTIVITIES = deepcopy(app_module.activities)


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(app_module, "activities", deepcopy(INITIAL_ACTIVITIES))
    return TestClient(app_module.app)


def test_get_activities_returns_activity_data_without_caching(client: TestClient) -> None:
    # Arrange
    expected_participants = INITIAL_ACTIVITIES[CHESS_CLUB]["participants"]

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json()[CHESS_CLUB]["participants"] == expected_participants
    assert response.headers["cache-control"] == "no-store"


def test_signup_adds_participant(client: TestClient) -> None:
    # Arrange
    email = "new-student@mergington.edu"

    # Act
    response = client.post(
        f"/activities/{quote(CHESS_CLUB, safe='')}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for {CHESS_CLUB}"}
    assert email in app_module.activities[CHESS_CLUB]["participants"]


def test_signup_rejects_duplicate_participant(client: TestClient) -> None:
    # Arrange
    email = INITIAL_ACTIVITIES[CHESS_CLUB]["participants"][0]

    # Act
    response = client.post(
        f"/activities/{quote(CHESS_CLUB, safe='')}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 400
    assert email in app_module.activities[CHESS_CLUB]["participants"]


def test_signup_returns_not_found_for_unknown_activity(client: TestClient) -> None:
    # Arrange
    activity_name = "Unknown Club"

    # Act
    response = client.post(
        f"/activities/{quote(activity_name, safe='')}/signup",
        params={"email": "student@mergington.edu"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_requires_email(client: TestClient) -> None:
    # Arrange
    signup_url = f"/activities/{quote(CHESS_CLUB, safe='')}/signup"

    # Act
    response = client.post(signup_url)

    # Assert
    assert response.status_code == 422


def test_remove_participant_unregisters_student(client: TestClient) -> None:
    # Arrange
    email = INITIAL_ACTIVITIES[CHESS_CLUB]["participants"][0]
    removal_url = (
        f"/activities/{quote(CHESS_CLUB, safe='')}"
        f"/participants/{quote(email, safe='')}"
    )

    # Act
    response = client.delete(removal_url)

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Removed {email} from {CHESS_CLUB}"}
    assert email not in app_module.activities[CHESS_CLUB]["participants"]


def test_remove_participant_returns_not_found_for_unknown_activity(
    client: TestClient,
) -> None:
    # Arrange
    activity_name = "Unknown Club"
    removal_url = (
        f"/activities/{quote(activity_name, safe='')}"
        "/participants/student%40mergington.edu"
    )

    # Act
    response = client.delete(removal_url)

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_remove_participant_returns_not_found_for_unregistered_student(
    client: TestClient,
) -> None:
    # Arrange
    email = "unregistered@mergington.edu"
    removal_url = (
        f"/activities/{quote(CHESS_CLUB, safe='')}"
        f"/participants/{quote(email, safe='')}"
    )

    # Act
    response = client.delete(removal_url)

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"


def test_root_redirects_to_static_index(client: TestClient) -> None:
    # Arrange
    root_url = "/"

    # Act
    response = client.get(root_url, follow_redirects=False)

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_static_index_is_served(client: TestClient) -> None:
    # Arrange
    static_index_url = "/static/index.html"

    # Act
    response = client.get(static_index_url)

    # Assert
    assert response.status_code == 200
    assert "Mergington High School Activities" in response.text