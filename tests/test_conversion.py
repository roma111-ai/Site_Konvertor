import io
import itertools
import subprocess
import wave
import zipfile

import imageio_ffmpeg
import numpy as np
import pytest
from PIL import Image
from pypdf import PdfReader

from converter_client import convert, picture, upload

IMAGES = ("png", "jpg", "bmp", "webp")
AUDIO = ("wav", "mp3", "ogg")


@pytest.mark.parametrize("source,target", list(itertools.permutations(IMAGES, 2)))
@pytest.mark.parametrize("size", [(16, 16), (151, 97)])
def test_image_pair(api, source, target, size):
    _, result = convert(api, f"sample.{source}", picture(source, size), target)
    image = Image.open(io.BytesIO(result))
    assert image.format == ("JPEG" if target == "jpg" else target.upper())
    assert image.size == size
    np.testing.assert_allclose(image.convert("RGB").getpixel((0, 0)), (40, 90, 170), atol=8)


def test_png_to_ico(api):
    _, result = convert(api, "icon.png", picture(size=(512, 512)), "ico")
    image = Image.open(io.BytesIO(result))
    assert image.format == "ICO"
    assert image.ico.sizes() == {(n, n) for n in (16, 32, 48, 256)}
    for size in image.ico.sizes():
        image.ico.getimage(size).load()


def tone(channels=1):
    t = np.arange(44100) / 44100
    samples = (16000 * np.sin(2 * np.pi * 440 * t)).astype("<i2")
    stream = io.BytesIO()
    with wave.open(stream, "wb") as sound:
        sound.setparams((channels, 2, 44100, 0, "NONE", ""))
        sound.writeframes(samples.repeat(channels).tobytes())
    return stream.getvalue()


def transcode(folder, data, source, target):
    src = folder / f"input.{source}"
    dst = folder / f"output.{target}"
    src.write_bytes(data)
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y",
                    "-f", source, "-i", src, dst], check=True, timeout=20)
    return dst.read_bytes()


@pytest.mark.parametrize("source,target", list(itertools.permutations(AUDIO, 2)))
@pytest.mark.parametrize("channels", [1, 2])
def test_audio_pair(api, tmp_path, source, target, channels):
    data = tone(channels)
    if source != "wav":
        data = transcode(tmp_path, data, "wav", source)
    _, result = convert(api, f"tone.{source}", data, target)
    if target != "wav":
        result = transcode(tmp_path, result, target, "wav")
    with wave.open(io.BytesIO(result)) as sound:
        assert sound.getnchannels() == channels
        assert sound.getnframes() / sound.getframerate() == pytest.approx(1, abs=0.1)


def test_cyrillic_pdf(api):
    text = "РџСЂРёРІРµС‚, РјРёСЂ! РЃР¶РёРє"
    _, result = convert(api, "sample.txt", text.encode(), "pdf")
    assert text in PdfReader(io.BytesIO(result)).pages[0].extract_text()


def test_docx_to_text(api):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as doc:
        doc.writestr("[Content_Types].xml", """
        <Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
          <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
          <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
        </Types>""")
        doc.writestr("_rels/.rels", """
        <Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
          <Relationship Id="rId1" Target="word/document.xml"
            Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"/>
        </Relationships>""")
        doc.writestr("word/document.xml", """
        <w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
          <w:body><w:p><w:r><w:t>РџРµСЂРІС‹Р№ &amp; РІС‚РѕСЂРѕР№</w:t></w:r></w:p>
          <w:p><w:r><w:t>РљРѕРЅРµС†</w:t></w:r></w:p></w:body>
        </w:document>""")
    _, result = convert(api, "sample.docx", data.getvalue(), "txt")
    assert result.decode("utf-8-sig").strip().splitlines() == ["РџРµСЂРІС‹Р№ & РІС‚РѕСЂРѕР№", "РљРѕРЅРµС†"]


@pytest.mark.parametrize("duration,direction", [(5, "rows"), (10, "columns"), (30, "rows")])
def test_image_to_wav(api, duration, direction):
    _, result = convert(api, "shape.png", picture(), "wav",
                        duration=duration, direction=direction)
    with wave.open(io.BytesIO(result)) as sound:
        assert sound.getnframes() == duration * sound.getframerate()
        assert sound.getsampwidth() == 2
        assert np.ptp(np.frombuffer(sound.readframes(sound.getnframes()), "<i2").astype(int)) > 0


def test_tone_to_spectrogram(api):
    _, result = convert(api, "tone.wav", tone(), "png")
    image = Image.open(io.BytesIO(result))
    assert image.format == "PNG"
    spectrum = np.asarray(image.convert("L"), dtype=float)
    assert 0.45 < spectrum.mean(axis=1).argmax() / image.height < 0.55


@pytest.mark.parametrize("name,data,target", [
    ("fake.png", b"plain text", "jpg"),
    ("noextension", picture(), "jpg"),
    ("fake.wav", picture(), "mp3"),
    ("empty.png", b"", "jpg"),
    ("unknown.png", picture(), "xyz"),
    ("oversize.png", None, "jpg"),
])
def test_rejected_upload(api, name, data, target):
    if data is None:
        data = picture() + bytes(50 * 1024**2)
    response = upload(api, name, data, target)
    assert response.status_code in (400, 413, 415, 422), response.text[:500]


@pytest.mark.parametrize("value,expected", [(0, 200), (255, 2000)])
def test_brightness_frequency(api, value, expected):
    _, data = convert(api, "tone.png", picture(color=(value,) * 3), "wav", duration=5)
    with wave.open(io.BytesIO(data)) as sound:
        samples = np.frombuffer(sound.readframes(sound.getframerate()), "<i2")
        assert np.abs(np.fft.rfft(samples)).argmax() == expected
