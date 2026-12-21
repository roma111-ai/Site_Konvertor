import wave

def sonify(image, target, duration, direction):
    import numpy as np
    from PIL import Image

    if duration not in (5, 10, 30) or direction not in ("rows", "columns"):
        raise ValueError("Проверьте длительность и направление")
    rate = 44100
    gray = image.convert("L")
    gray.thumbnail((1024, 1024), Image.Resampling.BOX)
    values = np.asarray(gray).ravel(order="C" if direction == "rows" else "F")
    count = rate * duration
    indices = np.arange(count, dtype=np.int64) * values.size // count
    hz = 200 + values[indices].astype(float) * (1800 / 255)
    phase = np.cumsum(hz) * (2 * np.pi / rate)
    samples = np.sin(phase) * 26000
    fade = np.linspace(0, 1, rate // 200)
    samples[:len(fade)] *= fade
    samples[-len(fade):] *= fade[::-1]
    with wave.open(str(target), "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        output.writeframes(samples.astype("<i2").tobytes())
