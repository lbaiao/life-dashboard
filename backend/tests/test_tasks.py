def register(client):
    response = client.post(
        "/auth/register",
        json={"email": "tasker@example.com", "password": "password123", "timezone": "Pacific/Auckland"},
    )
    return response.json()["auth_token"]


def test_complete_task_cancels_reminders(client):
    token = register(client)
    client.post(
        "/chat/message",
        json={"message": "I want to exercise 3 times a week after work"},
        headers={"Authorization": f"Bearer {token}"},
    )
    upcoming = client.get("/tasks/upcoming", headers={"Authorization": f"Bearer {token}"}).json()
    assert upcoming
    task_id = upcoming[0]["id"]
    response = client.patch(f"/tasks/{task_id}/complete", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    task = response.json()
    assert task["status"] == "completed"
    assert all(reminder["status"] != "pending" for reminder in task["reminders"])
