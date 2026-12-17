"""Exercise the same NSIS upgrade path without touching the user's install."""

import subprocess
from zipfile import ZipFile
from pathlib import Path
from tempfile import TemporaryDirectory

from build import BUILD, DIST, VERSION, setup


def install(executable, success=True):
    result = subprocess.run([executable, "/S"], timeout=100)
    assert (result.returncode == 0) == success, result.returncode


def test_setup():
    setup(test=True)
    with TemporaryDirectory(dir=BUILD) as folder:
        root = Path(folder)
        exe = root / "Setup.exe"
        (BUILD / "test-setup.exe").rename(exe)
        target = root / "test-install/LoweeFox"
        install(exe)
        marker = target / "install.ini"
        assert (target / "LoweeFox.exe").is_file()
        assert VERSION in marker.read_text()
        profile = root / "test-install/Profile"
        profile.mkdir()
        (profile / "sentinel").write_text("keep")
        # Use the actual 0.1.0 payload when available. NSIS adds the marker.
        previous = DIST / "LoweeFox-0.1.0-win64-ru.zip"
        if previous.exists():
            with ZipFile(previous) as archive:
                archive.extractall(target.parent)
            print("Upgrade from", previous.name)
        marker.write_text("[LoweeFox]\nVersion=0.1.0\n")
        stale = target / "app/obsolete.dll"
        stale.write_bytes(b"old")
        install(exe)
        assert VERSION in marker.read_text()
        assert not stale.exists()
        assert (target / "app/firefox.exe").is_file()
        assert (target / "LoweeFox.exe").read_bytes() == (DIST / "LoweeFox/LoweeFox.exe").read_bytes()
        assert (profile / "sentinel").read_text() == "keep"
        marker.write_text("[LoweeFox]\nVersion=9.0.0\n")
        install(exe, success=False)
        assert "9.0.0" in marker.read_text()
        print("Fresh install, upgrade, profile retention and downgrade protection passed")


if __name__ == "__main__":
    test_setup()
