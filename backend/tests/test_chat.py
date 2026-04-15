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


def test_chat_creates_goal(client):
    token = register(client)
    response = client.post(
        "/chat/message",
        json={"message": "Create goal read more books"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["action_result"]["intent"] == "create_goal"
    assert data["action_result"]["created_goal_id"] is not None


def test_chat_updates_template_priority(client):
    token = register(client)
    create_response = client.post(
        "/chat/message",
        json={"message": "Remind me to buy groceries every Saturday morning"},
        headers={"Authorization": f"Bearer {token}"},
    )
    template_id = create_response.json()["action_result"]["created_template_id"]
    response = client.post(
        "/chat/message",
        json={"message": "Set buy groceries to high priority"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["action_result"]["intent"] == "update_task_template"
    assert data["action_result"]["created_template_id"] == template_id


def test_chat_clarifies_when_target_missing(client):
    token = register(client)
    response = client.post(
        "/chat/message",
        json={"message": "pause"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["action_result"]["intent"] == "unknown"
    assert "Which task or template" in data["assistant_message"]


def test_chat_marks_task_complete_by_reference(client):
    token = register(client)
    client.post(
        "/chat/message",
        json={"message": "Remind me to file tax receipt"},
        headers={"Authorization": f"Bearer {token}"},
    )
    response = client.post(
        "/chat/message",
        json={"message": "complete file tax receipt"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["action_result"]["intent"] == "mark_task_complete"
    assert data["action_result"]["created_task_instance_id"] is not None
    assert "completed" in data["assistant_message"]
