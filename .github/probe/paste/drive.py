"""drive.py NAME KEYS OZONE: pastes into a real Chromium with a real keystroke and compares.

KEYS is mac (System Events), xdotool (X server) or mutter (the compositor's own input).
OZONE is x11, wayland or - (macOS). Two runs: the message, then a different one (the control).
Lines starting with RESULT, OFFERS, PAGE, DIFF, CONTROL and FACT are the measurement.
"""
import base64
import hashlib
import http.server
import json
import os
import queue
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import uuid
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBE = HERE.parent
NAME, KEYS, OZONE = sys.argv[1:4]
if os.environ.get("PASTE_LOG"):
    sys.stdout = open(os.environ["PASTE_LOG"], "w", encoding="utf-8", buffering=1)
else:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
MAC = sys.platform == "darwin"
WORK = Path(tempfile.mkdtemp())
ready, results = queue.Queue(), queue.Queue()


def say(*parts):
    print(*parts, flush=True)


def run(*argv, timeout=30, binary=False):
    try:
        r = subprocess.run(argv, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, b"" if binary else "", "timed out"
    out = r.stdout if binary else r.stdout.decode("utf-8", "replace").strip()
    return r.returncode, out, r.stderr.decode("utf-8", "replace").strip()[-300:]


def png(w, h, seed):
    rnd = random.Random(seed)
    raw = b"".join(b"\0" + rnd.randbytes(w * 3) for _ in range(h))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def message(title):
    # A fresh nonce for every run: the page cannot know it in advance.
    nonce = uuid.uuid4().hex[:12]
    pic = base64.b64encode(png(880, 870, 1)).decode()
    html = ("<meta charset='utf-8'><h1>%s Bl\u00e5b\u00e6r \u2014 %s</h1><h2>Second heading</h2>"
            "<p><strong>bold</strong> and <span style='color:#c43'>red</span></p>"
            "<ul><li>one</li><li>two</li></ul><ol><li>first</li></ol>"
            "<table><tr><th>k</th><th>v</th></tr><tr><td>a</td><td>b</td></tr></table>"
            "<pre><code>x = 1\n  y = 2\n</code></pre>"
            "<img alt='pic' width='880' height='870' src='data:image/png;base64,%s'>") % (title, nonce, pic)
    text = "%s Bl\u00e5b\u00e6r \u2014 %s\nSecond heading\nbold and red\n- one\n- two\n1. first\nk\tv\na\tb\nx = 1\n  y = 2\n" % (title, nonce)
    return nonce, html, text


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = (HERE / "page.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        (ready if self.path == "/ready" else results).put(data)
        self.send_response(204)
        self.end_headers()

    def log_message(self, *a):
        pass


def browser():
    if MAC:
        for app in ("Chromium", "Google Chrome"):
            exe = Path("/Applications/%s.app/Contents/MacOS/%s" % (app, app))
            if exe.is_file():
                rc, out, _ = run(str(exe), "--version")
                if rc == 0:
                    say("FACT browser:", out)
                    return app, str(exe)
    else:
        for name in ("chromium", "google-chrome", "chromium-browser"):
            exe = shutil.which(name)
            if exe:
                rc, out, err = run(exe, "--version")
                say("FACT %s --version: rc %d %s" % (name, rc, out or err))
                if rc == 0:
                    return name, exe
    raise SystemExit("RESULT no browser found")


def mutter_session():
    from gi.repository import Gio, GLib
    name = "org.gnome.Mutter.RemoteDesktop"
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    path = bus.call_sync(name, "/org/gnome/Mutter/RemoteDesktop", name, "CreateSession",
                         None, None, 0, 10000, None).unpack()[0]
    bus.call_sync(name, path, name + ".Session", "Start", None, None, 0, 10000, None)

    def press():
        for sym, down in ((0xffe3, True), (0x76, True), (0x76, False), (0xffe3, False)):
            bus.call_sync(name, path, name + ".Session", "NotifyKeyboardKeysym",
                          GLib.Variant("(ub)", (sym, down)), None, 0, 10000, None)
            time.sleep(0.05)
    return press


def keystroke(press, attempt, pid):
    if KEYS == "mac":
        rc, _, err = run("osascript", "-e", 'tell application "System Events" to set frontmost of '
                         "(first process whose unix id is %d) to true" % pid, timeout=20)
        say("FACT bring the browser to the front: rc %d %s" % (rc, err))
        time.sleep(1)
        rc, out, _ = run("lsappinfo", "front")
        _, info, _ = run("lsappinfo", "info", "-only", "name", out)
        say("FACT frontmost before the key:", info)
        if attempt == 1:
            rc, out, err = run("osascript", "-e", 'tell application "System Events" to keystroke "v" using command down')
            say("FACT System Events Cmd+V: rc %d %s" % (rc, err))
        else:
            # Second attempt: post the key events directly. 9 is the V key, 1 << 20 the Command flag.
            rc, out, err = run("osascript", "-l", "JavaScript", "-e",
                               "ObjC.import('CoreGraphics'); for (const down of [true, false]) {"
                               " const e = $.CGEventCreateKeyboardEvent(null, 9, down);"
                               " $.CGEventSetFlags(e, 1 << 20); $.CGEventPost(0, e); delay(0.1); }")
            say("FACT CGEvent Cmd+V: rc %d %s" % (rc, err))
    elif KEYS == "mutter":
        press()
        say("FACT Ctrl+V sent through the compositor's remote desktop input")
    else:
        rc, win, err = run("xdotool", "search", "--onlyvisible", "--name", "paste probe")
        say("FACT X windows of the page: rc %d count %d" % (rc, len(win.split())))
        if win:
            rc, _, err = run("xdotool", "windowfocus", "--sync", win.split()[-1], timeout=10)
            say("FACT xdotool windowfocus: rc %d %s" % (rc, err))
        rc, _, err = run("xdotool", "key", "--clearmodifiers", "ctrl+v")
        say("FACT xdotool Ctrl+V: rc %d %s" % (rc, err))


def digest(s):
    b = s.encode("utf-8")
    return "%d bytes sha256 %s" % (len(b), hashlib.sha256(b).hexdigest()[:16])


def collapse(s):
    return re.sub(r"[A-Za-z0-9+/=]{100,}", lambda m: "[%d base64 chars]" % len(m.group()), s)


def compare(label, want, got):
    if want == got:
        say("RESULT %s: identical (%s)" % (label, digest(want)))
        return
    say("RESULT %s: DIFFERENT (written %s; pasted %s)" % (label, digest(want), digest(got)))
    i = next((n for n, (a, b) in enumerate(zip(want, got)) if a != b), min(len(want), len(got)))
    say("DIFF %s first at char %d; written %s; pasted %s"
        % (label, i, ascii(want[max(0, i - 40):i + 80]), ascii(got[max(0, i - 40):i + 80])))
    at = got.find(want)
    say("DIFF %s written is inside pasted: %s%s" % (label, at >= 0, " at %d" % at if at >= 0 else ""))


def set_clipboard(html, text):
    (WORK / "in.html").write_bytes(html.encode("utf-8"))
    (WORK / "in.txt").write_bytes(text.encode("utf-8"))
    if MAC:
        rc, out, err = run("osascript", "-l", "JavaScript", str(PROBE / "setclip.js"),
                           str(WORK / "in.html"), str(WORK / "in.txt"))
        say("FACT clipboard write: rc %d %s %s" % (rc, out, err))
        run("osascript", "-l", "JavaScript", str(PROBE / "getclip.js"), str(WORK / "o.html"), str(WORK / "o.txt"))
        got = (WORK / "o.html").read_bytes()
    else:
        # Not captured: the detached owner would hold the pipes open.
        r = subprocess.run(["/usr/bin/python3", "-B", str(PROBE / "start_owner.py"),
                            str(WORK / "in.html"), str(WORK / "in.txt")], stdout=subprocess.PIPE, text=True, timeout=30)
        say("FACT clipboard owner:", r.stdout.strip())
        _, got, _ = run("xclip", "-o", "-selection", "clipboard", "-t", "text/html", binary=True)
    say("RESULT read by another process before the paste, html: %s"
        % ("identical" if got == html.encode("utf-8") else "DIFFERENT (%d bytes)" % len(got)))


def paste(case, exe, app, html, text, press, port):
    set_clipboard(html, text)
    profile = tempfile.mkdtemp(prefix="paste-profile-")
    args = ["--user-data-dir=" + profile, "--no-first-run", "--no-default-browser-check",
            "--disable-search-engine-choice-screen", "--window-size=1000,700",
            "http://127.0.0.1:%d/" % port]
    for q in (ready, results):
        while not q.empty():
            q.get()
    log = open(WORK / "browser.log", "ab")
    first = ["--use-mock-keychain"] if MAC else ["--password-store=basic", "--ozone-platform=" + OZONE]
    # The binary is started directly: "open -na" did not return on GitHub's Macs.
    proc = subprocess.Popen([exe, *first, *args], stdout=log, stderr=log)
    try:
        try:
            r = ready.get(timeout=45)
        except queue.Empty:
            say("FACT the page never loaded; the browser said:",
                (WORK / "browser.log").read_bytes()[-1500:].decode("utf-8", "replace"))
            if MAC:
                say("RESULT %s: the page never loaded" % case)
                return None
            proc.kill()
            say("FACT trying once more with --no-sandbox")
            proc = subprocess.Popen([exe, "--no-sandbox", *first, *args], stdout=log, stderr=log)
            try:
                r = ready.get(timeout=45)
            except queue.Empty:
                say("RESULT %s: the page never loaded" % case)
                return None
        say("FACT page ready, has focus: %s; %s" % (r["focus"], r["agent"]))
        time.sleep(2)
        for attempt in (1, 2):
            keystroke(press, attempt, proc.pid)
            try:
                return results.get(timeout=10)
            except queue.Empty:
                say("FACT no paste event after keystroke %d" % attempt)
        say("RESULT %s: NO PASTE EVENT" % case)
        return None
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
        run("pkill", "-f", profile)
        if not MAC:
            run("pkill", "-f", str(PROBE / "owner.py"))
        time.sleep(2)


def main():
    say("FACT case:", NAME, "keys", KEYS, "ozone", OZONE)
    app, exe = browser()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    press = mutter_session() if KEYS == "mutter" else None
    nonce, html, text = message("Report")
    other_nonce, other_html, other_text = message("Control")
    for case, h, t in (("message", html, text), ("control", other_html, other_text)):
        say("==== %s run" % case)
        r = paste(case, exe, app, h, t, press, server.server_address[1])
        if r is None:
            continue
        say("OFFERS types %s files %s" % (" | ".join(r["types"]), r["files"]))
        say("FACT paste event trusted: %s; keys seen by the page: %s; page before paste: %s"
            % (r["trusted"], r["keys"], ascii(r["before"])))
        if case == "control":
            say("CONTROL compared with the FIRST message, expected DIFFERENT")
            compare("control-html", html, r["html"])
            compare("control-text", text, r["text"])
            say("CONTROL compared with what this run wrote")
        compare(case + "-html", h, r["html"])
        compare(case + "-text", t, r["text"])
        say("RESULT %s nonce in pasted html: first %s, control %s"
            % (case, nonce in r["html"], other_nonce in r["html"]))
        say("PAGE counts %s" % r["count"])
        say("PAGE images (start of src, src length, natural width, height) %s" % r["images"])
        say("PAGE shown text %s" % ascii(r["shown"][:400]))
        say("PAGE innerHTML (%d chars) %s" % (len(r["after"]), ascii(collapse(r["after"])[:2500])))
    server.shutdown()


try:
    main()
except Exception:
    say("RESULT the driver failed:", traceback.format_exc()[-1500:])
    sys.exit(1)
