def register(client):
    response = client.post(
        "/auth/register",
        json={"email": "settings@example.com", "password": "password123", "timezone": "Pacific/Auckland"},
    )
    return response.json()["auth_token"]


def test_update_profile_timezone(client):
    token = register(client)
    response = client.patch(
        "/auth/me",
        json={"timezone": "America/Los_Angeles"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["timezone"] == "America/Los_Angeles"


def test_update_notification_preferences_round_trip(client):
    token = register(client)
    response = client.patch(
        "/notification-preferences",
        json={
            "push_enabled": True,
            "quiet_hours_start": "22:00:00",
            "quiet_hours_end": "07:00:00",
            "retry_enabled": False,
            "max_retries_per_task": 0,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200

    prefs = client.get("/notification-preferences", headers={"Authorization": f"Bearer {token}"}).json()
    assert prefs["push_enabled"] is True
    assert prefs["quiet_hours_start"] == "22:00:00"
    assert prefs["quiet_hours_end"] == "07:00:00"
    assert prefs["retry_enabled"] is False
    assert prefs["max_retries_per_task"] == 0
