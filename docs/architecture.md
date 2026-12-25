# Architecture

sukoon is a web app that runs on the computer it's used on: one person, one machine, one GPU at most. This is how it's put together and why.

## The parts

```
 browser (127.0.0.1 only)
   |  HTTP + server-sent events, same origin
   v
 FastAPI app ------------------------------ SQLite (jobs, settings)
   |  validates Host and Origin                 |
   |  streams uploads to disk                   |
   v                                            |
 job runner (one thread) --- ffprobe / ffmpeg subprocesses (argument lists, file and pipe protocols only)
   |                                  ^
   |  multiprocessing queue (spawn)   |  parts checked like an upload, then joined
   v                                  |
 separation worker (one child)     link fetcher (one thread and one child process per link)
   |                                  |
 audio-separator, torch            yt-dlp --- the pasted site and its media servers (https only)
   |
 models folder, SHA-256 checked before load
```

[contributing.md](contributing.md) maps each box to its folder. [behaviour.md](behaviour.md) says what happens when ffmpeg, the GPU, the models' host, a site, or the browser lets it down.

Trust boundaries: the browser is trusted only because it is local, and even so every request is checked for Host and Origin. Uploaded files are untrusted input to ffprobe and ffmpeg. Model files are untrusted until their hash matches. A pasted link is untrusted twice: its address is checked against a fixed list of sites before anything is fetched, and what yt-dlp downloads is checked exactly as an upload is before sukoon's own ffmpeg opens it. The internet is touched only to fetch a model whose hash is already known, and to fetch a link from the site it names when someone pastes it.

## Speed, memory, and disk

- One separation runs at a time. There's one GPU, and a second job would slow both.
- Sound is cut into 60-second pieces with 4 seconds of overlap, so memory on the GPU and off it stays the same whatever the length of the file. A piece that runs out of GPU memory is done again on the processor.
- Decoded sound is 32-bit float stereo at 44.1 kHz, which is 21 MB a minute. A job holds two copies of it (the mix and the voice), so an hour takes about 2.5 GB of disk until the job ends.
- On an RTX 3060 Laptop GPU (6 GB), measured on 2026-10-06 with `sukoon bench`, Best ran 6.7 times faster than real time, so an hour of sound takes about nine minutes. Fast ran at 1.1 times on the same laptop, because it always uses the processor.
- On two x86 cores with no GPU, measured on 2026-10-05, Fast ran at 0.45 times real time and Best at about 0.2, so an hour of sound takes Best about five hours.
- `scripts/quality.py` measures how much of the music goes and whether the voice keeps its level.

## Data map

| Data | System of record | Derived from it |
| --- | --- | --- |
| Job metadata and state | SQLite `jobs.db` in the data folder, `jobs` table | Live events sent to the browser |
| A link job's address, site, and bytes fetched | `jobs.link`, JSON | The row's "from youtube.com" line and its progress |
| Settings (preset, device, default formats) | `jobs.db`, `settings` table of keys and JSON values | Defaults applied to each new upload |
| Theme | The browser's `localStorage`; `public/theme.js` reads it before the page paints | The `data-theme` on the page |
| Uploaded file | `uploads/<job id>/source.<ext>` | Decoded mixture WAV, original preview |
| A link's downloaded parts | `uploads/<job id>/part0.<ext>`, `part1.<ext>` while fetching; joined into `source.<ext>` and deleted | The source file |
| Decoded mixture | `work/<job id>/` (the whole folder is deleted when the job ends) | Separated voice, waveform peaks |
| Separated voice | `work/<job id>/voice.wav` | Output file, cleaned preview, waveform peaks |
| Output file | `outputs/<job id>/output.<ext>`; the name `<name> (no music).<ext>` is only offered in the download header | |
| Review data | `outputs/<job id>/peaks.json`, `preview-original.webm`, `preview-clean.webm` (Opus) | The review player |
| Models | `models/<file>`, with `<file>.part` while downloading; includes the three settings tables audio-separator reads (`download_checks.json`, `mdx_model_data.json`, `vr_model_data.json`) | |

Invariants and what enforces them:

- At most one separation runs at any time. Enforced by there being exactly one worker process and one runner thread; there is no code path that starts a second.
- A job ID maps to exactly one folder per area, and no path outside the data folder is ever read or written. Enforced by building every path from the data root and the job's UUID, never from user input, and by a single helper that resolves the path and rejects anything not under the root.
- A model is loaded only after its SHA-256 matches the pinned value. Enforced in the one function that hands a model path to the worker.
- A job is in exactly one state. Enforced by a `CHECK` constraint on the state column and by transitions going through one function that validates the from-state.
- An output exists only for a job in state `done`. The output is written to a temporary name and renamed into place as the last step before the state change.

Recovery: if the app dies, nothing is lost but in-flight work. Interrupted jobs restart from the beginning on Retry because the upload is still on disk.

## Security and privacy threats

- **Another website talks to the local server** (CSRF, DNS rebinding). Host header allowlist and Origin check on every state-changing route; no CORS headers at all.
- **A crafted media file makes ffmpeg read other files or the network.** Probe first and reject playlist and indirection formats, and refuse a DASH manifest by its content before ffprobe runs, since that demuxer fetches the addresses in a manifest, over http too, while it is probed; run ffmpeg and ffprobe with `-protocol_whitelist file,pipe`; never pass a user string as an argument.
- **Path traversal through file names.** User file names are kept only as display strings in the database and in the `Content-Disposition` header (RFC 6266 `filename*`). On disk everything is a UUID.
- **A swapped model file runs code when loaded.** Pinned SHA-256 on every model file; torch 2.14 loads with `weights_only=True` by default; the Demucs path, which loads with `weights_only=False`, is not used.
- **Resource exhaustion from a huge or malformed file.** Size, duration, and disk checks before work starts; every ffmpeg call has a timeout scaled to the file's duration, ffprobe has fixed timeouts (60 seconds to read a file, 10 minutes to count the packets of a raw stream, and a file that stalls either is rejected as unreadable) and the tool checks have 20 seconds, and the separation worker is stopped if a chunk reports no progress for 30 minutes.
- **A pasted link reaches somewhere other than the site it names.** The address must be `https`, with a hostname that is exactly, or ends in a dot plus, one of twelve names; no user part, no port, no raw address, no non-ASCII letters. yt-dlp may only use the extractors of that site's family, so its generic extractor never runs, and every address it is asked to read, including one a post hands on (an X card's t.co link), is checked against the same list before any request, so a post that links another site is refused. Short links (fb.watch, v.redd.it) are followed one redirect at a time, each checked against the same list. yt-dlp reads no config file, uses no cookies or browser profile, loads no plugins (`YTDLP_NO_PLUGINS`), fetches no remote solver, runs no post-processor, and has no ffmpeg of its own (`ffmpeg_location` points nowhere), so it cannot hand a stream to another program; only http, https, HLS and DASH parts are accepted.
- **A link delivers something that is not media.** Each downloaded part goes through the same `inspect()` an upload does (playlist bytes, ffprobe with file and pipe protocols, the demuxer denylist) before sukoon's own ffmpeg joins video and audio, and the joined file goes through the full upload check. The source keeps its extension only if an upload's would be kept, and the size limit holds while the bytes arrive. A link can put nothing on disk that an upload could not.
- **A fetch hangs or crashes.** yt-dlp runs in its own spawned child; Cancel kills it, ten minutes without progress kills it, and it exits if the server dies. Metadata is checked first: live streams, DRM, more than 6 hours, or an estimated 8 GB are refused before any media is downloaded.

## Decisions

- Python backend with a browser UI, rather than separation in the browser with WebGPU. See `docs/adr/0001-local-python-backend.md`.
- Keep every voice, including singing. See `docs/adr/0002-keep-all-voices.md`.
- Separation in a dedicated child process. See `docs/adr/0003-separation-worker-process.md`.
- Pin model hashes and download them ourselves. See `docs/adr/0004-pinned-model-hashes.md`.
- Fetch pasted links with a pinned yt-dlp in a child process, from a fixed list of sites. See `docs/adr/0005-link-imports.md`.
- Copy the video stream instead of re-encoding. The re-encode path exists only for containers that cannot hold the codec.
- SQLite from the standard library rather than a server database or JSON files.
- Plain CSS with custom properties and CSS modules, no CSS framework; no animation library, motion uses CSS transitions and the View Transitions API.
- Themes are blocks of the same custom properties, one per theme, picked before the page paints by a static script (`public/theme.js`), since the content security policy blocks inline scripts.

## Keeping the sound with the picture

The voice is decoded on the source track's own clock (`-copyts`, with `aresample` filling from the track's first timestamp), and the mux puts it back at that start with `-itsoffset`. MP4 and MOV get one measured trim for the samples the AAC encoder adds in front. Files whose clock starts late, such as MPEG-TS, are rebased so the earliest stream starts at zero. MP4 to MKV can land about 1 ms off, because Matroska stores whole milliseconds.

The tests line the speech up between source and output by cross-correlation, across ten container and track pairs and two files with a late clock, to within 1 ms (1.5 ms for the late clocks). `scripts/sync_check.py` shows the same thing on one clip, beside what the usual ffmpeg recipe does to it.

## What went wrong on the way

1. **The GPU path didn't work on Windows.** With `cpu` and `cuda` extras, a plain `uv run` went back to PyPI's torch, which is CPU only on Windows. Now torch and torchvision are ordinary dependencies taken from the CUDA 12.6 index on Windows and Linux (that build also runs without a GPU) and from the CPU index on macOS, so `uv sync` and `uv run` always agree, and `sukoon doctor` prints the device torch actually sees. onnxruntime stays on its CPU build, because the GPU build on PyPI needs CUDA 13, so Fast runs on the processor everywhere.
2. **torch and torchvision came from different indexes**, and the Fast model failed to load with `operator torchvision::nms does not exist`. Both are pinned to the same index in `pyproject.toml`.
