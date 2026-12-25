# /// script
# requires-python = "==3.12.*"
# dependencies = ["numpy==2.5.3", "soundfile==0.14.0"]
# ///
"""Does the sound go back where it was? Measures the usual ffmpeg recipe and sukoon on one clip.

Usage: uv run scripts/sync_check.py

The clip's sound starts 0.7 s after its picture, as it often does in edited exports. The model
is left out: it decides which sounds stay and never moves one.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sukoon.jobs import pipeline
from sukoon.media.probe import probe
from sukoon.separation.chunk import ChunkReport

RATE = 44100
LATE_S = 0.7


def ffmpeg(*args: str | Path) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def make_clip(folder: Path) -> Path:
    """Ten seconds of picture with claps at uneven times, which can only line up one way."""
    rng = np.random.default_rng(7)
    sound = np.zeros(9 * RATE)
    clap = rng.standard_normal(RATE // 10) * np.exp(-np.arange(RATE // 10) / 600)
    for start in np.sort(rng.uniform(0, 8.8, 14)):
        at = round(start * RATE)
        sound[at : at + clap.size] += 0.4 * clap
    sf.write(folder / "claps.wav", np.clip(sound, -1, 1), RATE)
    clip = folder / "clip.mp4"
    picture = ["-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=10"]
    late = ["-itsoffset", str(LATE_S), "-i", folder / "claps.wav"]
    ffmpeg(*picture, *late, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", clip)
    return clip


def usual_recipe(clip: Path, fmt: str, folder: Path) -> Path:
    """Pull the sound out to a WAV, clean it, and put it back beside the copied picture."""
    out = folder / f"usual.{fmt}"
    ffmpeg("-i", clip, "-vn", "-ac", "2", "-ar", RATE, folder / "sound.wav")
    ffmpeg(
        "-i", clip, "-i", folder / "sound.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", out
    )
    return out


def sukoon(clip: Path, fmt: str, folder: Path) -> Path:
    def keep_everything(mixture: Path, voice: Path, *_: object) -> ChunkReport:
        shutil.copyfile(mixture, voice)
        return ChunkReport(1, 0)

    out = folder / f"sukoon-{fmt}"
    options = pipeline.Options(format=fmt)
    result = pipeline.run(
        clip,
        probe(clip),
        options,
        keep_everything,
        lambda: False,
        lambda *_: None,
        folder / "work",
        out,
    )
    return out / result.output


def picture_start(path: Path) -> float:
    entries = ["-show_entries", "packet=pts_time", "-of", "csv=p=0", "-read_intervals", "%+1"]
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", *entries, str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return min(float(line.split(",")[0]) for line in out.stdout.split())


def sound_on_the_clock(path: Path) -> np.ndarray:
    """The sound placed on the file's own clock, with silence before it starts."""
    wav = path.with_name(f"{path.name}.clock.wav")
    ffmpeg("-copyts", "-i", path, "-ac", "1", "-af", f"aresample={RATE}:async=1:first_pts=0", wav)
    return sf.read(wav)[0]


def moved_ms(clip: Path, out: Path) -> float:
    """How far the sound moved against the picture, by where the two recordings match best."""
    before, after = sound_on_the_clock(clip), sound_on_the_clock(out)
    size = before.size + after.size
    match = np.fft.irfft(np.fft.rfft(after, size) * np.conj(np.fft.rfft(before, size)), size)
    lag = int(np.argmax(match))
    lag -= size if lag > size // 2 else 0
    return 1000 * (lag / RATE - (picture_start(out) - picture_start(clip)))


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="sukoon-sync-") as name:
        folder = Path(name)
        clip = make_clip(folder)
        print(f"The clip's sound starts {LATE_S} s after its picture.")
        print("How far the sound moved against the picture:\n")
        print("       usual recipe      sukoon")
        for fmt in ("mp4", "mkv", "mov"):
            usual, ours = (moved_ms(clip, f(clip, fmt, folder)) for f in (usual_recipe, sukoon))
            print(f"{fmt}    {usual:9.1f} ms {ours:8.1f} ms")


if __name__ == "__main__":
    main()
