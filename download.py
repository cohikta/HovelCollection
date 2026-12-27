import os
import subprocess
from pathlib import Path


def ask(env: str, prompt: str, default: str = "") -> str:
    value = os.getenv(env) or input(f"{prompt} [{default}]: ").strip() or default
    if not value:
        raise SystemExit(f"缺少必填参数：{env}")
    return value


def to_seconds(t: str) -> int:
    h, m, s = map(int, t.split(":"))
    return h * 3600 + m * 60 + s


def download_segment(url, start_time, end_time, output_file, headers=None):
    duration = to_seconds(end_time) - to_seconds(start_time)
    if duration <= 0:
        raise ValueError("end_time 必须晚于 start_time")

    out = Path(output_file)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-nostats", "-progress", "pipe:1"]
    if headers:
        cmd += ["-headers", "".join(f"{k}: {v}\r\n" for k, v in headers.items())]
    cmd += ["-ss", start_time, "-t", str(duration), "-i", url,
            "-c", "copy", "-avoid_negative_ts", "make_zero", str(out)]

    step = -1
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, errors="ignore") as p:
        for line in p.stdout:
            if line.startswith("out_time_us="):
                try:
                    us = max(0, int(line.split("=", 1)[1]))
                except ValueError:
                    continue  # N/A 等无效值直接跳过
                pct = min(10, us // (duration * 100_000))
                if pct > step:
                    step = pct
                    print(f"⏳ {pct * 10}%", flush=True)
            elif line.strip():
                print(line, end="", flush=True)
        code = p.wait()

    if code or not out.is_file() or out.stat().st_size == 0:
        raise RuntimeError(f"ffmpeg 失败，退出码 {code}")
    print(f"✅ {out} ({out.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    url = ask("VIDEO_URL", "视频 URL")
    start_time = ask("START_TIME", "开始时间 HH:MM:SS", "00:00:00")
    end_time = ask("END_TIME", "结束时间 HH:MM:SS", "10:00:00")
    output_file = ask("OUTPUT_FILE", "输出文件", "dist/0.mp4")

    headers = {"User-Agent": os.getenv(
        "UA",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36 Edg/138.0.0.0",
    )}
    if cookie := os.getenv("COOKIE"):
        headers["Cookie"] = cookie

    download_segment(url, start_time, end_time, output_file, headers)
