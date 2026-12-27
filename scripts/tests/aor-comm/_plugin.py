"""Where the tool under test lies, for the test files in this folder that import it.

Each of them imports PLUGIN, SKILL or MD2TEAMS from here before it imports anything of the tool. The
plugin tested is the one in the same copy of the repository as this file, found from this file's own
place, so a copy of the whole tree tests itself.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# First of all: no .pyc file may be written into the plugin's folder, because a .pyc holds the full path
# of its source. The flag is for this process, the variable for every Python it starts.
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

PLUGIN = Path(__file__).resolve().parents[3] / "plugins" / "aor-comm"
SKILL = PLUGIN / "skills" / "aor-format-teams-message"
MD2TEAMS = SKILL / "md2teams.py"

if not MD2TEAMS.is_file():
    raise RuntimeError(f"the tool these tests are about is not there: {MD2TEAMS}")

if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))
