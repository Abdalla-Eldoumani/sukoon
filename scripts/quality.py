"""Measures how much of the music goes and whether the voice keeps its level.

espeak-ng reads a paragraph out, a beat is laid under it at the same loudness, and the real model
cleans the two together. Then the same again, 20 dB quieter. Run it with:

    uv run python scripts/quality.py --preset fast
"""

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from make_fixtures import SR, music, speech, stereo

from sukoon.cli.clean import ready_to_separate
from sukoon.separation.chunk import separate_chunked
from sukoon.separation.engine import AudioSeparatorEngine
from sukoon.settings import Settings

SECONDS = 30


def loudness(sound: np.ndarray) -> float:
    return float(np.sqrt(np.mean(sound.mean(axis=1) ** 2)))


def compare(sound: np.ndarray, voice: np.ndarray) -> tuple[float, float]:
    """The voice in a recording, in dB: its clarity (SI-SDR), and its level against the original."""
    a, b = sound.mean(axis=1), voice.mean(axis=1)
    gain = a @ b / (b @ b)
    kept = gain * b
    clarity = 10 * np.log10(np.sum(kept**2) / np.sum((a - kept) ** 2))
    return float(clarity), float(20 * np.log10(gain))


def main() -> int:
    parser = argparse.ArgumentParser(description="measure the clarity and level of a cleaned voice")
    parser.add_argument("--preset", choices=["best", "fast"], default="fast")
    parser.add_argument("--device", choices=["auto", "cpu"], default="auto")
    args = parser.parse_args()
    if shutil.which("espeak-ng") is None:
        print("This needs espeak-ng, which reads the paragraph out.", file=sys.stderr)
        return 1
    models = Settings().area("models")
    if not ready_to_separate(models, args.preset):
        return 1
    engine = AudioSeparatorEngine(models)
    engine.prepare(args.preset, args.device)

    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        voice = stereo(speech(SECONDS, folder))
        beat = music(SECONDS)
        beat *= loudness(voice) / loudness(beat)
        print(f"{'':<18}{'clarity before':>16}{'after':>10}{'voice level':>14}")
        for label, scale in (("speech over music", 1.0), ("20 dB quieter", 0.1)):
            sf.write(folder / "mix.wav", scale * (voice + beat), SR, subtype="FLOAT")
            separate_chunked(
                engine,
                folder / "mix.wav",
                folder / "voice.wav",
                folder,
                lambda: False,
                lambda done, total: None,
            )
            cleaned, _ = sf.read(folder / "voice.wav", dtype="float64")
            before, _ = compare(scale * (voice + beat), scale * voice)
            after, level = compare(cleaned, scale * voice)
            print(f"{label:<18}{before:>13.1f} dB{after:>7.1f} dB{level:>+11.1f} dB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
