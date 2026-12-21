import sys
from pathlib import Path
from common import IMAGES, AUDIO, progress


def main():
    source, target = map(Path, sys.argv[1:3])
    kind, fmt = source.suffix[1:], target.suffix[1:]
    progress(5)
    if kind in IMAGES:
        from images import image_job
        image_job(source, target, fmt, *sys.argv[3:5])
    elif kind in AUDIO:
        from audio import audio_job
        audio_job(source, target, fmt)
    elif (kind, fmt) in (("txt", "pdf"), ("docx", "txt")):
        from documents import document_job
        progress(20)
        document_job(source, target)
    else:
        raise ValueError("Формат не поддерживается")
    progress(85)
    if not target.stat().st_size:
        raise ValueError("Пустой результат")
    progress(100)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.stderr.reconfigure(encoding="utf-8")
        print(str(exc) if type(exc) is ValueError and str(exc)[:1].isupper()
              else "Не удалось обработать файл. Проверьте формат и содержимое.",
              file=sys.stderr)
        sys.exit(1)
