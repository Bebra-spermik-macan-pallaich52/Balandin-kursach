def test_liveness(client):
    """TC_API_01. Проверка доступности сервиса."""
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_database_health_v1(client):
    """TC_API_02. Готовность базы через v1."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_database_health_v2(client):
    """TC_API_03. Готовность базы через v2."""
    response = client.get("/api/v2/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_login(client, admin_account):
    """TC_API_04. Вход с действующими реквизитами."""
    response = client.post("/api/v1/auth/login", json=admin_account.credentials)
    assert response.status_code == 200
    assert response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"


def test_requires_token(client):
    """TC_API_05. Запрос профиля без входа."""
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_profile(client, worker, worker_account):
    """TC_API_06. Чтение собственного профиля."""
    response = client.get("/api/v1/auth/me", headers=worker)
    assert response.status_code == 200
    assert response.json()["id"] == worker_account.id
    assert response.json()["username"] == worker_account.credentials["username"]


def test_invalid_login(client, admin_account):
    """TC_API_07. Вход с неверным паролем."""
    response = client.post("/api/v1/auth/login", json=admin_account.credentials | {"password": admin_account.credentials["username"]})
    assert response.status_code == 401
    assert "access_token" not in response.json()
