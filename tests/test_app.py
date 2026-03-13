import copy
import pytest
from fastapi.testclient import TestClient
from src.app import app, activities


@pytest.fixture(autouse=True)
def reset_activities():
    """Snapshot and restore the activities dict so tests don't leak state."""
    original = copy.deepcopy(activities)
    yield
    activities.clear()
    activities.update(original)


client = TestClient(app)


# ── GET / ────────────────────────────────────────────────────────────────────

class TestRootRedirect:
    def test_root_redirects_to_index(self):
        # Arrange — nothing to set up

        # Act
        response = client.get("/", follow_redirects=False)

        # Assert
        assert response.status_code == 307
        assert response.headers["location"] == "/static/index.html"


# ── GET /activities ──────────────────────────────────────────────────────────

class TestGetActivities:
    def test_returns_all_activities(self):
        # Arrange
        expected_names = set(activities.keys())

        # Act
        response = client.get("/activities")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert set(data.keys()) == expected_names

    def test_activity_has_required_fields(self):
        # Arrange
        required_keys = {"description", "schedule", "max_participants", "participants"}

        # Act
        response = client.get("/activities")

        # Assert
        for name, details in response.json().items():
            assert required_keys.issubset(details.keys()), f"{name} missing keys"


# ── POST /activities/{name}/signup ───────────────────────────────────────────

class TestSignup:
    def test_signup_success(self):
        # Arrange
        activity_name = "Chess Club"
        new_email = "newstudent@mergington.edu"

        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": new_email},
        )

        # Assert
        assert response.status_code == 200
        assert new_email in activities[activity_name]["participants"]

    def test_signup_activity_not_found(self):
        # Arrange
        fake_activity = "Underwater Basket Weaving"

        # Act
        response = client.post(
            f"/activities/{fake_activity}/signup",
            params={"email": "someone@mergington.edu"},
        )

        # Assert
        assert response.status_code == 404
        assert response.json()["detail"] == "Activity not found"

    def test_signup_duplicate(self):
        # Arrange — use an email already in the participants list
        activity_name = "Chess Club"
        existing_email = activities[activity_name]["participants"][0]

        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": existing_email},
        )

        # Assert
        assert response.status_code == 400
        assert "already signed up" in response.json()["detail"].lower()


# ── DELETE /activities/{name}/signup ─────────────────────────────────────────

class TestUnregister:
    def test_unregister_success(self):
        # Arrange
        activity_name = "Chess Club"
        existing_email = activities[activity_name]["participants"][0]

        # Act
        response = client.request(
            "DELETE",
            f"/activities/{activity_name}/signup",
            params={"email": existing_email},
        )

        # Assert
        assert response.status_code == 200
        assert existing_email not in activities[activity_name]["participants"]

    def test_unregister_activity_not_found(self):
        # Arrange
        fake_activity = "Underwater Basket Weaving"

        # Act
        response = client.request(
            "DELETE",
            f"/activities/{fake_activity}/signup",
            params={"email": "someone@mergington.edu"},
        )

        # Assert
        assert response.status_code == 404
        assert response.json()["detail"] == "Activity not found"

    def test_unregister_not_signed_up(self):
        # Arrange
        activity_name = "Chess Club"
        unknown_email = "nobody@mergington.edu"

        # Act
        response = client.request(
            "DELETE",
            f"/activities/{activity_name}/signup",
            params={"email": unknown_email},
        )

        # Assert
        assert response.status_code == 400
        assert "not signed up" in response.json()["detail"].lower()
