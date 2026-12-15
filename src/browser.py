from __future__ import annotations

import os
import subprocess
import sys
import webbrowser
from pathlib import Path


def _chrome_candidates() -> list[Path]:
    local = os.environ.get("LOCALAPPDATA", "")
    program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    program_files_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    return [
        Path(program_files) / "Google/Chrome/Application/chrome.exe",
        Path(program_files_x86) / "Google/Chrome/Application/chrome.exe",
        Path(local) / "Google/Chrome/Application/chrome.exe",
    ]


def _find_chrome() -> Path | None:
    for chrome in _chrome_candidates():
        if chrome.is_file():
            return chrome
    return None


def open_in_chrome(file_path: Path) -> bool:
    """Open a local file in Google Chrome. Returns True if Chrome was launched."""
    return open_files_in_chrome([file_path]) > 0


def open_files_in_chrome(file_paths: list[Path]) -> int:
    """Open one or more local files in Chrome (one tab each). Returns count opened."""
    uris: list[str] = []
    for file_path in file_paths:
        path = file_path.resolve()
        if path.is_file():
            uris.append(path.as_uri())

    if not uris:
        return 0

    chrome = _find_chrome()
    if chrome:
        subprocess.Popen(
            [str(chrome), *uris],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
        )
        return len(uris)

    opened = 0
    if sys.platform == "win32":
        for uri in uris:
            try:
                os.startfile(uri)  # noqa: S606
                opened += 1
            except OSError:
                pass
    if opened:
        return opened

    for uri in uris:
        if webbrowser.open(uri):
            opened += 1
    return opened