"""Exercise an installed APK on the disposable GitHub Actions emulator."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from subprocess import check_output
from threading import Event, Thread
import re
import xml.etree.ElementTree as ET


PACKAGE = "io.github.i114rk.loweefox"
ACTIVITY = PACKAGE + "/.BrowserActivity"
loaded = Event()


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/rendered":
            loaded.set()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        if self.path == "/":
            self.wfile.write(b"""<!doctype html><meta name="viewport" content="width=device-width">
                <title>LoweeFox Test</title><h1>LoweeFox / GeckoView</h1>
                <script>requestAnimationFrame(() => fetch('/rendered'))</script>""")


def adb(*args):
    return check_output(["adb", *args], timeout=90)


def element(name):
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    tree = ET.fromstring(adb("exec-out", "cat", "/sdcard/ui.xml"))
    node = tree.find(f".//*[@resource-id='{PACKAGE}:id/{name}']")
    assert node is not None, f"Missing browser control: {name}"
    return node.attrib


def screenshot(name):
    Path(f"shots/{name}.png").write_bytes(adb("exec-out", "screencap", "-p"))


def test():
    print(adb("install", "-r", str(next(Path.cwd().glob("LoweeFox-*.apk")))).decode())
    adb("shell", "am", "start", "-W", "-n", ACTIVITY)
    bounds = element("add")["bounds"]
    screenshot("home")
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", bounds))
    adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
    assert element("tabs")["text"] == "2"
    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        port = server.server_port
        Thread(target=server.serve_forever, daemon=True).start()
        adb("reverse", f"tcp:{port}", f"tcp:{port}")
        url = f"http://127.0.0.1:{port}/"
        adb("shell", "am", "start", "-W", "-n", ACTIVITY, "-a", "android.intent.action.VIEW", "-d", url)
        assert loaded.wait(45), "Gecko did not execute the local test page"
        assert element("url")["text"] == url
        screenshot("page")
        server.shutdown()


if __name__ == "__main__":
    Path("shots").mkdir(exist_ok=True)
    try:
        test()
    except Exception:
        screenshot("failure")
        print(adb("logcat", "-d", "-b", "crash").decode(errors="replace"))
        raise
