"""Reads the clipboard from inside GNOME's compositor, through the interface its remote desktop uses.

This is the compositor's own view, the one it hands to Wayland programs, and it needs no window focus.
Writes the HTML and text of the first rich offer to argv[1] and argv[2]; prints every change of owner.
"""
import os
import sys

from gi.repository import Gio, GLib

NAME = "org.gnome.Mutter.RemoteDesktop"
SESSION = NAME + ".Session"
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
path = bus.call_sync(NAME, "/org/gnome/Mutter/RemoteDesktop", NAME, "CreateSession", None, None, 0, 10000, None).unpack()[0]
seen = 0


def read(mime):
    r, fds = bus.call_with_unix_fd_list_sync(NAME, path, SESSION, "SelectionRead", GLib.Variant("(s)", (mime,)),
                                             None, 0, 10000, None, None)
    fd = fds.get(r.unpack()[0])
    os.set_blocking(fd, True)          # the compositor hands over a non-blocking pipe
    with os.fdopen(fd, "rb") as f:
        return f.read()


def changed(_bus, _sender, _path, _iface, _signal, params):
    global seen
    seen += 1
    types = params.unpack()[0].get("mime-types", ())
    types = types[0] if types and isinstance(types[0], (list, tuple)) else types
    print("CHANGE %d offers: %s" % (seen, " | ".join(types) or "nothing"), flush=True)
    for mime, out in (("text/html", sys.argv[1]), ("text/plain;charset=utf-8", sys.argv[2])):
        if mime in types:
            try:
                data = read(mime)
            except GLib.Error as e:
                print("  read %s failed: %s" % (mime, e.message), flush=True)
                continue
            print("  read %s: %d bytes" % (mime, len(data)), flush=True)
            if "text/html" in types:
                with open(out, "wb") as f:
                    f.write(data)


bus.signal_subscribe(NAME, SESSION, "SelectionOwnerChanged", path, None, 0, changed)
bus.call_sync(NAME, path, SESSION, "Start", None, None, 0, 10000, None)
bus.call_sync(NAME, path, SESSION, "EnableClipboard", GLib.Variant("(a{sv})", ({},)), None, 0, 10000, None)
print("READER ready", flush=True)
GLib.MainLoop().run()
