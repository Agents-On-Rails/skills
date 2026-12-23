"""Owns the X11 clipboard and offers HTML and plain text until another program takes it."""
import sys

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

if not Gtk.init_check():
    sys.exit(3)
html, text = (GLib.Bytes.new(open(p, "rb").read()) for p in sys.argv[1:3])
P = Gdk.ContentProvider
union = P.new_union([P.new_for_bytes("text/html", html),
                     P.new_for_bytes("text/plain;charset=utf-8", text),
                     P.new_for_bytes("text/plain", text)])
display = Gdk.Display.get_default()
clip = display.get_clipboard()
if not clip.set_content(union):
    sys.exit(4)
loop = GLib.MainLoop()
clip.connect("changed", lambda c: None if c.is_local() else loop.quit())
display.sync()
print("ready on %s" % type(display).__name__, flush=True)
loop.run()
