"""Self-update from the public GitHub repository. User data is never touched."""

from __future__ import annotations

import os
import re
import shutil
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from typing import Callable

from . import REPO_NAME, REPO_OWNER, __version__
from .paths import APP_DIR, is_installed_layout

VERSION_URL = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/main/VERSION"
ZIP_URL = f"https://github.com/{REPO_OWNER}/{REPO_NAME}/archive/refs/heads/main.zip"
USER_AGENT = "StocksCryptoMentor/1.0 (educational; update check)"
MAX_DOWNLOAD_BYTES = 20_000_000
MAX_EXTRACT_BYTES = 60_000_000
REQUIRED_FILES_CORE = ("mentor.py", "VERSION", "mentor/cli.py", "mentor/knowledge.py")


class UpdateError(Exception):
    pass


def parse_version(text: str) -> tuple[int, ...]:
    value = text.strip().lstrip("v")
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:[-+].*)?", value)
    if not match:
        raise UpdateError("The version number from GitHub was not valid.")
    return tuple(int(part) for part in match.groups())


def _urlopen(url: str, timeout: float):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(request, timeout=timeout)


def fetch_latest_version(timeout: float = 12) -> str:
    url = VERSION_URL + f"?t={int(time.time())}"
    try:
        with _urlopen(url, timeout) as response:
            raw = response.read(200)
    except Exception as exc:  # noqa: BLE001
        raise UpdateError("Could not reach GitHub. Check your internet connection and try again.") from exc
    version = raw.decode("utf-8", "replace").strip()
    try:
        parse_version(version)
    except UpdateError as exc:
        raise UpdateError("GitHub returned an invalid version file.") from exc
    return version


def download_update(destination: Path, timeout: float = 45) -> Path:
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        with _urlopen(ZIP_URL + f"?t={int(time.time())}", timeout) as response, destination.open("wb") as handle:
            total = 0
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_DOWNLOAD_BYTES:
                    raise UpdateError("The update file was larger than expected.")
                handle.write(chunk)
    except UpdateError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise UpdateError("Could not download the update from GitHub. Check your internet connection and try again.") from exc
    return destination


def _validate_app(folder: Path) -> None:
    missing = [name for name in REQUIRED_FILES_CORE if not (folder / name).is_file()]
    if missing:
        raise UpdateError("The downloaded update is missing required files: " + ", ".join(missing))


def install_from_zip(zip_path: Path, app_dir: Path) -> None:
    """Replace app_dir with the app folder inside zip_path. Roll back on failure."""
    app_dir = Path(app_dir).resolve()
    parent = app_dir.parent
    if app_dir.name != "app":
        raise UpdateError("Update only works in the installed copy.")
    parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".update-stage-", dir=parent))
    backup = parent / ".app-old"
    moved_old = False
    moved_new = False
    old_cwd = os.getcwd()
    try:
        with zipfile.ZipFile(zip_path) as archive:
            infos = archive.infolist()
            total = 0
            for info in infos:
                name = info.filename
                posix = PurePosixPath(name)
                if posix.is_absolute() or ".." in posix.parts or "\\" in name or ":" in name:
                    raise UpdateError("The update file contained an unsafe path.")
                total += info.file_size
                if total > MAX_EXTRACT_BYTES:
                    raise UpdateError("The update file was too large after unpacking.")
            archive.extractall(stage)
        roots = [p for p in stage.iterdir() if p.is_dir()]
        if len(roots) != 1:
            raise UpdateError("The update file did not have the expected structure.")
        new_app = roots[0]
        _validate_app(new_app)

        # Leave the app directory before renaming it (important on Windows).
        os.chdir(parent)
        if backup.exists():
            shutil.rmtree(backup)
        if app_dir.exists():
            os.replace(app_dir, backup)
            moved_old = True
        os.replace(new_app, app_dir)
        moved_new = True
        if moved_old and backup.exists():
            shutil.rmtree(backup, ignore_errors=True)
    except UpdateError:
        if moved_new and moved_old and backup.exists() and not app_dir.exists():
            os.replace(backup, app_dir)
        raise
    except Exception as exc:  # noqa: BLE001
        if moved_old and backup.exists() and not app_dir.exists():
            os.replace(backup, app_dir)
        raise UpdateError("The update could not be installed. Your old version was kept.") from exc
    finally:
        try:
            if Path(old_cwd).is_dir():
                os.chdir(old_cwd)
            else:
                os.chdir(parent)
        except OSError:
            pass
        shutil.rmtree(stage, ignore_errors=True)


def run_update(input_fn: Callable[[str], str] = input,
               print_fn: Callable[[str], None] = print,
               force: bool = False,
               fetch_version: Callable[[], str] = fetch_latest_version,
               fetch_zip: Callable[[Path], Path] = download_update,
               install: Callable[[Path, Path], None] = install_from_zip,
               current_version: str = __version__,
               app_dir: Path = APP_DIR,
               installed: bool | None = None) -> int:
    """Interactive update flow. Returns 0 on success/no-op, 1 on failure."""
    if installed is None:
        installed = is_installed_layout()
    if not installed:
        print_fn(
            "This copy is running from the source folder, so it does not update itself.\n"
            "If you are the maintainer, run: git pull\n"
            "If you installed the mentor, start it from the Desktop shortcut or 'Start Stocks Crypto Mentor' and run /update there."
        )
        return 0

    try:
        latest = fetch_version()
    except UpdateError as exc:
        print_fn(str(exc))
        return 1

    try:
        newer = parse_version(latest) > parse_version(current_version)
    except UpdateError as exc:
        print_fn(str(exc))
        return 1

    if not newer and not force:
        print_fn(f"You already have the latest version ({current_version}). Nothing to install.")
        return 0

    if newer:
        print_fn(f"A new version is available: {latest} (you have {current_version}).")
    else:
        print_fn(f"Reinstalling version {current_version} from GitHub.")
    answer = input_fn("Install it now? [y/N]: ").strip().lower()
    if answer not in {"y", "yes"}:
        print_fn("Update cancelled.")
        return 0

    tmp = Path(tempfile.mkdtemp(prefix="scm-update-"))
    try:
        zip_path = fetch_zip(tmp / "update.zip")
        install(zip_path, app_dir)
    except UpdateError as exc:
        print_fn(f"Update failed: {exc}")
        return 1
    except Exception:  # noqa: BLE001
        print_fn("Update failed. Your old version was kept. Please try again later.")
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print_fn(
        f"Updated to {latest}. Your progress, watchlist, research notes, and feedback files were not touched.\n"
        "Close this window and start the mentor again to use the new version."
    )
    return 0
