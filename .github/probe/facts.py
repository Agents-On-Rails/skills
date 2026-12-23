"""Prints facts about this machine that the design depends on. Standard library only.

Each line starts with FACT. Home folders are compared, never printed.
"""
import os
import pwd
import stat
import subprocess
import sys
import sysconfig
import tempfile
from pathlib import Path


def fact(name, value):
    print("FACT %s: %s" % (name, value))


def child(code, uid=None, **env):
    """Run code in a fresh interpreter with extra environment variables, optionally as another uid."""
    kw = {} if uid is None else {"user": uid}
    r = subprocess.run([sys.executable, "-B", "-c", code], env={**os.environ, **env},
                       capture_output=True, text=True, timeout=60, **kw)
    return (r.stdout.strip() or r.stderr.strip().splitlines()[-1:] or "nothing printed")


fact("version", "%d.%d.%d %s" % (sys.version_info[:3] + (sys.platform,)))
marker = Path(sysconfig.get_path("stdlib"))
fact("EXTERNALLY-MANAGED present", (marker / "EXTERNALLY-MANAGED").is_file())

entry = pwd.getpwuid(os.getuid()).pw_dir
decoy = tempfile.mkdtemp()
moved = {k: decoy for k in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "CFFIXED_USER_HOME",
                            "LOGNAME", "USER")}
fact("getpwuid ignores HOME and XDG",
     child("import os,pwd;print(pwd.getpwuid(os.getuid()).pw_dir)", **moved) == entry)
fact("expanduser follows HOME (control)",
     child("import os;print(os.path.expanduser('~'))", **moved) == decoy)

if os.getuid() == 0:
    fact("getpwuid for a uid with no entry",
         child("import os,pwd;print(pwd.getpwuid(os.getuid()).pw_dir)", uid=54321))

old = os.umask(0o022)
work = Path(tempfile.mkdtemp())
(work / "cfg").mkdir()
with open(work / "cfg" / "salt", "xb") as f:
    f.write(b"x")
fact("mode of a file made with open(p, 'xb') under umask 022",
     oct(stat.S_IMODE((work / "cfg" / "salt").stat().st_mode)))
fact("mode of a folder made with mkdir() under umask 022",
     oct(stat.S_IMODE((work / "cfg").stat().st_mode)))
os.umask(old)

(work / "Case").mkdir()
fact("file system ignores case", (work / "case").is_dir())
if (work / "case").is_dir():
    fact("resolve() returns the case on disk", (work / "case").resolve().name == "Case")
