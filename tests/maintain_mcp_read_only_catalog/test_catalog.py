import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from tests.support import ROOT, hang_guard


CATALOG = Path('stay_safe/mcp_read_only.json')
SUPABASE = 'npm:@supabase/mcp-server-supabase'
DOCUMENTDB = 'pypi:awslabs.documentdb-mcp-server'
EXECUTE_AUTOMATION = 'npm:@executeautomation/database-server'
DOCUMENTDB_ADVISORY = 'https://github.com/awslabs/mcp/security/advisories/GHSA-j694-4m5j-w8hc'
EXECUTE_AUTOMATION_ADVISORY = 'https://github.com/advisories/GHSA-65hm-pwj5-73pw'
STARTER_SERVERS = {
    SUPABASE,
    'npm:@benborla29/mcp-server-mysql',
    'npm:mongodb-mcp-server',
    'pypi:mcp-clickhouse',
    'pypi:awslabs.mysql-mcp-server',
    'pypi:awslabs.mssql-mcp-server',
    'pypi:awslabs.oracle-mcp-server',
    DOCUMENTDB,
    EXECUTE_AUTOMATION,
}


class CatalogTests(unittest.TestCase):
    def copy_source(self, directory):
        source = directory / 'source'
        shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns(
            '.git', '.claude', '__pycache__', 'build', 'dist', '*.egg-info',
        ))
        revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True, timeout=hang_guard())
        (source / 'stay_safe/release.txt').write_text(revision, encoding='utf-8')
        return source

    def build(self, source, distribution='--wheel'):
        return subprocess.run(
            [sys.executable, '-m', 'build', distribution, '--no-isolation'],
            cwd=source, capture_output=True, text=True, timeout=hang_guard(60),
        )

    # Why: #1037
    def test_wheel_contains_the_catalog_for_the_agreed_servers(self):
        with tempfile.TemporaryDirectory() as temp:
            source = self.copy_source(Path(temp))
            result = self.build(source)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            with ZipFile(next((source / 'dist').glob('*.whl'))) as wheel:
                self.assertIn(CATALOG.as_posix(), wheel.namelist())
                catalog = json.loads(wheel.read(CATALOG.as_posix()))
        self.assertFalse(STARTER_SERVERS - catalog.keys())
        for key, advisory, affected, fixed in (
            (DOCUMENTDB, DOCUMENTDB_ADVISORY, '<1.0.12', '1.0.12'),
            (EXECUTE_AUTOMATION, EXECUTE_AUTOMATION_ADVISORY, '<=1.1.0', None),
        ):
            with self.subTest(key=key):
                warning = next(warning for warning in catalog[key]['warnings'] if warning['source'] == advisory)
                self.assertEqual((warning['affected'], warning['fixed']), (affected, fixed), advisory)

    # Why: #1037, #1038, #1110
    def test_missing_catalog_fields_fail_the_build_and_name_the_entry(self):
        for location in ('entry', 'warning 1', 'flag precedence', 'warning 1 guidance'):
            for field in ('source', 'checked', 'advice') if location == 'warning 1 guidance' else ('source', 'checked'):
                with self.subTest(location=location, field=field), tempfile.TemporaryDirectory() as temp:
                    source = self.copy_source(Path(temp))
                    citation = {
                        'source': DOCUMENTDB_ADVISORY,
                        'checked': '2026-12-20',
                    }
                    entry = {
                        'source': 'https://github.com/awslabs/mcp/tree/main/src/documentdb-mcp-server',
                        'checked': '2026-12-20',
                        'warnings': [{**citation, 'affected': '<1.0.12', 'fixed': '1.0.12'}],
                        'flag_over_env': citation,
                    }
                    warning = entry['warnings'][0]
                    guidance = {**citation, 'since': '1.0.13', 'advice': 'Use only trusted inputs.'}
                    if location == 'warning 1 guidance':
                        warning['guidance'] = guidance
                    cited = {'entry': entry, 'warning 1': warning, 'flag precedence': citation,
                             'warning 1 guidance': guidance}
                    del cited[location][field]
                    (source / CATALOG).write_text(json.dumps({DOCUMENTDB: entry}), encoding='utf-8')
                    result = self.build(source)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    subject = DOCUMENTDB if location == 'entry' else f'{DOCUMENTDB} {location}'
                    expected = (f'{DOCUMENTDB} warning 1: guidance needs a fixed release, a numeric since release and advice'
                                if field == 'advice' else f'{subject}: missing {field}')
                    self.assertIn(expected, result.stdout + result.stderr)
                    self.assertEqual(list((source / 'dist').glob('*.whl')), [])

    # Why: #1037
    def test_misspelled_or_misshaped_warnings_fail_the_build_and_name_the_entry(self):
        for field, value, expected in (
            ('warning', [{}], 'unknown entry field: warning'),
            ('warnings', {'GHSA-j694': {}}, 'warnings must be a list of objects'),
            ('warnings', ['GHSA-j694'], 'warnings must be a list of objects'),
        ):
            with self.subTest(field=field, value=value), tempfile.TemporaryDirectory() as temp:
                source = self.copy_source(Path(temp))
                entry = {
                    'source': 'https://github.com/awslabs/mcp/tree/main/src/documentdb-mcp-server',
                    'checked': '2026-12-20',
                    field: value,
                }
                (source / CATALOG).write_text(json.dumps({DOCUMENTDB: entry}), encoding='utf-8')
                result = self.build(source)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(f'{DOCUMENTDB}: {expected}', result.stdout + result.stderr)
                self.assertEqual(list((source / 'dist').glob('*.whl')), [])

    # Why: #1040
    def test_unsupported_warning_versions_fail_the_build_and_name_the_field(self):
        cases = (
            ('affected', {'affected': '>=1.0.0,<1.0.12'}),
            ('affected', {'affected': None}),
            ('fixed', {'fixed': '1.0.12rc1'}),
            ('fixed', {'fixed': False}),
            ('fixed', {}),
        )
        for field, replacement in cases:
            with self.subTest(field=field, replacement=replacement), tempfile.TemporaryDirectory() as temp:
                source = self.copy_source(Path(temp))
                path = source / CATALOG
                catalog = json.loads(path.read_text(encoding='utf-8'))
                warning = catalog[DOCUMENTDB]['warnings'][0]
                del warning[field]
                warning.update(replacement)
                path.write_text(json.dumps(catalog), encoding='utf-8')
                result = self.build(source)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(f'{DOCUMENTDB} warning 1: invalid {field}', result.stdout + result.stderr)
                self.assertEqual(list((source / 'dist').glob('*.whl')), [])

    # Why: #1048, #1091
    def test_an_unsourced_setting_fails_the_wheel_build_and_identifies_the_record(self):
        package = 'pypi:fixture-mcp-server'
        for field, value, subject in (
            ('flags', [{'name': '--read-only', 'read_only': True}], '--read-only'),
            ('flags', [{'read_only': True}], 'flags setting 1'),
            ('flags', [{'name': '--read-only', 'read_only': True, 'source': 'https://example.com',
                        'off': {'value': 'false'}}], '--read-only off'),
            ('env', [{'name': 'FIXTURE_READ_ONLY', 'values': {'true': True}}], 'FIXTURE_READ_ONLY'),
            ('env', [{'name': 'FIXTURE_READ_ONLY', 'values': {'true': True}, 'source': 'https://example.com',
                      'ignore_unrecognized': True}], 'FIXTURE_READ_ONLY ignored values'),
            ('default', {'read_only': True}, 'default'),
            ('ignored', [{'setting': '--read-only', 'when_flag': '--http'}], 'ignored rule 1'),
        ):
            with self.subTest(field=field, subject=subject), tempfile.TemporaryDirectory() as temp:
                source = self.copy_source(Path(temp))
                entry = {'source': 'https://example.com', 'checked': '2026-12-20', field: value}
                (source / CATALOG).write_text(json.dumps({package: entry}), encoding='utf-8')
                result = self.build(source)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(f'{package} {subject}: missing source', output)
                self.assertEqual(list((source / 'dist').glob('*.whl')), [])

    # Why: #1048, #1091
    def test_malformed_entries_or_flags_fail_the_wheel_build_and_name_the_package(self):
        package = 'pypi:fixture-mcp-server'
        entry_with_flags = {'source': 'https://example.com', 'checked': '2026-12-20', 'flags': {'--read-only': {}}}
        malformed_off = {'name': '--read-only', 'source': 'https://example.com', 'off': 'false'}
        non_string_off = {**malformed_off, 'off': {'value': False, 'source': 'https://example.com'}}
        for entry, expected in (
            ([], 'entry must be an object'),
            (42, 'entry must be an object'),
            (entry_with_flags, 'flags must be a list of objects'),
            ({**entry_with_flags, 'flags': [malformed_off]}, '--read-only off: expected an object with a string value'),
            ({**entry_with_flags, 'flags': [non_string_off]}, '--read-only off: expected an object with a string value'),
        ):
            with self.subTest(entry=entry), tempfile.TemporaryDirectory() as temp:
                source = self.copy_source(Path(temp))
                (source / CATALOG).write_text(json.dumps({package: entry}), encoding='utf-8')
                result = self.build(source)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, 1, output)
                self.assertIn(f'{package}: {expected}', output)
                self.assertNotIn('Traceback', output)
                self.assertEqual(list((source / 'dist').glob('*.whl')), [])

    # Why: #1048
    def test_an_sdist_only_build_checks_the_catalog(self):
        package = 'pypi:fixture-mcp-server'
        with tempfile.TemporaryDirectory() as temp:
            source = self.copy_source(Path(temp))
            result = self.build(source, '--sdist')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            archive, = (source / 'dist').glob('*.tar.gz')
            archive.unlink()

            entry = {'source': 'https://example.com', 'checked': '2026-12-20', 'warnings': {}}
            (source / CATALOG).write_text(json.dumps({package: entry}), encoding='utf-8')
            result = self.build(source, '--sdist')
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn(f'{package}: warnings must be a list of objects', result.stdout + result.stderr)
            self.assertEqual(list((source / 'dist').glob('*.tar.gz')), [])
