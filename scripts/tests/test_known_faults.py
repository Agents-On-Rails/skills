#!/usr/bin/env python3
"""Tests of scripts/known_faults.py, which asks a public database for known faults in the copies that aor-kb carries.

    python scripts/tests/test_known_faults.py

The database is played by a server on 127.0.0.1. Nothing here opens a connection to anywhere else, so no test shows that
the real one answers as it is played here. The server answers the two controls properly, but where a test is about them,
and gives the odd answer for one of the four packages only: a bad answer to a control would end the run before the four
are asked for. Standard library only.
"""
import contextlib
import http.server
import importlib.util
import io
import json
import os
import re
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
COPIES = ROOT / "plugins" / "aor-kb" / "third_party"
FAULT = {"vulns": [{"id": "MADE-UP-1", "summary": "made up"}, {"id": "MADE-UP-2"}]}


class TheQuestion(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, sys, "dont_write_bytecode", sys.dont_write_bytecode)
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("known_faults", ROOT / "scripts" / "known_faults.py")
        self.program = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.program)
        self.asked, self.answers, self.done = [], {}, threading.Event()
        for name, _ in self.program.CONTROLS:
            self.answers[name] = FAULT
        test = self

        class Database(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                question = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
                test.asked.append(question)
                answer = test.answers.get(question["package"]["name"], {})
                status, more, short = 200, {}, 0
                if isinstance(answer, tuple):
                    answer, status, more, short = (answer + (200, {}, 0)[len(answer) - 1:])
                if answer is None:              # it has taken the question and says nothing
                    test.done.wait(20)
                    return
                raw = answer if isinstance(answer, bytes) else json.dumps(answer).encode("utf-8")
                self.send_response(status)
                for key, value in more.items():
                    self.send_header(key, value)
                self.send_header("Content-Length", str(len(raw) + short))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Database)
        self.server.daemon_threads = True
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 10)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.done.set)
        self.address = "http://127.0.0.1:%d/v1/query" % self.server.server_address[1]
        without = mock.patch.dict(os.environ, {"no_proxy": "*", "NO_PROXY": "*"})
        without.start()
        self.addCleanup(without.stop)

    def look(self, **named):
        """The exit status, and the lines that were printed."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = self.program.look(**dict({"address": self.address, "seconds": 20}, **named))
        return status, out.getvalue().splitlines()

    def assertCouldNotBeAsked(self, answer, *words, **named):
        """With this answer for six the run ends with 2, the line of six says so, and the other three are asked for."""
        self.asked.clear()
        self.answers["six"] = answer
        status, lines = self.look(**named)
        self.assertEqual(2, status, lines)
        self.assertEqual(4, len(lines), lines)
        line, = [line for line in lines if " six " in line]
        self.assertTrue(line.startswith("could not be asked: six 1.17.0: "), line)
        for word in words:
            self.assertIn(word, line)
        self.assertEqual(3, len([line for line in lines if line.startswith("none known: ")]), lines)

    def test_none_is_known(self):
        for answer in ({}, {"vulns": []}):
            with self.subTest(answer):
                self.answers["six"] = answer
                status, lines = self.look()
                self.assertEqual((0, ["none known: %s %s" % one for one in self.program.PACKAGES]), (status, lines))

    def test_each_is_asked_for_in_its_version_after_the_controls(self):
        self.look()
        self.assertEqual([{"version": version, "package": {"name": name, "ecosystem": "PyPI"}}
                          for name, version in self.program.CONTROLS + self.program.PACKAGES], self.asked)

    def test_a_fault_is_named_with_its_address(self):
        self.answers["ruamel.yaml"] = FAULT
        status, lines = self.look()
        self.assertEqual(1, status, lines)
        self.assertEqual("KNOWN FAULT: ruamel.yaml 0.16.13: MADE-UP-1 <https://osv.dev/vulnerability/MADE-UP-1>, "
                         "MADE-UP-2 <https://osv.dev/vulnerability/MADE-UP-2>", lines[3])
        self.assertEqual(3, len([line for line in lines if line.startswith("none known: ")]), lines)

    def test_there_are_two_controls_and_one_has_a_dot_in_its_name(self):
        """The other tests take them from the program, so none of them misses one that is gone."""
        names = [name for name, _ in self.program.CONTROLS]
        self.assertEqual(2, len(set(names)), names)
        self.assertEqual(1, len([name for name in names if "." in name]), names)

    def test_a_control_without_a_fault_ends_the_run(self):
        for name, _ in self.program.CONTROLS:
            for answer in ({}, {"vulns": []}, (b"{}", 500)):
                with self.subTest("%s, %s" % (name, answer)):
                    self.asked.clear()
                    with mock.patch.dict(self.answers, {name: answer}):
                        status, lines = self.look()
                    self.assertEqual((2, 1), (status, len(lines)), lines)
                    self.assertIn("could not be asked: " + name, lines[0])
                    self.assertNotIn("six", [question["package"]["name"] for question in self.asked])

    def test_a_status_other_than_200(self):
        for status in (500, 404, 202, 204):
            with self.subTest(status):
                self.assertCouldNotBeAsked((b"" if status == 204 else b"{}", status), "status %d" % status)

    def test_a_question_that_is_sent_elsewhere(self):
        self.assertCouldNotBeAsked((b"{}", 302, {"Location": self.address}), "status 302")

    def test_an_answer_that_is_no_json(self):
        for raw in (b"", b"<html>", b'{"vulns": [', b"\xff{}"):
            with self.subTest(raw):
                self.assertCouldNotBeAsked(raw, "no JSON")

    def test_an_answer_that_says_something_else(self):
        """Every one of them came with the status 200, and in none of them is a fault that could be named."""
        for raw in (b'{"error": "made up"}', b'{"code": 3, "message": "made up"}', b'{"vulns": null}', b'{"vulns": {}}',
                    b'{"vulns": "MADE-UP-1"}', b'{"vulns": [{}]}', b'{"vulns": [{"id": ""}]}', b'{"vulns": ["MADE-UP-1"]}',
                    b"[]", b"null", b"0", b'""', b"false"):
            with self.subTest(raw):
                self.assertCouldNotBeAsked(raw, "none that this program knows")

    def test_an_answer_with_more_pages(self):
        for answer in ({"next_page_token": "made up"}, {"vulns": [], "next_page_token": "made up"}):
            with self.subTest(answer):
                self.assertCouldNotBeAsked(answer, "more pages")

    def test_the_faults_of_a_first_page_are_named(self):
        self.answers["six"] = dict(FAULT, next_page_token="made up")
        status, lines = self.look()
        self.assertEqual((1, 5), (status, len(lines)), lines)
        self.assertIn("KNOWN FAULT: six 1.17.0: MADE-UP-1", lines[2])
        self.assertIn("could not be asked: six 1.17.0: ", lines[3])

    def test_a_fault_counts_for_more_than_one_that_could_not_be_asked(self):
        for fault, outage in (("strictyaml", "six"), ("six", "strictyaml")):
            with self.subTest(fault + " has the fault"):
                self.answers.update({fault: FAULT, outage: (b"{}", 500)})
                status, lines = self.look()
                self.assertEqual((1, 4), (status, len(lines)), lines)

    def test_a_server_that_says_nothing(self):
        self.assertCouldNotBeAsked(None, "imed", seconds=1)

    def test_an_answer_that_is_cut_short(self):
        self.assertCouldNotBeAsked((b"{}", 200, {}, 40), "IncompleteRead")

    def test_nobody_listens(self):
        self.server.shutdown()
        self.server.server_close()
        status, lines = self.look()
        self.assertEqual((2, 1), (status, len(lines)), lines)
        self.assertTrue(lines[0].startswith("could not be asked: "), lines)

    def test_an_error_that_nobody_expected_does_not_look_like_a_fault(self):
        out = io.StringIO()
        with mock.patch.object(self.program, "look", side_effect=KeyError("made up")), \
                mock.patch.object(sys, "argv", ["known_faults.py"]), contextlib.redirect_stdout(out):
            self.assertEqual(2, self.program.main())
        self.assertIn("could not be asked: KeyError", out.getvalue())


class TheTable(unittest.TestCase):
    """The names and versions that are asked for are those of the copies. A name the database does not know comes back with
    the same empty answer as one without a fault, so a wrong one would show nowhere else."""

    def setUp(self):
        text = (ROOT / "scripts" / "known_faults.py").read_bytes().decode("utf-8")
        self.table = dict(re.findall(r'\("([^"]+)", "([^"]+)"\)', re.search(r"(?m)^PACKAGES = .*$", text).group()))

    def test_it_holds_what_the_copies_say_of_themselves(self):
        held = {}
        for file in COPIES.glob("*.dist-info/METADATA"):
            head = file.read_bytes().decode("utf-8").split("\n\n")[0]
            held[re.search(r"(?m)^Name: (.+)$", head).group(1)] = re.search(r"(?m)^Version: (.+)$", head).group(1)
        self.assertEqual(3, len(held))
        inner = (COPIES / "strictyaml" / "ruamel" / "__init__.py").read_bytes().decode("utf-8")
        held["ruamel.yaml"] = re.search(r'__version__="([^"]+)"', inner).group(1)
        self.assertEqual(held, self.table)

    def test_the_page_beside_the_copies_names_the_same(self):
        page = (COPIES / "SOURCES.md").read_bytes().decode("utf-8")
        for name, version in self.table.items():
            with self.subTest(name):
                self.assertRegex(page, r"`%s`(?: \|)? %s\b" % (re.escape(name), re.escape(version)))


if __name__ == "__main__":
    unittest.main()
