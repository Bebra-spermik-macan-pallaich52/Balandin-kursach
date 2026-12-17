def test_ready(client):
    """TC_HTTP_01. Готовность PostgreSQL через Uvicorn."""
    response = client.get("/api/v2/health")
    assert response.status_code == 200
    assert response.json()["database"] == "ok"


def test_login(client, admin_account):
    """TC_HTTP_02. Выдача токена через HTTP."""
    response = client.post("/api/v2/auth/login", json=admin_account.credentials)
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_board_auth(client):
    """TC_HTTP_03. Отказ в выдаче доски без токена."""
    response = client.get("/api/v2/board")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_board(client, worker):
    """TC_HTTP_04. Доска работника без назначений."""
    response = client.get("/api/v2/board", headers=worker)
    assert response.status_code == 200
    assert response.json()["new"] == []


def test_swagger(client):
    """TC_HTTP_05. Локальная документация Swagger."""
    response = client.get("/api/v1/docs")
    assert response.status_code == 200
    assert "/static/swagger-ui-bundle.js" in response.text


def test_redoc(client):
    """TC_HTTP_06. Локальная документация ReDoc."""
    response = client.get("/api/v2/redoc")
    assert response.status_code == 200
    assert "/static/redoc.standalone.js" in response.text
