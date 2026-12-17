import socket
import time
from threading import Thread

import pytest
import uvicorn

from app.main import app
from client.api.session import API
from tests.conftest import (
    admin_account as admin_account,
    database as database,
    department_id as department_id,
    isolated_app as isolated_app,
    make_account as make_account,
    worker as worker,
    worker_account as worker_account,
)


@pytest.fixture
def client(isolated_app):
    config = uvicorn.Config(app, log_level="error", ws="none")
    server = uvicorn.Server(config)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started:
                if not thread.is_alive() or time.monotonic() >= deadline:
                    pytest.fail("Uvicorn не запустился")
                time.sleep(0.01)
            with API(f"http://127.0.0.1:{sock.getsockname()[1]}") as api:
                api.trust_env = False
                yield api
        finally:
            server.should_exit = True
            thread.join(timeout=10)
