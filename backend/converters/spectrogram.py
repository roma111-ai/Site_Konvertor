
def spectrogram(raw, target):
    import numpy as np
    from PIL import Image

    samples = np.frombuffer(raw, dtype="<i2")
    if not samples.size:
        raise ValueError("Нет аудиоданных")
    size = 1024
    width = min(2048, max(256, samples.size // 256))
    samples = np.pad(samples, (0, max(0, size - samples.size)))
    offsets = np.linspace(0, samples.size - size, width, dtype=int)
    window = np.hanning(size)
    # Logarithmic frequency axis, centred on concert A (440 Hz).
    bins = np.geomspace(4840, 40, 512) * size / 12000
    pixels = np.empty((512, width), dtype=np.uint8)
    for x, start in enumerate(offsets):
        spectrum = np.abs(np.fft.rfft(samples[start:start + size] * window))
        level = np.interp(bins, np.arange(spectrum.size), spectrum) / (32768 * size / 4)
        db = 20 * np.log10(np.maximum(level, 1e-5))
        pixels[:, x] = np.clip((db + 80) * (255 / 80), 0, 255)
    Image.fromarray(pixels).save(target)
