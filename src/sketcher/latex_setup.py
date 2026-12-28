"""Finds LaTeX for PyX, or installs a private copy on Linux and Windows.

Run this once on a computer without LaTeX (no admin rights needed):

    python -c "import sketcher; sketcher.install_latex()"

It downloads TinyTeX, a small TeX Live, into the user's own folder. Nothing else
on the system is changed: initiate_canvas() finds the folder by itself.
"""

import glob
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

__all__ = ["find_latex", "install_latex"]

# To update, take the file names and SHA-256 sums from
# https://github.com/rstudio/tinytex-releases/releases
_VERSION = "v2026.12.04"
_URL = "https://github.com/rstudio/tinytex-releases/releases/download"
_BUNDLES = {
    "windows": (
        f"TinyTeX-1-windows-{_VERSION}.exe",
        "2b2293bfbdf03557b5a680f32a6aaee7f35ec9653a776c4e215522b83155e8c0",
    ),
    "linux-x86_64": (
        f"TinyTeX-1-linux-x86_64-{_VERSION}.tar.xz",
        "13d4d59352f1a16c93bc982ac5c6d23f4b6b8f3c9b3f6399d7a75f28c0ead03f",
    ),
    "linux-arm64": (
        f"TinyTeX-1-linux-arm64-{_VERSION}.tar.xz",
        "ab5174fd70b58286c20861129026f9de0943fdc04705b6db9d18018e4e7e313a",
    ),
}

# PyX starts latex and asks kpsewhich where the fonts are
_PROGRAMS = ("latex", "kpsewhich")
_NEEDED_FILES = ("amsmath.sty", "amssymb.sty", "cmr10.tfm", "cmr10.pfb", "pdftex.map")


def _install_dir():
    """The usual TinyTeX folder, so an existing TinyTeX is found as well."""
    if os.name != "nt":
        return os.path.expanduser("~/.TinyTeX")
    base = os.environ.get("APPDATA", "")
    if not re.fullmatch(r"[!-~]+", base):
        # TeX has trouble with spaces and accents in its own path
        base = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
    return os.path.join(base, "TinyTeX")


def _known_locations():
    patterns = [os.path.join(_install_dir(), "bin", "*")]
    if os.name == "nt":
        patterns += [
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\MiKTeX\miktex\bin\x64"),
            os.path.expandvars(r"%PROGRAMFILES%\MiKTeX\miktex\bin\x64"),
            r"C:\texlive\*\bin\win*",
        ]
    else:
        patterns += ["/usr/local/texlive/*/bin/*", "/opt/texlive/*/bin/*"]
    for pattern in patterns:
        yield from sorted(glob.glob(pattern), reverse=True)  # newest year first


def find_latex():
    """Returns the path of latex, or None if there is no usable LaTeX.

    If LaTeX is installed but not on the PATH, its folder is added to the PATH of
    this Python process, so that PyX can find it.
    """
    if not all(shutil.which(program) for program in _PROGRAMS):
        for folder in _known_locations():
            if all(shutil.which(program, path=folder) for program in _PROGRAMS):
                os.environ["PATH"] = folder + os.pathsep + os.environ.get("PATH", "")
                break
        else:
            return None
    return shutil.which("latex")


def require_latex():
    """Raises an error that explains what to do if LaTeX is missing."""
    if find_latex() is None:
        raise RuntimeError(
            "LaTeX was not found, and PyX needs it. Install it once with\n"
            '    python -c "import sketcher; sketcher.install_latex()"\n'
            "or install MiKTeX or TeX Live yourself."
        )


def _pick_bundle():
    machine = platform.machine().lower()
    if sys.platform == "win32":
        return _BUNDLES["windows"]
    if sys.platform.startswith("linux"):
        if machine in ("x86_64", "amd64"):
            return _BUNDLES["linux-x86_64"]
        if machine in ("aarch64", "arm64"):
            return _BUNDLES["linux-arm64"]
    raise RuntimeError(
        f"There is no automatic LaTeX install for {sys.platform} ({machine}). "
        "Please install TeX Live yourself."
    )


def _download(url, filename, sha256):
    digest = hashlib.sha256()
    done = shown = 0
    with urllib.request.urlopen(url, timeout=60) as response, open(filename, "wb") as out:
        total = int(response.headers.get("Content-Length") or 0)
        while chunk := response.read(1 << 18):
            out.write(chunk)
            digest.update(chunk)
            done += len(chunk)
            if total and done * 10 // total > shown:
                shown = done * 10 // total
                print(f"  {shown * 10}% of {total / 1e6:.0f} MB", flush=True)
    if digest.hexdigest() != sha256:
        raise RuntimeError("The download is damaged or incomplete. Please try again.")


def _unpack(archive, folder):
    """Unpacks the bundle and returns the TinyTeX folder inside it."""
    if archive.endswith(".exe"):
        # A self-extracting 7-Zip archive, which unpacks into the current folder
        subprocess.run([archive, "-y"], cwd=folder, check=True, stdout=subprocess.DEVNULL)
        return os.path.join(folder, "TinyTeX")
    with tarfile.open(archive) as tar:
        if hasattr(tarfile, "data_filter"):
            tar.extractall(folder, filter="data")
        else:
            tar.extractall(folder)
    return os.path.join(folder, ".TinyTeX")


def _check():
    """Makes sure that latex starts and that the files PyX needs are there."""
    subprocess.run(["latex", "--version"], check=True, stdout=subprocess.DEVNULL)
    for name in _NEEDED_FILES:
        found = subprocess.run(["kpsewhich", name], stdout=subprocess.PIPE).stdout.strip()
        if not found:
            raise RuntimeError(f"LaTeX is installed, but {name} is missing.")


def install_latex():
    """Installs TinyTeX for the current user, unless there already is a LaTeX.

    Returns the path of latex.
    """
    latex = find_latex()
    if latex is not None:
        # print(f"LaTeX is already installed: {latex}")
        return latex

    name, sha256 = _pick_bundle()
    target = _install_dir()
    if os.path.exists(target):
        raise RuntimeError(f"{target} exists but does not work. Delete it and try again.")

    parent = os.path.dirname(target)
    os.makedirs(parent, exist_ok=True)
    # Unpack next to the target and move it when complete, so an interrupted
    # install never leaves a broken LaTeX behind.
    with tempfile.TemporaryDirectory(
        prefix="tinytex-", dir=parent, ignore_cleanup_errors=True
    ) as temp:
        archive = os.path.join(temp, name)
        print(f"Downloading {name} ...", flush=True)
        _download(f"{_URL}/{_VERSION}/{name}", archive, sha256)
        print("Unpacking ...", flush=True)
        shutil.move(_unpack(archive, temp), target)

    latex = find_latex()
    if latex is None:
        raise RuntimeError(f"The install in {target} is incomplete. Delete it and try again.")
    _check()
    print(f"LaTeX is ready: {latex}")
    return latex
