import io
import time

import requests
from PIL import Image


def picture(fmt="png", size=(64, 48), color=(40, 90, 170)):
    stream = io.BytesIO()
    Image.new("RGB", size, color).save(stream, "JPEG" if fmt == "jpg" else fmt)
    return stream.getvalue()


def upload(api, name, data, target, **options):
    return requests.post(
        api + "/convert", files={"file": (name, data)},
        data={"format": target, **options}, timeout=120,
    )


def convert(api, name, data, target, **options):
    response = upload(api, name, data, target, **options)
    assert response.ok, response.text[:500]
    task = response.json()["task_id"]
    assert task
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        state = requests.get(f"{api}/status/{task}", timeout=10).json()
        assert 0 <= state["progress"] <= 100
        if state["status"] == "done":
            assert state["progress"] == 100
            result = requests.get(f"{api}/download/{task}", timeout=60)
            assert result.status_code == 200 and result.content
            return task, result.content
        assert state["status"] == "processing", state
        time.sleep(0.05)
    raise AssertionError(f"Task {task} timed out")
