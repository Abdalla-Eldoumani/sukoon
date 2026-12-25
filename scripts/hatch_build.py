import runpy
from pathlib import Path
from typing import Any

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class WebHook(BuildHookInterface):  # type: ignore[type-arg]
    """Puts the web interface in the wheel, and builds it first when nobody has yet."""

    def initialize(self, version: str, build_data: dict[str, Any]) -> None:
        if self.target_name != "wheel" or version == "editable":
            return
        build_web = runpy.run_path(str(Path(self.root) / "scripts" / "build_web.py"))
        built = (build_web["DIST"] / "index.html").is_file()
        build_web["main"](["--copy-only"] if built else [])
