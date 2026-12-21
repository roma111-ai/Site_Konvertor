from common import IMAGES, progress

def image_job(source, target, fmt, duration, direction):
    from PIL import Image, ImageOps

    kind = IMAGES[source.suffix[1:]]
    with Image.open(source, formats=[kind]) as original:
        if original.width * original.height > 25_000_000 or max(original.size) > 32768:
            raise ValueError("Слишком большое изображение")
        image = ImageOps.exif_transpose(original).convert("RGBA")
    progress(20)
    if fmt == "ico" and kind == "PNG":
        icon = ImageOps.pad(image, (256, 256), method=Image.Resampling.LANCZOS)
        icon.save(target, sizes=[(n, n) for n in (16, 32, 48, 256)])
        return
    if fmt in ("jpg", "bmp", "wav"):
        opaque = Image.new("RGB", image.size, "white")
        opaque.paste(image, mask=image.getchannel("A"))
        image = opaque
    if fmt == "wav":
        from sonify import sonify
        sonify(image, target, int(duration), direction)
    elif fmt in IMAGES:
        image.save(target, format=IMAGES[fmt], quality=95)
    else:
        raise ValueError("Недоступный формат изображения")
