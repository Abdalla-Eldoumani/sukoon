# sukoon

sukoon takes the music out of a video or a recording and keeps the voices. It runs on your own computer, and a video's sound goes back within about a millisecond of where it was.

![A finished video open in sukoon. Beside the picture is a strip of the whole clip, with the voice it kept drawn above a line and the music it took out drawn below.](docs/review.png)

The strip is the whole clip. What sukoon kept is above the line and what it took out is below. Play it, and hold C to hear the original at the same moment.

## Install

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and ffmpeg. ffmpeg is `winget install Gyan.FFmpeg` on Windows and `brew install ffmpeg` on a Mac. On Ubuntu it's `sudo apt install ffmpeg build-essential`, because one of the packages has to be compiled there. Then these two commands install it and open it in your browser.

```bash
uv tool install --managed-python --python 3.12 --torch-backend=auto https://github.com/Abdalla-Eldoumani/sukoon/releases/download/v0.1.0/sukoon-0.1.0-py3-none-any.whl
sukoon
```

If your terminal can't find `sukoon`, run `uv tool update-shell` and open a new one.

The download is a few hundred MB, or about 3 GB with an NVIDIA card. The first file you drop in asks which model to get. Best (913 MB) is cleaner and wants a graphics card, and Fast (67 MB) runs on the processor. If something's missing, `sukoon doctor` says what it is and how to fix it.

You get the same kind of file back, with the picture copied as it was. [Using sukoon](docs/using.md) covers pasted links, the command line, and where your files are kept.

## Checking the sync

A lot of edited videos have sound that starts a moment after the picture. If you pull the sound out with ffmpeg, clean it and put it back, that gap is gone and everything plays early. This script makes a clip whose sound starts 0.7 seconds late, sends it through both, and measures how far the sound moved. You need a clone, uv and ffmpeg, and it doesn't use a model.

```
$ uv run scripts/sync_check.py
The clip's sound starts 0.7 s after its picture.
How far the sound moved against the picture:

       usual recipe      sukoon
mp4       -676.0 ms     -0.8 ms
mkv       -676.0 ms      1.0 ms
mov       -676.0 ms     -0.8 ms
```

`scripts/quality.py` measures the cleaning. It reads a paragraph out with espeak-ng, puts a beat of the same loudness under it, and runs the real model. With Fast, the speech goes from 2.4 dB above everything else in the clip to 23.2 dB, and comes back 0.2 dB quieter than it went in. When the whole clip is 20 dB quieter it gets to 19.9 dB.

## What happens to a file

ffmpeg decodes the sound on the video's own clock, so a gap at the start stays a gap. A model picks the voice out of it a minute at a time, in a separate process, so a crash in there costs you one job and the next one carries on. Then the voice goes back beside the copied picture. An AAC encoder adds a few milliseconds of silence at the front, so sukoon measures them and trims them off.

The models are other people's work and they're in the credits below. The app around them is mine.

Nothing you drop in leaves your computer. sukoon goes online to download a model, which has to match a known hash before it's loaded, and to fetch a link when you paste one.

## Limits

It can't tell speech from singing, so it keeps both. Most other sounds, like applause or rain, go with the music. A little music can stay under a voice, so listen before you rely on a result.

With no graphics card, Best takes hours on a long file. I haven't tried any of it on a Mac.

## Credits

- **Best** is the Mel-Band RoFormer vocal model by Kimberley Jensen ([KimberleyJSN/melbandroformer](https://github.com/KimberleyJSN/melbandroformer)), MIT license, built on the Mel-Band RoFormer architecture from ByteDance research. It's downloaded from the python-audio-separator model mirror.
- **Fast** is UVR-MDX-NET Voc FT from [Ultimate Vocal Remover](https://github.com/Anjok07/ultimatevocalremovergui) by Anjok07 and the UVR team, MIT license. It's downloaded from the UVR model repository.
- [python-audio-separator](https://github.com/nomadkaraoke/python-audio-separator) by Andrew Beveridge, MIT license, loads and runs both models.
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense) and `yt-dlp-ejs` (Unlicense, MIT, and ISC) read the sites links come from.
- The typefaces are Archivo, Martian Mono, and IBM Plex Sans Arabic, under the SIL Open Font License, bundled with the app.

[docs/](docs/README.md) has how the parts fit together, what happens when something goes wrong, and how to work on it.

## License

MIT
