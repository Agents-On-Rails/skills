#!/usr/bin/env python3
"""Ask a public database whether a fault is known in one of the packages whose copies lie in aor-kb.

    python scripts/known_faults.py

The copies are in plugins/aor-kb/third_party, and nobody who installs the plugin updates them. So the four packages are
asked for here, each in its exact version: the three that lie there, and ruamel.yaml, which strictyaml carries inside
itself. The database is OSV, <https://osv.dev>, which needs no key.

Exit status:
  0  the database was asked for all four, and none has a known fault
  1  at least one has a known fault. Its ids are printed, each with the address where it is described
  2  the database could not be asked, or its answer could not be understood, for at least one of them

An outage must never look like "none known". So "none known" is one answer only: an empty object, or one whose list of
faults is empty. Everything else is a fault or "could not be asked". And in each run two packages are asked for first in
which faults are recorded, one of them with a dot in its name. When none comes back for one of the two, the database was
not really asked.

What an empty answer does not show: a fault that is recorded without the package's name, or under another one.
CVE-2019-20478 of ruamel.yaml, for the versions up to 0.16.7, is one that this question does not find. And a name that the
database does not know gives the same empty answer: the tests hold the names against the copies.

Standard library only. The one address it opens is the database's.
"""
import json
import sys
import urllib.error
import urllib.request

ADDRESS = "https://api.osv.dev/v1/query"
PAGE = "https://osv.dev/vulnerability/"
SECONDS = 30
PACKAGES = (("strictyaml", "1.7.3"), ("python-dateutil", "3.0.0"), ("six", "1.17.0"), ("ruamel.yaml", "0.16.13"))
# Faults are recorded in both.
CONTROLS = (("jinja2", "2.4.1"), ("pdfminer.six", "20221105"))


class CouldNotBeAsked(Exception):
    """No answer came, or none that says anything of the package."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """The answer of the database itself, and not of a page that something on the way sends the question to."""

    def redirect_request(self, *args, **named):
        return None


def ask(name, version, address, seconds):
    """(the ids of the faults that are recorded for this version, whether there are more than the answer holds)."""
    question = urllib.request.Request(
        address, method="POST", headers={"Content-Type": "application/json"},
        data=json.dumps({"version": version, "package": {"name": name, "ecosystem": "PyPI"}}).encode("utf-8"))
    try:
        with urllib.request.build_opener(NoRedirect).open(question, timeout=seconds) as answer:
            status, raw = answer.status, answer.read()
    except urllib.error.HTTPError as error:
        raise CouldNotBeAsked("it answered with the status %d" % error.code)
    except Exception as error:      # no connection, a time limit, an answer that was cut short
        raise CouldNotBeAsked("%s: %s" % (type(error).__name__, error))
    if status != 200:
        raise CouldNotBeAsked("it answered with the status %d" % status)
    try:
        said = json.loads(raw.decode("utf-8"))
    except ValueError:
        raise CouldNotBeAsked("its answer is no JSON")
    if said == {}:
        return [], False
    faults = said.get("vulns") if isinstance(said, dict) else None
    more = isinstance(said, dict) and "next_page_token" in said
    if faults == [] and not more:
        return [], False
    ids = [one.get("id") if isinstance(one, dict) else None for one in faults] if isinstance(faults, list) else []
    if not all(isinstance(one, str) and one for one in ids) or not (ids or more):
        raise CouldNotBeAsked("its answer is none that this program knows")
    return ids, more


def look(address=ADDRESS, seconds=SECONDS, packages=PACKAGES, controls=CONTROLS):
    """Ask for the controls and then for each package, print a line for each, and return the exit status."""
    for name, version in controls:
        try:
            ids, _more = ask(name, version, address, seconds)
        except CouldNotBeAsked as why:
            print("could not be asked: %s %s, a control: %s" % (name, version, why))
            return 2
        if not ids:
            print("could not be asked: %s %s, a control, comes back without a fault, and faults are recorded in it"
                  % (name, version))
            return 2
    found, unasked = False, False
    for name, version in packages:
        try:
            ids, more = ask(name, version, address, seconds)
        except CouldNotBeAsked as why:
            unasked = True
            print("could not be asked: %s %s: %s" % (name, version, why))
            continue
        if ids:
            found = True
            print("KNOWN FAULT: %s %s: %s" % (name, version, ", ".join("%s <%s%s>" % (one, PAGE, one) for one in ids)))
        if more:
            unasked = True
            print("could not be asked: %s %s: the answer has more pages, which this program does not read"
                  % (name, version))
        elif not ids:
            print("none known: %s %s" % (name, version))
    return 1 if found else 2 if unasked else 0


def main():
    if sys.argv[1:]:
        print(__doc__)
        return 0 if sys.argv[1:] in (["-h"], ["--help"]) else 2
    try:
        return look()
    except Exception as error:      # Python's own exit status for a crash is 1, which means a fault here
        print("could not be asked: %s: %s" % (type(error).__name__, error))
        return 2


if __name__ == "__main__":
    sys.exit(main())
