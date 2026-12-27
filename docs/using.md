# Using sukoon

`sukoon` opens the app in your browser, and `sukoon --no-browser` only prints its address. It listens on port 8417, or on the next free one up to 8427. Starting it twice opens the one that's already running. Ctrl+C in its terminal stops it, and a job that was running comes back with Retry the next time.

## In the browser

Drop files anywhere on the window. They run one at a time, and each row shows how far into the recording the work has got and the time left. When a row is done, click the file's name to play the result, and hold C to hear the original at the same moment.

The first job asks for a model and downloads it once. Settings (the sliders button) has the quality, the device, the default output formats, the theme, and the data folder.

## Links

Paste a link into the field, or press Ctrl+V anywhere outside a text field. sukoon takes single videos from YouTube, X, Facebook, Reddit, and SoundCloud, and refuses playlists, channels, and live streams. YouTube needs [Node.js](https://nodejs.org) 22 or newer, because its pages carry a puzzle in JavaScript that yt-dlp solves in Node.

It also tries Instagram, TikTok, and Vimeo. sukoon never signs in, and as of October 2026 Vimeo gives nothing to people who aren't signed in, Instagram gives the picture without the sound, and TikTok refuses requests that don't come from a browser. Those jobs fail with a sentence that says so.

You're responsible for having the right to the media you fetch, under each site's terms.

Sites change their pages every few weeks. When a job says the reader may be out of date, or `sukoon doctor` says yt-dlp is more than 60 days old, run `uv tool upgrade sukoon`. That updates the reader and keeps the build of torch you have. It doesn't bring a newer sukoon. For that, run the README's install command again, which names the newest release.

## In the terminal

```bash
sukoon clean talk.mp3 --out cleaned/
sukoon clean lecture.mkv --format mp4 --allow-reencode
sukoon clean "https://soundcloud.com/..." --keep-music --format mp3
sukoon doctor
sukoon bench --preset fast
```

`clean` takes files and links through the same steps as the browser and prints where each result went. `doctor` checks ffmpeg, torch, the disk, the link reader, and the models, and says how to fix what's missing. `bench` times a model on a generated 30-second clip. `sukoon clean --help` lists every option.

## Your files

Everything sukoon stores is in one folder:

| System | Folder |
| --- | --- |
| Windows | `%LOCALAPPDATA%\sukoon` |
| macOS | `~/Library/Application Support/sukoon` |
| Linux | `$XDG_DATA_HOME/sukoon`, or `~/.local/share/sukoon` |

Set `SUKOON_HOME` to use another one, for example on a bigger drive. Deleting a job removes every file it made, Clear finished does that for every finished job, and deleting the folder removes everything. A running job needs about 2.5 GB of disk per hour of sound.

## When something's wrong

Start with `sukoon doctor`.

| You see | Do this |
| --- | --- |
| `ffmpeg ... not found on PATH` | Install it with the command it prints, then open a new terminal. |
| `encoders missing ...` | Formats that need them are hidden. Install a full build of ffmpeg to get them back. |
| `NVIDIA GPU present but torch has no CUDA` | Run the install command again with `--reinstall`. If it still shows CPU, update the NVIDIA driver. |
| A model download stopped | Press Retry; it carries on where it stopped. |
| "Part of this ran on the CPU because the GPU ran out of memory." | That part was slower, and the result is the same. Closing other programs that use the GPU helps. |
| The page stops updating | Check that sukoon's terminal is still open. Start it again and reload; finished jobs are still there. |
