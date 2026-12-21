IMAGES = {"jpg": "JPEG", "png": "PNG", "bmp": "BMP", "webp": "WEBP"}
AUDIO = {"wav": "pcm_s16le", "mp3": "libmp3lame", "ogg": "libvorbis"}


def progress(percent):
    print(percent, flush=True)
