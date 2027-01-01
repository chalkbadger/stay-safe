import html
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile

from tests.group_claude_report_changes.test_paste import merge
from tests.support import closing_line, ROOT, fixture_pythonpath, hang_guard


def run(*args, cwd, **kwargs):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=hang_guard(60), **kwargs)


def build_wheel(case, base):
    source = base / "source"
    shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns('.git', '.claude', '__pycache__', 'build', 'dist', '*.egg-info'))
    for args in [('init',), ('add', '.'), ('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'source')]:
        case.assertEqual(run('git', *args, cwd=source).returncode, 0)
    built = run(sys.executable, '-m', 'build', '--wheel', '--no-isolation', '--outdir', str(base / 'dist'), cwd=source)
    case.assertEqual(built.returncode, 0, built.stdout + built.stderr)
    return next((base / 'dist').glob('*.whl'))


def write_session_start_hook(project):
    (project / ".claude").mkdir(parents=True)
    hook = {"type": "command", "command": "fixture-hook"}
    (project / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [hook]}]}}))


class PackageTests(unittest.TestCase):
    # Why: #1104
    def test_wheel_keeps_the_bundled_matching_data_byte_for_byte(self):
        path = "stay_safe/stay-safe-v1.json"
        with tempfile.TemporaryDirectory() as tmp:
            wheel = build_wheel(self, Path(tmp))
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn(path, archive.namelist())
                self.assertEqual(archive.read(path), (ROOT / path).read_bytes())

    # Why: #517
    def test_usage_guide_virtual_environment_commands_run_the_installed_scanner(self):
        usage = (ROOT / "docs/usage.md").read_text(encoding="utf-8")
        self.assertIn("### From PyPI\n", usage, "The usage guide needs a From PyPI section")
        section = usage.split("### From PyPI\n", 1)[1].split("\n### ", 1)[0]
        blocks = [block for block in re.findall(r"```sh\n(.*?)```", section, re.S) if "-m venv" in block]
        self.assertEqual(len(blocks), 1, "The usage guide needs one virtual-environment block under From PyPI")
        version = re.search(r'^version = "(.+)"$', (ROOT / "pyproject.toml").read_text(), re.M).group(1)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            wheel = build_wheel(self, base)
            script = blocks[0].replace(f"stay-safe=={version}", shlex.quote(str(wheel)))
            self.assertNotEqual(script, blocks[0], f"The block should install stay-safe=={version}")
            home, project, binaries = base / "home", base / "a project", base / "bin"
            home.mkdir()
            write_session_start_hook(project)
            binaries.mkdir()
            (binaries / "python3").symlink_to(sys.executable)
            env = {"HOME": str(home), "PATH": f"{binaries}:/usr/bin:/bin", "TMPDIR": tmp,
                   "PIP_NO_INDEX": "1", "PIP_DISABLE_PIP_VERSION_CHECK": "1"}
            result = subprocess.run(["/bin/sh", "-c", script.rstrip() + " --full"], cwd=project, env=env,
                                    capture_output=True, text=True, timeout=hang_guard(300))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("hook 1 of matcher group 1 under `hooks.SessionStart`", result.stdout)
            self.assertTrue((home / ".stay-safe/bin/stay-safe").is_file())
            short = run(str(home / ".stay-safe/bin/stay-safe"), cwd=project, env=env)
            self.assertEqual(short.returncode, result.returncode)
            self.assertIn("See it all: stay-safe --full", short.stdout)
            self.assertIn("the project sets a hook at startup", short.stdout)
            work = base / "rescan"
            work.mkdir()
            settings = home / ".claude/settings.json"
            settings.parent.mkdir()
            original = (ROOT / "tests/report_size_fixtures/cc-auto.json").read_bytes()
            env["PATH"] = str(home / ".stay-safe/bin") + os.pathsep + env["PATH"]
            for command in ("stay-safe", "python3 -m stay_safe"):
                with self.subTest(command=command):
                    settings.write_bytes(original)
                    args = shlex.split(command) + ["--agent", "claude"]
                    first = run(*args, cwd=work, env=env)
                    self.assertEqual(first.returncode, 2, first.stderr)
                    self.assertIn("Edit ~/.claude/settings.json manually", first.stdout)
                    self.assertNotIn(str(home), first.stdout)
                    self.assertIn(f"See it all: {command} --agent claude --full", first.stdout)
                    rescan, = re.findall(r"^Rescan: (.*)$", first.stdout, re.M)
                    self.assertEqual(shlex.split(rescan), args)
                    self.assertEqual(settings.read_bytes(), original)
                    data = json.loads(original)
                    merge(data, json.loads(first.stdout.split("```json\n")[1].split("\n```")[0]))
                    edited = json.dumps(data).encode()
                    settings.write_bytes(edited)
                    second = run(*args, cwd=work, env=env)
                    self.assertEqual(second.returncode, 2, second.stderr)
                    self.assertNotIn("Bash(git push *)", second.stdout)
                    self.assertIn("See it all:", second.stdout)
                    self.assertEqual(settings.read_bytes(), edited)
                    settings.write_bytes(original)
                    self.assertEqual(settings.read_bytes(), original)

    # Why: #518
    def test_usage_guide_full_path_command_runs_the_user_install_not_project_code(self):
        usage = (ROOT / "docs/usage.md").read_text(encoding="utf-8")
        section = usage.split("### From PyPI\n", 1)[1].split("\n### ", 1)[0]
        blocks = [block for block in re.findall(r"```sh\n(.*?)```", section, re.S) if "--user-base" in block]
        self.assertEqual(len(blocks), 1, "The usage guide needs one full-path command under From PyPI")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            wheel = build_wheel(self, base)
            home, project, environment = base / "home", base / "a project", base / "environment"
            home.mkdir()
            env = {"HOME": str(home), "PATH": f"{environment / 'bin'}:/usr/bin:/bin", "TMPDIR": tmp,
                   "PIP_NO_INDEX": "1", "PIP_DISABLE_PIP_VERSION_CHECK": "1"}
            created = run(sys.executable, '-m', 'venv', '--system-site-packages', str(environment), cwd=base)
            self.assertEqual(created.returncode, 0, created.stdout + created.stderr)
            installed = run(str(environment / 'bin/python3'), '-m', 'pip', 'install', '--user', '--ignore-installed', str(wheel), cwd=base, env=env)
            self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
            write_session_start_hook(project)
            (project / "stay_safe").mkdir()
            (project / "stay_safe/__init__.py").write_text("")
            for planted in ("stay_safe/__main__.py", "site.py"):
                (project / planted).write_text('print("project code ran")\n')
            result = run("/bin/sh", "-c", blocks[0].rstrip() + " --full", cwd=project, env=env)
            self.assertIn(result.returncode, (0, 2), result.stdout + result.stderr)
            self.assertIn("hook 1 of matcher group 1 under `hooks.SessionStart`", result.stdout)
            self.assertNotIn("project code ran", result.stdout + result.stderr)

    # Why: #1349
    def test_wheel_and_sdist_keep_report_resources_revision_and_safe_current_directory_save(self):
        self.assertTrue((ROOT / 'pyproject.toml').is_file(), 'The published package needs build metadata')
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            source = base / 'source'
            shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns('.git', '.claude', '__pycache__', 'build', 'dist', '*.egg-info'))
            for args in [('init',), ('add', '.'), ('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'source')]:
                self.assertEqual(run('git', *args, cwd=source).returncode, 0)
            revision = run('git', 'rev-parse', 'HEAD', cwd=source).stdout.strip()
            built = run(sys.executable, '-m', 'build', '--no-isolation', cwd=source)
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            wheel = next((source / 'dist').glob('*.whl'))
            install = base / 'installed'
            with zipfile.ZipFile(wheel) as archive:
                self.assertFalse(any(name.endswith("sarif-schema-2.1.0.json") for name in archive.namelist()))
                self.assertEqual(archive.read("stay_safe/data/harnesses/claude-code.md"),
                                 (source / "harnesses/claude-code.md").read_bytes())
                self.assertEqual(archive.read("stay_safe/_tomli/LICENSE"), (source / "stay_safe/_tomli/LICENSE").read_bytes())
                archive.extractall(install)
                metadata = archive.read(next(n for n in archive.namelist() if n.endswith('/METADATA'))).decode()
                self.assertIn('Requires-Python: >=3.9', metadata)
                entry = archive.read(next(n for n in archive.namelist() if n.endswith('/entry_points.txt'))).decode()
                self.assertIn('stay-safe = stay_safe.cli:main', entry)
            work = base / 'working directory'
            work.mkdir()
            config = work / 'config.toml'
            config.write_text('approval_policy = "on-request"\nsandbox_mode = "danger-full-access"\n[mcp_servers.sample]\nurl = "https://private.invalid"\n')
            env = dict(os.environ, PYTHONPATH=fixture_pythonpath(install), PYTHONDONTWRITEBYTECODE='1')
            args = ('-S', '-m', 'stay_safe', '--config', str(config))
            installed = run(sys.executable, *args, '--format', 'json', cwd=work, env=env)
            clone = run(sys.executable, *args, '--format', 'json', cwd=source)
            self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
            result, expected = json.loads(installed.stdout), json.loads(clone.stdout)
            self.assertEqual(result['inspection_gaps'], [])
            self.assertEqual(result['provenance']['source_revision'], revision)
            self.assertEqual(result['provenance']['source_status'], 'installed package commit')
            result['provenance']['source_status'] = expected['provenance']['source_status']
            self.assertEqual(result, expected)
            self.assertTrue(result['incident_links'])
            self.assertTrue(all('/' + revision + '/' in link for link in result['incident_links'].values()))
            target = work / 'keep.txt'
            target.write_text('untouched')
            saved = work / 'stay-safe-report.html'
            saved.symlink_to(target)
            plain = run(sys.executable, *args, '--full', cwd=work, env=env)
            clone_plain = run(sys.executable, *args, '--full', cwd=source)
            self.assertEqual(plain.stdout, clone_plain.stdout)
            self.assertEqual(plain.returncode, clone_plain.returncode)
            missing_args = ('-S', '-m', 'stay_safe', '--config', str(work / 'missing-private.toml'))
            missing = run(sys.executable, *missing_args, '--format', 'json', cwd=work, env=env)
            self.assertEqual(missing.returncode, 2)
            self.assertEqual(missing.stderr.splitlines(True)[-1], closing_line(missing.stdout))
            missing_report = json.loads(missing.stdout)
            self.assertEqual(missing_report['file_inspection'], 'incomplete')
            self.assertTrue(any('Selected config file is missing.' in gap for gap in missing_report['inspection_gaps']))
            self.assertNotIn('missing-private', missing.stdout + missing.stderr)
            page = run(sys.executable, *args, '--save', cwd=work, env=env)
            self.assertEqual(page.returncode, plain.returncode)
            self.assertTrue(page.stdout.startswith(plain.stdout))
            self.assertIn(str(saved), page.stdout)
            self.assertIn('<!doctype html>', saved.read_text().lower())
            self.assertFalse(saved.is_symlink())
            self.assertEqual(target.read_text(), 'untouched')
            self.assertNotIn('private.invalid', page.stdout + saved.read_text())
            self.assertFalse((install / 'stay-safe-report.html').exists())
            saved.unlink()
            saved.mkdir()
            failed = run(sys.executable, *args, '--save', cwd=work, env=env)
            self.assertEqual(failed.returncode, 0)
            self.assertEqual(failed.stdout, plain.stdout)
            self.assertIn('Could not save', failed.stderr)
            self.assertNotIn('Saved the formatted report', failed.stdout)
            (install / 'stay_safe/package.txt').write_text('private-invalid-stamp')
            corrupt = run(sys.executable, *args, '--format', 'json', cwd=work, env=env)
            corrupt_result = json.loads(corrupt.stdout)
            self.assertEqual(corrupt.returncode, 2)
            self.assertIsNone(corrupt_result['provenance']['source_revision'])
            self.assertEqual(corrupt_result['provenance']['source_status'], 'revision unknown')
            self.assertEqual(corrupt_result['incident_links'], {})
            self.assertEqual([r['rule'] for r in corrupt_result['risks']], [r['rule'] for r in expected['risks']])
            self.assertTrue(all(r['rule_source'] is None for r in corrupt_result['risks']))
            self.assertNotIn('private-invalid-stamp', corrupt.stdout + corrupt.stderr)
            with tarfile.open(next((source / 'dist').glob('*.tar.gz'))) as archive:
                names = archive.getnames()
                self.assertTrue(any(n.endswith('/harnesses/claude-code.md') for n in names))
                self.assertTrue(any(n.endswith('/incidents.md') for n in names))
                stamp = archive.extractfile(next(n for n in names if n.endswith('/stay_safe/release.txt'))).read().decode().strip()
                self.assertEqual(stamp, revision)

    # Why: #519
    def test_pip_prints_the_quoted_error_for_a_python_older_than_the_package_supports(self):
        usage = (ROOT / "docs/usage.md").read_text(encoding="utf-8")
        section = usage.split("### From PyPI\n", 1)[1].split("\n### ", 1)[0]
        blocks = re.findall(r"```text\n(.*?)```", section, re.S)
        self.assertEqual(len(blocks), 1, "The usage guide needs pip's error under From PyPI")
        project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        version = re.search(r'^version = "(.+)"$', project, re.M).group(1)
        required = re.search(r'^requires-python = "(.+)"$', project, re.M).group(1)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            index = base / "index/stay-safe"
            index.mkdir(parents=True)
            wheel = f"stay_safe-{version}-py3-none-any.whl"
            (index / "index.html").write_text(f'<a href="{wheel}" data-requires-python="{html.escape(required)}">{wheel}</a>')
            environment = base / "environment"
            created = run(sys.executable, '-m', 'venv', str(environment), cwd=base)
            self.assertEqual(created.returncode, 0, created.stdout + created.stderr)
            result = run(str(environment / 'bin/python'), '-m', 'pip', '--isolated', 'install', '--index-url', (base / 'index').as_uri(),
                         '--only-binary=:all:', '--python-version', '3.8', '--target', str(base / 'target'),
                         f'stay-safe=={version}', cwd=base)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            for line in blocks[0].splitlines():
                self.assertIn(line, result.stderr.splitlines())
