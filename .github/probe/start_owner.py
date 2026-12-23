"""Starts owner.py detached, waits until it owns the clipboard, then exits, as a skill's script would."""
import os
import subprocess
import sys
from pathlib import Path

p = subprocess.Popen(["/usr/bin/python3", str(Path(__file__).with_name("owner.py")), *sys.argv[1:3]],
                     env={**os.environ, "GDK_BACKEND": "x11"}, start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)
line = p.stdout.readline().strip()
print("OWNER %s (exit code so far: %s)" % (line or "never got ready", p.poll()))
sys.exit(0 if line else 1)
