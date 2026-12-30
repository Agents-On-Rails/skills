# Where the files in this folder come from

aor-kb reads YAML with three packages that lie here, each whole and unchanged, as its wheel on PyPI holds it. No file of
theirs is edited in this repository: a change comes with a new wheel.

| Package | Version | Wheel | sha256 of the wheel | Page | Licence | Its text |
|---|---|---|---|---|---|---|
| `strictyaml` | 1.7.3 | `strictyaml-1.7.3-py3-none-any.whl` | `fb5c8a4edb43bebb765959e420f9b3978d7f1af88c80606c03fb420888f5d1c7` | <https://pypi.org/project/strictyaml/1.7.3/> | MIT | `strictyaml-1.7.3.dist-info/LICENSE.txt` |
| `python-dateutil` | 3.0.0 | `python_dateutil-3.0.0-py2.py3-none-any.whl` | `3c79630202e4152c6add678446984236efe4f57e84d8e892aab0637bab82e9fd` | <https://pypi.org/project/python-dateutil/3.0.0/> | BSD 3-Clause, see below | `python_dateutil-3.0.0.dist-info/licenses/LICENSE` |
| `six` | 1.17.0 | `six-1.17.0-py2.py3-none-any.whl` | `4721f391ed90541fddacab5acf947aa0d3dc7d27b2e1e8eda2be8970586c3274` | <https://pypi.org/project/six/1.17.0/> | MIT | `six-1.17.0.dist-info/LICENSE` |

Each wheel brings a `RECORD` in its `.dist-info` folder, a list of its files with their hashes. A test in this repository
holds every file of the three packages against it.

**python-dateutil is offered under two licences.** This plugin takes all of it under the BSD 3-Clause licence.

**python-dateutil 3.0.0 names one more package, `tzdata`, which is not here.** It is asked for only when a time zone is
looked up, and the tools of this plugin look up none.

**strictyaml carries a fourth package inside itself, `ruamel.yaml` 0.16.13**, in `strictyaml/ruamel`. It is a changed
copy: the author of strictyaml renamed the package inside its files. The `RECORD` of strictyaml vouches for these files as
they lie here. Its licence is MIT. strictyaml's wheel leaves the text out, so it is in `LICENSE-ruamel.yaml.txt`, taken
from `ruamel.yaml-0.16.13.tar.gz` (<https://pypi.org/project/ruamel.yaml/0.16.13/>), sha256
`bb48c514222702878759a05af96f4b7ecdba9b33cd4efcf25c86b882cef3a942`. That archive is the source of the licence text only.
The documentation of `ruamel.yaml` calls it a derivative of PyYAML 3.11. PyYAML's licence, MIT too, asks that its notice
goes along, and the text of `ruamel.yaml` does not have it: so it is in `LICENSE-PyYAML.txt`, taken from PyYAML's tag 3.11
(<https://raw.githubusercontent.com/yaml/pyyaml/3.11/LICENSE>).

Do not ask `strictyaml.__version__` for the version: 1.7.3 says 1.6.2 there. Its `METADATA` has the right one.
