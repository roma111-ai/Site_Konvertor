"""python -m pytest tests/test_load.py -q -s --durations=0"""

import io
import struct
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

from converter_client import convert, picture


def test_exactly_50_mib(api):
    # Valid private ancillary PNG chunk before IEND. Its CRC covers type and data.
    png = picture()
    size = 50 * 1024**2 - len(png) - 12
    chunk = b"paDd" + bytes(size)
    data = b"".join((png[:-12], struct.pack(">I", size), chunk,
                     struct.pack(">I", zlib.crc32(chunk)), png[-12:]))
    del chunk
    assert len(data) == 50 * 1024**2
    Image.open(io.BytesIO(data)).verify()
    start = time.perf_counter()
    _, result = convert(api, "large.png", data, "bmp")
    print(f"50 MiB round trip: {time.perf_counter() - start:.3f} s")
    image = Image.open(io.BytesIO(result))
    assert image.format == "BMP" and image.getpixel((0, 0)) == (40, 90, 170)


def test_ten_simultaneous_uploads(api):
    barrier = threading.Barrier(10, timeout=20)

    def run(index):
        size = (512 + index, 512)
        color = (index * 25, 90, 170)
        data = picture(size=size, color=color)
        barrier.wait()
        start = time.perf_counter()
        task, result = convert(api, "same.png", data, "bmp")
        elapsed = time.perf_counter() - start
        image = Image.open(io.BytesIO(result))
        assert image.format == "BMP" and image.size == size
        assert image.getpixel((0, 0)) == color
        return task, elapsed

    with ThreadPoolExecutor(max_workers=10) as pool:
        tasks, times = zip(*pool.map(run, range(10)))
    assert len(set(tasks)) == 10
    print("10 round trips (s):", ", ".join(f"{t:.3f}" for t in times))
