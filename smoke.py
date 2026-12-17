"""Launch the packaged browser with a disposable profile and synthetic CSVs."""

import os
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from marionette_driver.marionette import Marionette
from marionette_driver.wait import Wait

ROOT = Path(__file__).resolve().parent
EXE = ROOT / "dist/LoweeFox/LoweeFox.exe"
SHOTS = ROOT / "build/shots-0.2.0"


def check_rail(client):
    def click(action):
        selector = "#lf-toggle" if action == "toggle" else f'#lf-rail [data-action="{action}"]'
        client.execute_script("document.querySelector(arguments[0]).click()", script_args=[selector])

    def expect(expression):
        Wait(client, timeout=6).until(lambda c: c.execute_script("return " + expression))

    click("expand")
    expect("document.getElementById('lf-rail').offsetWidth > 150")
    click("toggle")
    expect("document.getElementById('lf-rail').offsetWidth === 0")
    click("toggle")
    expect("document.getElementById('lf-rail').offsetWidth > 150")
    click("bookmarks")
    expect("window.SidebarController.currentID === 'viewBookmarksSidebar'")
    click("history")
    expect("window.SidebarController.currentID === 'viewHistorySidebar'")
    click("history")
    expect("!window.SidebarController.isOpen")
    count = client.execute_script("return gBrowser.tabs.length")
    click("downloads")
    expect("gBrowser.currentURI.spec === 'about:downloads'")
    click("passwords")
    expect("gBrowser.currentURI.spec.startsWith('about:logins')")
    click("downloads")
    expect("gBrowser.currentURI.spec === 'about:downloads'")
    assert client.execute_script("return gBrowser.tabs.length") == count + 1
    click("settings")
    expect("gBrowser.currentURI.spec.startsWith('about:preferences')")
    click("home")
    expect("gBrowser.currentURI.spec === 'about:newtab'")
    time.sleep(2)
    (SHOTS / "sidebar.png").write_bytes(client.screenshot(format="binary", full=False))
    print("Sidebar: visibility, native panels, page navigation and tab reuse passed")


def check(temp):
    profile = temp / "LoweeFox/Profile"
    profile.mkdir(parents=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    (profile / "user.js").write_text(
        f'user_pref("marionette.port", {port});\n'
        'user_pref("remote.prefs.recommended", false);\n'
        'user_pref("browser.toolbars.bookmarks.visibility", "never");\n'
        'user_pref("browser.newtabpage.activity-stream.feeds.topsites", false);\n'
        'user_pref("browser.newtabpage.activity-stream.feeds.section.topstories", false);\n'
        'user_pref("browser.newtabpage.activity-stream.showSponsored", false);\n'
        'user_pref("ui.systemUsesDarkTheme", 1);\n',
        encoding="utf-8",
    )
    subprocess.run([EXE, "-headless", "-no-remote", "-marionette",
                    "-remote-allow-system-access", "-width", "1440", "-height", "890"],
                   env={**os.environ, "LOCALAPPDATA": str(temp)}, check=True)
    client = Marionette(port=port, startup_timeout=45)
    client.start_session(timeout=45)
    try:
        assert Path(client.session["moz:profile"]).samefile(profile)
        client.set_context("chrome")
        title = client.execute_script("return document.title")
        print("Window:", title)
        assert "LoweeFox" in title
        state = client.execute_script("""
            return [Services.policies.isAllowed("appUpdate"),
                    Services.policies.isAllowed("profileImport"),
                    ...["datareporting.healthreport.uploadEnabled", "datareporting.usage.uploadEnabled",
                        "datareporting.policy.dataSubmissionEnabled", "toolkit.telemetry.archive.enabled",
                        "toolkit.telemetry.unified", "toolkit.telemetry.enabled",
                        "app.normandy.enabled"].map(name => Services.prefs.getBoolPref(name, true))];
        """)
        print("Update, import, telemetry:", state)
        assert state[:2] == [False, True] and not any(state[2:])
        client.set_context("content")
        time.sleep(2)
        print("First page:", client.get_url())
        assert client.execute_script("return document.getElementById('migrationWizardDialog')?.open")
        (SHOTS / "migration.png").write_bytes(client.screenshot(format="binary", full=False))
        client.set_context("chrome")
        defaults = client.execute_script("""
            const prefs = Services.prefs;
            return ["signon.rememberSignons", "signon.autofillForms", "signon.generation.enabled"]
              .map(name => prefs.getBoolPref(name));
        """)
        print("Password defaults:", defaults)
        assert all(defaults)
        for page in ("newtab", "logins"):
            client.set_context("content")
            client.navigate(f"about:{page}")
            time.sleep(3)
            if page == "newtab":
                assert client.execute_script("return !!document.querySelector('.wordmark')")
            (SHOTS / f"{page}-content.png").write_bytes(client.screenshot(format="binary", full=False))
            client.set_context("chrome")
            (SHOTS / f"{page}.png").write_bytes(client.screenshot(format="binary", full=False))

        samples = {
            "Chrome": 'name,url,username,password,note\nTest,https://one.invalid/,alice,"a,b",',
            "Edge": 'name,url,username,password\nTest,https://two.invalid/,bob,pw2',
            "Yandex": '\ufeffurl,login,password,comment\nhttps://three.invalid/,тест,пароль,',
            "Firefox": '"url","username","password","httpRealm","formActionOrigin"\n'
                       '"https://four.invalid","test","pw4","","https://four.invalid"',
        }
        for browser, content in samples.items():
            path = temp / f"{browser}.csv"
            path.write_text(content + "\n", encoding="utf-8")
            report = client.execute_async_script("""
                const [file, done] = arguments;
                const {LoginCSVImport} = ChromeUtils.importESModule("resource://gre/modules/LoginCSVImport.sys.mjs");
                LoginCSVImport.importFromCSV(file)
                  .then(rows => done(rows.map(row => row.result)), error => done(error.name));
            """, script_args=[str(path)])
            print(browser, report)
            assert report == ["added"]
        client.set_context("content")
        client.navigate("about:logins")
        time.sleep(1)
        client.set_context("chrome")
        (SHOTS / "imported.png").write_bytes(client.screenshot(format="binary", full=False))
        check_rail(client)
    finally:
        client._request_in_app_shutdown()
        client.delete_session(send_request=False)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            try:
                (profile / "parent.lock").unlink(missing_ok=True)
                break
            except PermissionError:
                time.sleep(0.1)


if __name__ == "__main__":
    SHOTS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as directory:
        check(Path(directory))
