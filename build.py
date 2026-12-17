"""Build the Russian Windows x64 edition of LoweeFox."""

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path
from urllib.parse import quote

from PIL import Image
from resvg_py import svg_to_bytes

from omni import repack

ROOT = Path(__file__).resolve().parent
VERSION = (ROOT / "VERSION").read_text().strip()
ESR = "153.9.0esr"
SHA512 = (
    "b4c716e2ead8e18d5fd712c50c940ab0f806975d52715d4d647a00ce2734d621"
    "817bcb7b9df700c6bd2478c94d68737c701aecc6c308837055e96c2723bedecc"
)
NSIS_SHA512 = (
    "54a3228b361d98d749396a511b3e2dae5e250fef81bd83f68ab017a4c8a585e5"
    "0fd2973dde22a5580a0ff38dd596b6a3f181b5f42567d23f9d0a8fe1511cfdf9"
)
BUILD = ROOT / "build"
DIST = ROOT / "dist"
UI = ROOT / "ui"
LOGO = (ROOT / "branding/fox.svg").read_text(encoding="utf-8")
PRIVATE = LOGO.replace("#ffbf35", "#db94ff").replace("#ff7324", "#9542ee").replace("#ef354e", "#5533bf")
WORDMARK = (ROOT / "branding/wordmark.svg").read_bytes()


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def download(filename, url, sha512):
    installer = BUILD / "downloads" / filename
    installer.parent.mkdir(parents=True, exist_ok=True)
    if not installer.exists():
        partial = installer.with_suffix(".part")
        run("curl.exe", "-fsSL", "--retry", "3", "-o", partial, url)
        partial.replace(installer)
    with installer.open("rb") as file:
        if hashlib.file_digest(file, "sha512").hexdigest() != sha512:
            raise ValueError(f"Wrong SHA512: {installer}")
    return installer


def png(size, private=False):
    return svg_to_bytes(svg_string=PRIVATE if private else LOGO, width=size, height=size)


def replace_once(data, old, new):
    if data.count(old) != 1:
        raise ValueError(f"Unexpected Firefox source for {old!r}")
    return data.replace(old, new)


def toolkit_resource(name, data):
    if name.endswith(".ftl"):
        return clean_labels(data)
    if name != "modules/LoginCSVImport.sys.mjs":
        return data
    # Accept alternate export headings while keeping Gecko's conflict checks,
    # file picker, validation, duplicate handling and storage.
    data = replace_once(data, b'["url", "login_uri"]', b'["url", "login_uri", "website", "site"]')
    data = replace_once(data, b'["username", "login_username"]', b'["username", "login_username", "login"]')
    return replace_once(data, b"lazy.CSV.parse(csvString, delimiter)",
                        rb'lazy.CSV.parse(csvString.replace(/^\uFEFF/, ""), delimiter)')


def clean_labels(data):
    # Only human-readable text. Keep Fluent identifiers, URLs and internal
    # domains untouched (including certificate and extension security checks).
    if b"Mozilla" not in data:
        return data
    data = data.replace(b"Mozilla Developer Network", b"MDN Web Docs")
    data = data.replace(b"Mozilla Firefox", b"Firefox").replace(b"Mozilla Foundation", b"Mozilla")
    return re.sub(rb"(?<![\w./-])Mozilla(?![\w-]|\.[a-z])", b"Firefox", data)


def localize(name, data):
    ru = "/ru/" in name
    if name.endswith("/branding/brand.ftl"):
        data = data.replace(b"-vendor-short-name = Mozilla", b"-vendor-short-name = LoweeFox")
        return re.sub(rb"(?m)^(-brand-[\w-]+ = )(?:Mozilla )?Firefox$", rb"\1LoweeFox", data)
    if name.endswith("/branding/brand.properties"):
        return data.replace(b"Mozilla Firefox", b"LoweeFox").replace(b"Firefox", b"LoweeFox")
    if name.endswith("/browser/aboutDialog.ftl"):
        data = replace_once(data, b"aboutDialog-version = ",
                            f"aboutDialog-version = {VERSION}  /  Firefox ESR ".encode())
        text = ("Браузер на движке Gecko. Чтобы обновить LoweeFox, запустите установщик новой версии."
                if ru else "Powered by Gecko. Run a newer LoweeFox installer to update.")
        return re.sub(rb"(?m)^community-2 = .+$", f"community-2 = {text}".encode(), data)
    if name.endswith("/browser/aboutLogins.ftl"):
        steps = ([
            "Экспортируйте пароли из прежнего браузера в файл CSV.",
            "Выберите файл ниже и проверьте сводку импорта.",
            'После переноса удалите CSV. <a data-l10n-name="passwords-help-link">Справка по паролям</a>',
        ] if ru else [
            "Export passwords from your previous browser to CSV.",
            "Select the file below and check the import summary.",
            'Delete the CSV after importing. <a data-l10n-name="passwords-help-link">Password help</a>',
        ])
        for key, step in zip(("fxa2", "fxa-settings", "fxa-passwords-help"), steps):
            prefix = f"login-intro-instructions-{key} = ".encode()
            data = re.sub(b"(?m)^" + prefix + b".+$", prefix + step.encode(), data)
        hint = ('Для Chrome, Edge, Яндекс Браузера и Firefox выберите '
                '<a data-l10n-name="import-file-link">CSV-файл с паролями</a>. '
                'Также можно <a data-l10n-name="import-browser-link">открыть мастер импорта</a>.'
                if ru else 'Choose a <a data-l10n-name="import-file-link">password CSV</a> from '
                'Chrome, Edge, Yandex Browser or Firefox, or open the '
                '<a data-l10n-name="import-browser-link">import wizard</a>.')
        return re.sub(rb"(?m)^about-logins-intro-import3 = .+$",
                      f"about-logins-intro-import3 = {hint}".encode(), data)
    return clean_labels(data) if name.endswith(".ftl") else data


def browser_resource(name, data):
    if name.endswith((".ftl", ".properties")):
        return localize(name, data)
    if name.endswith(("/branding/about-logo.svg", "/assets/firefox.svg", "/assets/splash-logo.svg")):
        return LOGO.encode()
    if name.endswith(("/branding/about-wordmark.svg", "/branding/firefox-wordmark.svg")):
        return WORDMARK
    if "/branding/" in name and name.endswith(".png"):
        with Image.open(BytesIO(data)) as original:
            size = original.size
        logo = png(min(size), "-private" in name)
        if size[0] == size[1]:
            return logo
        canvas = Image.new("RGBA", size)
        canvas.paste(Image.open(BytesIO(logo)), ((size[0] - size[1]) // 2, 0))
        out = BytesIO()
        canvas.save(out, "PNG")
        return out.getvalue()
    if name.endswith("/activity-stream.css"):
        return data + b"\n" + (UI / "newtab.css").read_bytes()
    if name.endswith("/branding/aboutDialog.css"):
        return data.replace(b"#20123a", b"#201925") + b"""
#updateDeck, #updateIcon, #release, #currentChannelText, #contributeDesc,
#submit-feedback, #aboutDialogHelpLink, #releasenotes, #trademark,
.bottom-link:not([href="about:license"]) { display: none !important; }
#version { font-size: 15px; font-weight: bold; }
"""
    if name.endswith("/browser/default-bookmarks.html"):
        return data.split(b"<dl>")[0] + b"<dl></dl></body></html>"
    if name.endswith("/preferences/preferences.css"):
        return data + b"""
[groupid="updates"], [groupid="dataCollection"], [data-srd-groupid="dataCollection"] {
  display: none !important;
}
"""
    if name.endswith("/browser/browser.xhtml"):
        data = replace_once(data, b'<html id="main-window"', b'<html id="main-window" icon="main-window"')
        data = replace_once(data, b"</head>", b"""
  <link rel="stylesheet" href="chrome://browser/skin/loweefox.css"/>
  <script src="chrome://browser/content/loweefox.js"></script>
</head>""")
        tabs = b'<hbox id="TabsToolbar-customization-target" flex="1">'
        data = replace_once(data, tabs, b"""
      <html:button id="lf-toggle" type="button" aria-controls="lf-rail" aria-label="LoweeFox"/>
      """ + tabs)
        browser = b'<hbox flex="1" id="browser">'
        data = replace_once(data, browser, browser + (BUILD / "sidebar.xhtml").read_bytes())
        anchor = b'<toolbarbutton id="appMenu-passwords-button"'
        return replace_once(data, anchor, b"""
      <toolbarbutton id="loweefox-import" class="subviewbutton"
                     data-l10n-id="menu-file-import-from-another-browser"
                     command="cmd_file_importFromAnotherBrowser"/>
      """ + anchor)
    if name == "defaults/preferences/firefox-branding.js":
        data = replace_once(data, b'"about:welcome"', b'"about:preferences#general-migrate-autoclose"')
        return data + b"\n" + (ROOT / "branding/privacy.js").read_bytes()
    return data


def compile_rust(source, target, *options):
    flags = []
    kits = Path(os.environ["ProgramFiles(x86)"]) / "Windows Kits/10"
    if not shutil.which("link.exe"):
        # Standalone Build Tools can be present without VS registration.
        tools = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio"
        paths = list(tools.glob("*/*/VC/Tools/MSVC/*/bin/Hostx64/x64/link.exe"))
        if paths:
            linker = max(paths)
            sdk = max(kits.glob("Lib/*/um/x64")).parents[1]
            flags = ["-C", f"linker={linker}", "-L", f"native={linker.parents[3] / 'lib/x64'}",
                     "-L", f"native={sdk / 'um/x64'}", "-L", f"native={sdk / 'ucrt/x64'}"]
    run("rustc", "--edition=2021", "-O", "-C", "panic=abort",
        *flags, *options, source, "-o", target)
    target.with_suffix(".pdb").unlink(missing_ok=True)


def build_interface(app):
    compile_rust("src/sidebar.rs", BUILD / "sidebar.exe")
    run(BUILD / "sidebar.exe", BUILD / "sidebar.xhtml")
    repack(app / "browser/omni.ja", browser_resource, {
        "chrome/browser/skin/classic/browser/loweefox.css": (UI / "browser.css").read_bytes(),
        "chrome/browser/content/browser/loweefox.js": (UI / "sidebar.js").read_bytes(),
        "chrome/browser/content/branding/ember.png": svg_to_bytes(svg_path=str(UI / "ember.svg"), width=2560),
    })


def build_launcher(folder):
    icon = BUILD / "LoweeFox.ico"
    Image.open(BytesIO(png(256))).save(icon, sizes=[(i, i) for i in (16, 24, 32, 48, 64, 128, 256)])
    icons = folder / "app/browser/chrome/icons/default"
    icons.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(icon, icons / "main-window.ico")
    tiles = folder / "app/browser/VisualElements"
    for file in tiles.glob("*.png"):
        file.write_bytes(png(int(file.stem.split("_")[-1]), file.name.startswith("PrivateBrowsing")))

    kits = Path(os.environ["ProgramFiles(x86)"]) / "Windows Kits/10"
    rc = shutil.which("rc.exe") or max(kits.glob("bin/*/x64/rc.exe"))
    rc_template = (ROOT / "src/launcher.rc").read_text()
    (BUILD / "launcher.rc").write_text(rc_template.replace("@VERSION@", VERSION)
                                       .replace("@NUMBERS@", VERSION.replace(".", ",") + ",0"))
    run(rc, "/nologo", "/fo", "build/launcher.res", "build/launcher.rc")
    compile_rust("src/main.rs", folder / "LoweeFox.exe", "-C", "link-arg=build/launcher.res")


def setup(version=VERSION, test=False):
    nsis = download("nsis.7z", "https://github.com/electron-userland/electron-builder-binaries/"
                    "releases/download/nsis-3.0.4.1/nsis-3.0.4.1.7z", NSIS_SHA512)
    seven_zip = shutil.which("7z.exe") or Path(os.environ["ProgramFiles"]) / "7-Zip/7z.exe"
    run(seven_zip, "x", nsis, f"-o{BUILD / 'nsis'}", "-y", "-bso0")
    flags = ["/DTEST"] if test else []
    run(BUILD / "nsis/Bin/makensis.exe", "/V2", "/INPUTCHARSET", "UTF8",
        f"/DVERSION={version}", *flags, "setup.nsi")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--unpacked", action="store_true", help="Build just the runnable directory")
    args = parser.parse_args()
    filename = f"Firefox Setup {ESR}.exe"
    url = f"https://archive.mozilla.org/pub/firefox/releases/{ESR}/win64/ru/{quote(filename)}"
    installer = download(filename, url, SHA512)
    seven_zip = shutil.which("7z.exe") or Path(os.environ["ProgramFiles"]) / "7-Zip/7z.exe"
    DIST.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        folder = Path(tmp) / "LoweeFox"
        app = folder / "app"
        folder.mkdir()
        run(seven_zip, "x", installer, f"-o{tmp}", "core\\*", "-y", "-bso0")
        (Path(tmp) / "core").rename(app)
        (app / "distribution").mkdir(exist_ok=True)
        shutil.copyfile(ROOT / "branding/policies.json", app / "distribution/policies.json")
        for item in ("updater.exe", "updater.ini", "maintenanceservice_installer.exe",
                     "maintenanceservice.exe", "default-browser-agent.exe", "pingsender.exe"):
            (app / item).unlink(missing_ok=True)
        repack(app / "omni.ja", toolkit_resource)
        build_interface(app)
        build_launcher(folder)
        shutil.copyfile(ROOT / "README.md", folder / "README.txt")
        target = DIST / folder.name
        if target.exists():
            target.rename(Path(tmp) / "previous")
        folder.rename(target)

    if args.unpacked:
        print(target / "LoweeFox.exe")
        return
    package(target)


def package(target):
    seven_zip = shutil.which("7z.exe") or Path(os.environ["ProgramFiles"]) / "7-Zip/7z.exe"
    archive = DIST / f"LoweeFox-{VERSION}-win64-ru.zip"
    archive.unlink(missing_ok=True)
    run(seven_zip, "a", "-tzip", "-mx=5", "-mmt=3", "-bso0", archive, target)
    run(seven_zip, "t", "-bso0", archive)
    setup()
    print(DIST / f"LoweeFox-{VERSION}-Setup.exe")
    print(target / "LoweeFox.exe")
    print(archive)


if __name__ == "__main__":
    main()
