"""message.py DIR: writes a rich message (table, colour, code, about 3 MB of inline image) and its plain text.
message.py DIR check HTML TEXT: compares what came back with what went in."""
import base64
import hashlib
import random
import sys
from pathlib import Path

d = Path(sys.argv[1])


def digest(p):
    p = Path(p)
    b = p.read_bytes() if p.is_file() else b""
    return len(b), hashlib.sha256(b).hexdigest()[:16]


if len(sys.argv) == 2:
    d.mkdir(parents=True, exist_ok=True)
    blob = base64.b64encode(random.Random(1).randbytes(2_300_000)).decode()
    (d / "in.html").write_bytes(
        ("<meta charset='utf-8'><p><strong>Bl\u00e5b\u00e6r</strong> \u2014 <span style='color:#c43'>red</span></p>"
         "<table><tr><td>a</td><td>b</td></tr></table><pre><code>x = 1\n</code></pre>"
         "<img alt='pic' src='data:image/png;base64,%s'>" % blob).encode("utf-8"))
    (d / "in.txt").write_bytes("Bl\u00e5b\u00e6r \u2014 red\na\tb\nx = 1\n".encode("utf-8"))
else:
    for label, want, got in (("html", "in.html", sys.argv[3]), ("text", "in.txt", sys.argv[4])):
        a, b = digest(d / want), digest(got)
        print("RESULT %s: %s (sent %d bytes, read back %d)" % (label, "identical" if a == b else "DIFFERENT", a[0], b[0]))
