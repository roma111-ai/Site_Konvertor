import subprocess
from common import AUDIO, progress

def audio_job(source, target, fmt):
    import imageio_ffmpeg

    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "quiet",
           "-progress", "pipe:2", "-xerror", "-protocol_whitelist", "file",
           "-f", source.suffix[1:], "-i", str(source), "-map", "0:a:0",
           "-map_metadata", "-1", "-t", "1801", "-threads", "1"]
    if fmt == "png":
        cmd += ["-ac", "1", "-ar", "12000", "-f", "s16le", "pipe:1"]
    elif fmt in AUDIO:
        cmd += ["-c:a", AUDIO[fmt], "-fs", "268435456", "-y", str(target)]
    else:
        raise ValueError("Недоступный формат аудио")
    progress(20)
    result = subprocess.run(cmd, capture_output=True, timeout=120, check=True)
    times = [int(line[12:]) for line in result.stderr.splitlines()
             if line.startswith(b"out_time_us=") and line[12:].isdigit()]
    if not times or max(times) <= 0 or max(times) > 1_800_100_000:
        raise ValueError("Пустая запись или длительность больше 30 минут")
    if fmt == "png":
        from spectrogram import spectrogram
        spectrogram(result.stdout, target)
    elif target.stat().st_size >= 268435456:
        raise ValueError("Результат превышает 256 МиБ")
