"""How to repair and update this copy of sukoon, as the end of "run ..."."""

from pathlib import Path


def commands(package: Path) -> tuple[str, str]:
    """Only a clone has the lockfile beside the package."""
    if (package.parent / "uv.lock").is_file():
        return (
            "uv sync",
            "uv lock --upgrade-package yt-dlp --upgrade-package yt-dlp-ejs && uv sync",
        )
    # An upgrade keeps the build of torch that's there, and a reinstall doesn't, so a repair
    # needs the install command's --torch-backend.
    return "the install command in the README again with --reinstall", "uv tool upgrade sukoon"


REPAIR, UPDATE = commands(Path(__file__).resolve().parent)
