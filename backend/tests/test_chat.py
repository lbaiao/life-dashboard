def register(client):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "password123", "timezone": "Pacific/Auckland"},
    )
    return response.json()["auth_token"]


def test_chat_creates_recurring_task(client):
    token = register(client)
    response = client.post(
        "/chat/message",
        json={"message": "Remind me to buy groceries every Saturday morning"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["action_result"]["intent"] == "create_recurring_task"
    assert data["action_result"]["created_template_id"] is not None
    assert "Saturday" in data["assistant_message"]


def test_chat_answers_today_summary(client):
    token = register(client)
    client.post(
        "/chat/message",
        json={"message": "Remind me to file tax receipt"},
        headers={"Authorization": f"Bearer {token}"},
    )
    response = client.post(
        "/chat/message",
        json={"message": "What do I need to do today?"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert "Today:" in response.json()["assistant_message"]
