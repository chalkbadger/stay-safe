from datetime import date
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

from setuptools import setup
from setuptools.command.build_py import build_py
from setuptools.command.sdist import sdist
from setuptools.errors import SetupError

ROOT = Path(__file__).resolve().parent


def revision():
    if (ROOT / '.git').exists():
        if subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT).strip():
            raise RuntimeError('Build from a clean committed checkout or a release archive.')
        value = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    else:
        value = (ROOT / 'stay_safe/release.txt').read_text().strip()
    if not re.fullmatch(r'(?!0{40})[0-9a-f]{40}', value):
        raise RuntimeError('Build needs a full source commit in stay_safe/release.txt.')
    return value


def replace_rather_than_write_through_a_link(path, text):
    path.unlink(missing_ok=True)
    path.write_text(text)


def check_catalog_citation(subject, fact):
    source = fact.get('source')
    if not source:
        raise SetupError(f'{subject}: missing source')
    link = urlsplit(source if isinstance(source, str) else '')
    if link.scheme != 'https' or not link.hostname or not link.path.strip('/'):
        raise SetupError(f'{subject}: source must link to a public HTTPS page')
    checked = fact.get('checked')
    if not checked:
        raise SetupError(f'{subject}: missing checked date')
    try:
        canonical_date = date.fromisoformat(checked).isoformat()
    except (TypeError, ValueError):
        canonical_date = None
    if checked != canonical_date:
        raise SetupError(f'{subject}: checked date must be YYYY-MM-DD')


def check_mcp_catalog():
    catalog = json.loads((ROOT / 'stay_safe/mcp_read_only.json').read_text(encoding='utf-8'))
    for package, entry in catalog.items():
        check_catalog_citation(package, entry)
        for number, warning in enumerate(entry.get('warnings', ()), start=1):
            check_catalog_citation(f'{package} warning {number}', warning)


class Package(build_py):
    def run(self):
        commit = revision()
        check_mcp_catalog()
        super().run()
        target = Path(self.build_lib) / 'stay_safe'
        for staged in (target / 'data' / 'incidents').glob('*.md'):
            staged.unlink()
        entries = (path.relative_to(ROOT) for path in (ROOT / 'incidents').glob('*.md'))
        for name in ('incidents.md', 'harnesses/codex.md', 'harnesses/claude-code.md', *entries):
            dest = target / 'data' / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((ROOT / name).read_bytes())
        (target / 'package.txt').write_text(commit + '\n')


class Source(sdist):
    def make_release_tree(self, base_dir, files):
        commit = revision()
        super().make_release_tree(base_dir, files)
        replace_rather_than_write_through_a_link(Path(base_dir) / 'stay_safe/release.txt', commit + '\n')


setup(cmdclass={'build_py': Package, 'sdist': Source})
