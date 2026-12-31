#!/usr/bin/env python3
"""aor-models smoke test -- did the skill, its table and its evidence arrive, and can they be read?

Run it once after installing, if you like. It only reads the plugin's own files, starts nothing, writes nothing and
needs no network. Your agent never runs it.

    python smoke-test.py

It does not show that an agent follows the instructions. Nothing here can.
"""
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "skills" / "aor-model-choice"
MODELS = {"opus", "sonnet", "haiku", "fable"}
EFFORTS = {"low", "medium", "high", "xhigh", "max"}
ROWS = 7
SKILL_END = "You do not need it for a start."
EVIDENCE_END = "with errors that we planted."
failures = 0


def check(cond, msg):
    global failures
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        failures += 1


def read(path):
    """The file's text, or None when it is missing or is not UTF-8."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


python_ok = sys.version_info[:2] >= (3, 9)
check(python_ok, "MODELS-1: this is Python 3.9 or later [%d.%d]" % sys.version_info[:2])

try:
    manifest = json.loads(read(ROOT / ".claude-plugin" / "plugin.json") or "")
except ValueError:
    manifest = {}
check(isinstance(manifest, dict) and manifest.get("name") == "aor-models"
      and re.fullmatch(r"\d+\.\d+\.\d+", str(manifest.get("version"))) is not None,
      "MODELS-2: plugin.json names aor-models and a version")

skill = read(SKILL / "SKILL.md") or ""
head = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", skill, re.S)
name = re.search(r"^name:\s*(\S+)\s*$", head.group(1), re.M) if head else None
check(name is not None and name.group(1) == SKILL.name and skill.rstrip().endswith(SKILL_END),
      "MODELS-3: SKILL.md is there to its last line, and its name is its folder's")

rows = re.findall(r"^\| (\d+) \| [^|]+ \| `([a-z]+)` \| ([^|]+) \| [^|]+ \|\s*$", skill, re.M)
good = [n for n, model, effort in rows
        if model in MODELS and re.findall(r"`([a-z]+)`", effort) and set(re.findall(r"`([a-z]+)`", effort)) <= EFFORTS]
check(good == [str(n) for n in range(1, ROWS + 1)],
      "MODELS-4: the table has its %d rows, each with a model and an effort [read: %s]" % (ROWS, ", ".join(good) or "none"))

evidence = read(SKILL / "evidence.md") or ""
told = re.findall(r"^\*\*(\d+)\. ", evidence, re.M)
check(told == [str(n) for n in range(1, ROWS + 1)] and evidence.rstrip().endswith(EVIDENCE_END),
      "MODELS-5: evidence.md is there to its last line and says what each row rests on [read: %s]" % (", ".join(told) or "none"))

print()
if failures:
    print("RED -- %d of 5 checks failed." % failures)
    if not python_ok:
        print("Run it with Python 3.9 or later.")
    if failures > (0 if python_ok else 1):
        print("Install the plugin again.")
else:
    print("GREEN -- 5 of 5. The skill, its table and its evidence are here. This does not show that an agent follows them.")
sys.exit(1 if failures else 0)
