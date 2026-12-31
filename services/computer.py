"""
Control of this computer: apps, websites, files and commands
"""

import os
import shutil
import subprocess
import sys
import tempfile
import time
import webbrowser
from collections import deque
from pathlib import Path
from urllib.parse import urlparse

from ai.tools import ToolError
from config import DATA_DIR
from utils.logger import get_logger


SEARCH_SECONDS = 8
COMMAND_SECONDS = 60
APP_LIST_SECONDS = 15

# Folders full of files that belong to programs, not to the user.
SKIP_FOLDERS = ("node_modules", "AppData")

logger = get_logger("Computer")


def _best_match(name, options):
    """Pick from {app name: value}: same name, then starts with, then contains."""

    wanted = name.casefold().strip()

    for test in (str.__eq__, str.startswith, str.__contains__):
        found = [key for key in options if test(key.casefold(), wanted)]
        if found:
            return options[min(found, key=len)]

    return None


def _linux_apps():

    folders = [Path.home() / ".local/share"]
    folders += [
        Path(folder)
        for folder in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    ]
    folders += [Path("/var/lib/flatpak/exports/share"), Path("/var/lib/snapd/desktop")]

    apps = {}

    for folder in folders:
        for file in (folder / "applications").glob("*.desktop"):
            try:
                lines = file.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            if "NoDisplay=true" in lines:
                continue
            for line in lines:
                if line.startswith("Name="):
                    apps.setdefault(line[5:].strip(), ["gtk-launch", file.name])
                    break

    return apps


def _windows_shortcuts():

    apps = {}

    for variable in ("APPDATA", "PROGRAMDATA"):
        menu = Path(os.environ.get(variable, "")) / "Microsoft/Windows/Start Menu/Programs"
        for file in menu.rglob("*.lnk"):
            apps.setdefault(file.stem, file)

    return apps


def _windows_start_apps():
    """All apps in the Start Menu. Microsoft Store apps have no shortcut file."""

    script = (
        "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
        "Get-StartApps | ForEach-Object { ($_.Name, $_.AppID) -join [char]9 }"
    )

    try:
        result = subprocess.run(
            [
                "powershell", "-NoProfile", "-NonInteractive",
                "-ExecutionPolicy", "RemoteSigned", "-Command", script
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=APP_LIST_SECONDS,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        logger.warning("Could not list the Start Menu apps: %s", error)
        return {}

    apps = {}

    for line in result.stdout.decode("utf-8-sig", "replace").splitlines():
        name, tab, app_id = line.partition("\t")
        if tab:
            apps.setdefault(name, f"shell:AppsFolder\\{app_id}")

    if not apps:
        reason = result.stderr.decode(errors="replace").strip()
        logger.warning("Windows listed no Start Menu apps: %s", reason[:300])

    return apps


def open_app(name):

    if sys.platform == "win32":

        apps = _windows_shortcuts()

        if name.casefold().strip() not in map(str.casefold, apps):
            # Slower, so only when no shortcut has exactly this name.
            apps = _windows_start_apps() | apps

        target = _best_match(name, apps) or shutil.which(name)

        if target is None:
            raise ToolError(f"I cannot find an app called {name}.")

        if str(target).startswith("shell:"):
            subprocess.Popen(["explorer.exe", target])
        else:
            os.startfile(target)

        return f"Opened {name}."

    if sys.platform == "darwin":

        result = subprocess.run(["open", "-a", name], capture_output=True)

        if result.returncode:
            raise ToolError(f"I cannot find an app called {name}.")

        return f"Opened {name}."

    command = _best_match(name, _linux_apps())

    if command is None or not shutil.which(command[0]):
        program = shutil.which(name.strip().lower())
        command = [program] if program else None

    if command is None:
        raise ToolError(f"I cannot find an app called {name}.")

    subprocess.Popen(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True
    )

    return f"Opened {name}."


def clean_url(url):

    url = url.strip()

    if "://" not in url:
        url = f"https://{url}"

    parts = urlparse(url)

    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ToolError("Only web addresses can be opened.")

    return url


def open_website(url):

    if not webbrowser.open(url):
        raise ToolError("I could not open the browser.")

    return f"Opened {url}."


def find_files(name, folder=None):

    root = Path(folder).expanduser() if folder else Path.home()

    if not root.is_dir():
        raise ToolError(f"There is no folder {root}.")

    wanted = name.casefold()
    deadline = time.monotonic() + SEARCH_SECONDS
    found = []

    # Nearest folders first, so that one huge folder cannot use up the time
    # before the search has looked into the others.
    waiting = deque([root])

    while waiting:

        try:
            entries = list(os.scandir(waiting.popleft()))
        except OSError:
            continue        # not allowed to look into this folder

        for entry in entries:

            if entry.is_dir(follow_symlinks=False):
                if entry.name.startswith(".") or entry.name in SKIP_FOLDERS:
                    continue
                waiting.append(entry.path)

            if wanted in entry.name.casefold():
                found.append(entry.path)

        if len(found) >= 20 or time.monotonic() > deadline:
            return "\n".join(found[:20] + ["(stopped early, there may be more)"])

    return "\n".join(found) or "No files found."


def read_file(path):

    file = Path(path).expanduser().resolve()

    # Passwords and the WhatsApp login must never end up in a conversation.
    if file.name == ".env" or file.is_relative_to(DATA_DIR.resolve()):
        raise ToolError("That file is private to the app.")

    if not file.is_file():
        raise ToolError(f"There is no file {file}.")

    with open(file, "rb") as handle:
        data = handle.read(50_000)

    if b"\0" in data:
        raise ToolError("That is not a text file.")

    return data.decode("utf-8", "replace") or "(empty file)"


def _run_on_windows(command):
    """
    Like subprocess.run(). That one can hang on Windows: when the time is up it
    stops only the shell, and then waits for the programs the shell has started.
    """

    # Not a pipe, because a program that stays open would keep the pipe open.
    with tempfile.TemporaryFile() as output:

        process = subprocess.Popen(
            command,
            shell=True,
            cwd=Path.home(),
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT
        )

        try:
            process.wait(COMMAND_SECONDS)
        except subprocess.TimeoutExpired:
            # /T also stops the programs that the command has started.
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(process.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10
            )
            raise

        output.seek(0)

        return subprocess.CompletedProcess(command, process.returncode, output.read())


def run_command(command):

    try:
        if sys.platform == "win32":
            result = _run_on_windows(command)
        else:
            result = subprocess.run(
                command,
                shell=True,
                cwd=Path.home(),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=COMMAND_SECONDS
            )
    except subprocess.TimeoutExpired as error:
        raise ToolError(f"The command was stopped after {COMMAND_SECONDS} seconds.") from error

    output = result.stdout.decode(errors="replace").strip()

    return f"Exit code {result.returncode}.\n{output or '(no output)'}"
