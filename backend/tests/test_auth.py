from app.seed import DEFAULT_PASSWORD


def test_login_success(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "priya@claimdesk.test", "password": DEFAULT_PASSWORD},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "priya@claimdesk.test"
    assert data["user"]["role"] == "EMPLOYEE"


def test_login_invalid_credentials(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "priya@claimdesk.test", "password": "WrongPassword!123"},
    )
    assert response.status_code == 401
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "UNAUTHORIZED"


def test_get_me_success(client, auth_headers):
    headers = auth_headers("neha@claimdesk.test")
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "neha@claimdesk.test"
    assert data["role"] == "MANAGER"


def test_get_me_unauthorized(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401
    data = response.json()
    assert data["error"]["code"] == "UNAUTHORIZED"
