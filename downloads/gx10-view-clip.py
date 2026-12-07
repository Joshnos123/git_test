#!/usr/bin/env python3
"""Open the newest complete Wan test as a looping GIF in Firefox."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path.home() / "Videos" / "Private-AI-Studio"


def complete_mp4(path):
    if not path.is_file():
        return False
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
         "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    return result.returncode == 0 and result.stdout.strip() == "25"


def main():
    folders = sorted(ROOT.glob("wan-test-*"), key=lambda p: p.stat().st_mtime_ns, reverse=True)
    for folder in folders:
        if complete_mp4(folder / "preview.mp4"):
            source = ["-i", str(folder / "preview.mp4")]
        elif all((folder / f"{i:03}.png").is_file() for i in range(25)):
            source = ["-framerate", "24", "-i", str(folder / "%03d.png")]
        else:
            continue
        output = folder / "loop.gif"
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            part = Path(temp) / "loop.gif"
            subprocess.run(
                ["ffmpeg", "-v", "error", *source, "-filter_complex_threads", "1",
                 "-filter_complex", "split[a][b];[a]palettegen[p];[b][p]paletteuse",
                 "-frames:v", "25", "-loop", "0", str(part)], check=True,
            )
            os.replace(part, output)
        print(f"VIEW: {output}", flush=True)
        if shutil.which("firefox"):
            subprocess.Popen(["firefox", "--new-tab", output.as_uri()], start_new_session=True)
        else:
            print("Drag loop.gif into your browser to play it.")
        return
    raise SystemExit("STOPPED: No complete 25-frame clip was found in ~/Videos/Private-AI-Studio.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError) as error:
        raise SystemExit(f"STOPPED: {error}") from None
