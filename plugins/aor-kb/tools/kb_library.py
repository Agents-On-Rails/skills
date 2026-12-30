"""The library that the aor-kb tools read YAML with: the copies inside this plugin, and no others.

For the tools' own process only. A program that imports this module loses its own loaded `strictyaml`, `dateutil` and
`six`, and finds these copies under the three names from then on.

The copies lie unchanged in `third_party`, beside the folder of this file; `SOURCES.md` there says where they come from.
Whatever the user has installed is neither used nor changed. When the copies cannot be loaded, or this Python is older
than the plugin needs, the process ends with exit status 3 and says why. So this file has to be readable by an older
Python too: nothing here is newer than Python 3.7.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True      # before the first copy is loaded: a .pyc would lie inside the plugin

OLDEST = (3, 9)
NEWEST = (3, 15)        # the newest Python that the copies were tried with
PACKAGES = ("strictyaml", "dateutil", "six")
LONGEST = 36            # signs in the longest name of a module inside the copies, below `third_party`
COPIES = Path(__file__).resolve().parent.parent / "third_party"
try:
    COPIES = COPIES.resolve()       # after the join, so that the copies are sound where `third_party` itself is a link
except OSError:
    pass        # Python 3.9 raises where the folder may not be read. Then nothing in it can be loaded, which is said below.


def too_old(version):
    return tuple(version[:2]) < OLDEST


def stop(*lines):
    sys.stderr.write("\n  ".join(lines) + "\n")
    raise SystemExit(3)


def lies_here(name):
    file = getattr(sys.modules.get(name), "__file__", None)
    return bool(file) and COPIES in Path(file).resolve().parents


def is_there(path):
    """Whether the plugin holds this file. Where the folder may not be read, some Pythons raise: then it is not held."""
    try:
        return path.is_file()
    except OSError:
        return False


def too_long():
    """Whether Windows may not find the module of the copies that has the longest path: without its switch for long paths
    it finds none of 260 signs or more."""
    return sys.platform == "win32" and len(str(COPIES)) + 1 + LONGEST >= 260


def came_from_elsewhere():
    """{package: the file it was loaded from} for each that is loaded and lies in the plugin, but was not taken from
    there. One that the plugin's folder lacks, or that may not be read, is no such package, whoever filled the gap."""
    found = {}
    for name in PACKAGES:
        file = getattr(sys.modules.get(name), "__file__", None)
        held = is_there(COPIES / name / "__init__.py") or is_there(COPIES / (name + ".py"))
        if file and held and not lies_here(name):
            found[name] = file
    return found


def not_loaded(error):
    """End the process: say what went wrong, and each cause that fits, with what mends it."""
    version = tuple(sys.version_info[:3])
    module = error.name if isinstance(error, ImportError) else None
    lines = ["aor-kb: the plugin's own copy of its library cannot be loaded (%s)" % type(error).__name__]
    if module not in (None, "strictyaml"):
        lines.append("module:       %s" % module)
    lines += ["interpreter:  %s, Python %d.%d.%d" % ((sys.executable,) + version), "copies in:    %s" % COPIES]
    elsewhere = came_from_elsewhere()
    if elsewhere:
        lines += ["another package of this Python steps into its imports: `%s` came from %s" % one
                  for one in sorted(elsewhere.items())]
        lines.append("Use another Python, or an environment without that package.")
    elif too_long():
        lines += ["The path of the plugin's folder is too long for Windows: with it a file of the copies has a path of 260",
                  "signs or more. Put the plugin into a folder with a shorter path."]
    else:
        lines += ["The plugin's folder is incomplete or damaged: reinstall the plugin.",
                  "Or this user may not read all of it: then give this user that right."]
    if version[:2] > NEWEST:
        lines.append("Or this Python is the cause: it is newer than %d.%d, the newest one that the copies were tried "
                     "with. Use an older one, or say so to the project: "
                     "https://github.com/Agents-On-Rails/skills/issues" % NEWEST)
    lines.append("There is nothing to install with pip.")
    stop(*lines)


if too_old(sys.version_info):
    stop("aor-kb: this is Python %d.%d.%d, and this plugin needs Python %d.%d or later"
         % (tuple(sys.version_info[:3]) + OLDEST), "interpreter:  %s" % sys.executable,
         "Start the tool with a newer Python.")

# What is loaded wins over any search path, and a .pth file of another package can load one of these before a tool's first
# line.
for _name in [name for name in sys.modules if name.split(".")[0] in PACKAGES]:
    del sys.modules[_name]
# strictyaml looks for these two outside its own folder and takes what it finds. None makes their import fail, as if they
# were not there.
for _name in ("_ruamel_yaml", "ruamel.ordereddict"):
    sys.modules[_name] = None
sys.path.insert(0, str(COPIES))
try:
    from strictyaml import dirty_load  # noqa: F401
    for _name in PACKAGES:
        if not lies_here(_name):
            raise ImportError("not the plugin's own copy", name=_name)
except Exception as _error:     # and not ImportError alone: a damaged file can give any other
    not_loaded(_error)
