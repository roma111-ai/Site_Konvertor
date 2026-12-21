import socket
import subprocess
import time
from pathlib import Path

import pytest
import requests


@pytest.fixture(scope="session")
def api():
    root = Path(__file__).resolve().parents[1]
    executable = root / "build/Release/server.exe"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}/api"
    with subprocess.Popen([executable, str(port)], cwd=root) as server:
        try:
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                assert server.poll() is None, server.returncode
                try:
                    if requests.get(url + "/ping", timeout=1).status_code == 200:
                        yield url
                        return
                except requests.ConnectionError:
                    pass
                time.sleep(0.1)
            pytest.fail("Server did not start in 15 seconds")
        finally:
            server.terminate()
