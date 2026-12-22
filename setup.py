import json
from pathlib import Path
import re
import runpy
import subprocess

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
    if not fact.get('source'):
        raise SetupError(f'{subject}: missing source')
    if not fact.get('checked'):
        raise SetupError(f'{subject}: missing checked date')


def catalog_objects(package, entry, field):
    records = entry.get(field, [])
    if not isinstance(records, list) or not all(isinstance(record, dict) for record in records):
        raise SetupError(f'{package}: {field} must be a list of objects')
    return records


def check_mcp_catalog():
    catalog = json.loads((ROOT / 'stay_safe/mcp_read_only.json').read_text(encoding='utf-8'))
    parse_boundary = runpy.run_path(str(ROOT / 'stay_safe/mcp_warning_versions.py'))['parse_boundary']
    entry_fields = {'source', 'checked', 'default', 'flags', 'env', 'ignored', 'warnings', 'flag_over_env',
                    'string_options', 'remote'}
    for package, entry in catalog.items():
        if not isinstance(entry, dict):
            raise SetupError(f'{package}: entry must be an object')
        for field in sorted(entry.keys() - entry_fields):
            raise SetupError(f'{package}: unknown entry field: {field}')
        check_catalog_citation(package, entry)
        if 'remote' in entry:
            remote = entry['remote']
            if (not re.fullmatch(r'remote:[a-z0-9-]+(?:\.[a-z0-9-]+)+', package)
                    or not isinstance(remote, dict) or not remote or remote.keys() - {'query', 'path', 'header'}):
                raise SetupError(f'{package}: invalid hosted read-only settings')
            for kind, setting in remote.items():
                subject = f'{package} {kind} setting'
                check_catalog_citation(subject, setting)
                if 'other' in setting and (kind != 'header' or type(setting['other']) is not bool):
                    raise SetupError(f'{subject}: other is a boolean fallback for unlisted header values')
                if not isinstance(setting.get('name'), str) or not setting['name']:
                    raise SetupError(f'{subject}: missing name')
                if kind == 'path':
                    try:
                        re.compile(setting.get('pattern'))
                    except (TypeError, re.error) as error:
                        raise SetupError(f'{subject}: invalid path pattern') from error
                else:
                    values = setting.get('values')
                    if not isinstance(values, dict) or not values or any(type(value) is not bool for value in values.values()):
                        raise SetupError(f'{subject}: values must map strings to booleans')
        for field in ('flags', 'env'):
            for number, setting in enumerate(catalog_objects(package, entry, field), start=1):
                name = setting.get('name') or f'{field} setting {number}'
                if not setting.get('source'):
                    raise SetupError(f'{package} {name}: missing source')
                if 'off' in setting:
                    off = setting['off']
                    if not isinstance(off, dict) or not isinstance(off.get('value'), str):
                        raise SetupError(f'{package}: {name} off: expected an object with a string value')
                    if not off.get('source'):
                        raise SetupError(f'{package} {name} off: missing source')
                if setting.get('ignore_unrecognized') and not setting.get('ignored_source'):
                    raise SetupError(f'{package} {name} ignored values: missing source')
        default = entry.get('default')
        if default is not None and (not isinstance(default, dict) or not default.get('source')):
            raise SetupError(f'{package} default: missing source')
        for number, rule in enumerate(catalog_objects(package, entry, 'ignored'), start=1):
            if not rule.get('source'):
                raise SetupError(f'{package} ignored rule {number}: missing source')
        if 'flag_over_env' in entry:
            check_catalog_citation(f'{package} flag precedence', entry['flag_over_env'])
        if 'string_options' in entry:
            check_catalog_citation(f'{package} options that take a string', entry['string_options'])
        for number, warning in enumerate(catalog_objects(package, entry, 'warnings'), start=1):
            subject = f'{package} warning {number}'
            check_catalog_citation(subject, warning)
            if parse_boundary(warning.get('affected'), affected=True) is None:
                raise SetupError(f'{subject}: invalid affected field, expected ==, < or <= followed by a numeric release')
            fixed = warning.get('fixed')
            if 'fixed' not in warning or (fixed is not None and parse_boundary(fixed) is None):
                raise SetupError(f'{subject}: invalid fixed field, expected a numeric release or null')
            if 'guidance' in warning:
                guidance = warning['guidance']
                if (not isinstance(guidance, dict) or fixed is None or parse_boundary(guidance.get('since')) is None
                        or not isinstance(guidance.get('advice'), str) or not guidance['advice'].strip()):
                    raise SetupError(f'{subject}: guidance needs a fixed release, a numeric since release and advice')
                check_catalog_citation(f'{subject} guidance', guidance)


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
        check_mcp_catalog()
        super().make_release_tree(base_dir, files)
        replace_rather_than_write_through_a_link(Path(base_dir) / 'stay_safe/release.txt', commit + '\n')


setup(cmdclass={'build_py': Package, 'sdist': Source})
