from conftest import auth_headers


def test_login_success(client):
    response = client.post(
        "/api/auth/login",
        json={"student_id": "test", "password": "test123"},
    )
    assert response.status_code == 200
    data = response.get_json()
    assert "access_token" in data
    assert data["user"]["role"] == "student"


def test_login_legacy_seed_removed(client):
    response = client.post(
        "/api/auth/login",
        json={"student_id": "20210001", "password": "123456"},
    )
    assert response.status_code == 401


def test_chat_message_and_history(client):
    headers = auth_headers(client, "test", "test123")

    send_response = client.post(
        "/api/chat/message",
        json={"message": "最近压力有点大"},
        headers=headers,
    )
    assert send_response.status_code == 200
    send_data = send_response.get_json()
    assert send_data["success"] is True
    assert isinstance(send_data["user_dialog_id"], int)
    assert "risk_score" in send_data
    assert "risk_level" in send_data

    history_response = client.get("/api/chat/history", headers=headers)
    assert history_response.status_code == 200
    history_data = history_response.get_json()
    assert len(history_data["history"]) >= 2
    assert history_data["history"][0]["role"] == "user"
    assert history_data["history"][-1]["role"] == "ai"


def test_chat_stream_message(client):
    headers = auth_headers(client, "test", "test123")
    response = client.post(
        "/api/chat/stream",
        json={"message": "我现在很焦虑"},
        headers=headers,
        buffered=True,
    )
    assert response.status_code == 200
    body_text = response.get_data(as_text=True)
    assert "data:" in body_text
    assert "\"type\": \"done\"" in body_text


def test_chat_sessions_and_history_filter(client):
    headers = auth_headers(client, "test", "test123")
    convo_a = "session-test-a"
    convo_b = "session-test-b"

    for text in ["最近学习压力很大", "今天有点焦虑"]:
        response = client.post(
            "/api/chat/message",
            json={"message": text, "conversation_id": convo_a},
            headers=headers,
        )
        assert response.status_code == 200

    response = client.post(
        "/api/chat/message",
        json={"message": "今天心情好一点", "conversation_id": convo_b},
        headers=headers,
    )
    assert response.status_code == 200

    sessions_response = client.get("/api/chat/sessions", headers=headers)
    assert sessions_response.status_code == 200
    sessions_data = sessions_response.get_json()
    session_ids = {item["conversation_id"] for item in sessions_data["sessions"]}
    assert convo_a in session_ids
    assert convo_b in session_ids

    history_a = client.get(
        "/api/chat/history",
        query_string={"conversation_id": convo_a},
        headers=headers,
    )
    assert history_a.status_code == 200
    history_a_data = history_a.get_json()["history"]
    assert len(history_a_data) == 4
    assert all(item["conversation_id"] == convo_a for item in history_a_data)

    history_b = client.get(
        "/api/chat/history",
        query_string={"conversation_id": convo_b},
        headers=headers,
    )
    assert history_b.status_code == 200
    history_b_data = history_b.get_json()["history"]
    assert len(history_b_data) == 2
    assert all(item["conversation_id"] == convo_b for item in history_b_data)


def test_emotion_analysis_and_summary(client):
    headers = auth_headers(client, "test", "test123")
    client.post(
        "/api/chat/message",
        json={"message": "这两天心情一般"},
        headers=headers,
    )

    analysis_response = client.get("/api/emotion/analysis?days=7", headers=headers)
    assert analysis_response.status_code == 200
    analysis_data = analysis_response.get_json()
    assert "timeline" in analysis_data
    assert "statistics" in analysis_data

    summary_response = client.get("/api/emotion/summary", headers=headers)
    assert summary_response.status_code == 200
    summary_data = summary_response.get_json()
    assert "average_score" in summary_data
    assert "trend" in summary_data


def test_emergency_notify_and_admin_resolve(client):
    student_headers = auth_headers(client, "test", "test123")

    notify_response = client.post(
        "/api/emergency/notify",
        json={"message": "需要紧急帮助"},
        headers=student_headers,
    )
    assert notify_response.status_code == 200
    notify_data = notify_response.get_json()
    assert notify_data["result"]["provider"]["status"] == "in_development"
    emergency_id = notify_data["result"]["emergency_id"]
    assert emergency_id is not None

    admin_headers = auth_headers(client, "admin", "admin123")

    pending_response = client.get(
        "/api/admin/emergencies?status=pending",
        headers=admin_headers,
    )
    assert pending_response.status_code == 200
    pending_data = pending_response.get_json()
    assert any(item["id"] == emergency_id for item in pending_data["emergencies"])

    resolve_response = client.put(
        f"/api/admin/emergencies/{emergency_id}/resolve",
        json={"handler": "管理员", "notes": "已联系并跟进"},
        headers=admin_headers,
    )
    assert resolve_response.status_code == 200

    resolved_response = client.get(
        "/api/admin/emergencies?status=resolved",
        headers=admin_headers,
    )
    assert resolved_response.status_code == 200
    resolved_data = resolved_response.get_json()
    assert any(item["id"] == emergency_id for item in resolved_data["emergencies"])


def test_admin_insights_contract_and_privacy(client):
    student_headers = auth_headers(client, "test", "test123")
    admin_headers = auth_headers(client, "admin", "admin123")

    for message in ["今天有点焦虑", "我很开心", "最近压力很大"]:
        response = client.post(
            "/api/chat/message",
            json={"message": message},
            headers=student_headers,
        )
        assert response.status_code == 200

    refresh_response = client.post(
        "/api/admin/insights/refresh",
        json={"days": 30},
        headers=admin_headers,
    )
    assert refresh_response.status_code == 200

    overview_response = client.get(
        "/api/admin/insights/overview?days=30",
        headers=admin_headers,
    )
    assert overview_response.status_code == 200
    overview = overview_response.get_json()
    assert "overview" in overview
    assert "charts" in overview["overview"]

    users_response = client.get(
        "/api/admin/insights/users?days=30&page=1&per_page=20",
        headers=admin_headers,
    )
    assert users_response.status_code == 200
    users_data = users_response.get_json()
    assert "users" in users_data

    student_item = next(
        (item for item in users_data["users"] if item["student_id"] == "test"),
        None,
    )
    assert student_item is not None
    assert "content" not in student_item
    assert "negative_ratio" in student_item
    assert "high_risk_ratio" in student_item

    status_response = client.get(
        "/api/admin/insights/status?days=30",
        headers=admin_headers,
    )
    assert status_response.status_code == 200
    status_data = status_response.get_json()
    assert "generated_at" in status_data
    assert "has_new_data" in status_data
    assert status_data["latest_student_message_at"] is not None
    assert isinstance(status_data["has_new_data"], bool)

    detail_response = client.get(
        f"/api/admin/insights/users/{student_item['user_id']}?days=30",
        headers=admin_headers,
    )
    assert detail_response.status_code == 200
    detail_data = detail_response.get_json()
    assert "timeline" in detail_data
    for point in detail_data["timeline"]:
        assert "content" not in point
        assert "emotion_score" in point
        assert "risk_score" in point


def test_system_health_contract(client):
    response = client.get("/api/system/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert "ai_available" in data
