import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
import venv
import zipfile
from shutil import copyfile

from tests.paste_support import paste_settings
from tests.support import closing_line, ROOT, finding_items, hang_guard

SAMPLE = ROOT / "tests" / "runs_without_a_coding_agent" / "sample.toml"
COMMIT_LINK = re.compile(r"https://github\.com/chalkbadger/stay-safe/blob/(?:[0-9a-f]{40}|v[0-9]+\.[0-9]+\.[0-9]+)/")
FOOTER_REVISION = re.compile(r"^Made by stay-safe `[0-9a-f]{7}`(?= · report format )", re.M)


def isolated_python_bin(root):
    environment = root / "python"
    venv.EnvBuilder(symlinks=True).create(environment)
    binaries = environment / "bin"
    purelib = subprocess.check_output(
        [str(binaries / "python3"), "-I", "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
        text=True, timeout=hang_guard(),
    ).strip()
    fixture = "stay_safe_system_fixture.py"
    copyfile(ROOT / "tests" / "fixture_site" / fixture, Path(purelib) / fixture)
    (Path(purelib) / "stay_safe_system_fixture.pth").write_text("import stay_safe_system_fixture\n")
    return binaries


def first_quote(text):
    quote, started = [], False
    for line in text.splitlines():
        if line.startswith(">"):
            started = True
            quote.append(line[2:] if line.startswith("> ") else line[1:])
        elif started:
            break
    return "\n".join(quote)


def local_instructions(readme):
    request = readme.split("```text\n", 1)[1].split("```", 1)[0]
    links = [line.strip() for line in request.splitlines() if line.strip().startswith("https://")]
    if len(links) != 1:
        raise ValueError("The local request must link to exactly one pinned instruction file")
    match = re.fullmatch(r"https://github\.com/chalkbadger/stay-safe/blob/[0-9a-f]{40}/(docs/local-scan-prompt\.txt)", links[0])
    if match is None:
        raise ValueError("The local instructions URL must pin a full commit and docs/local-scan-prompt.txt")
    return (ROOT / match.group(1)).read_text(encoding="utf-8")


class ReadmeTests(unittest.TestCase):
    def test_pypi_section_uses_the_usage_guide_install_commands(self):
        readme = (ROOT / "README.md").read_text()
        usage = (ROOT / "docs/usage.md").read_text()
        guide = usage.split("### From PyPI\n", 1)[1].split("\n### ", 1)[0]
        section = readme.split("## Install from PyPI\n", 1)[1].split("\n## ", 1)[0].split("<details>", 1)[0]
        install, run = re.findall(r"^```sh\n(.*?)^```$", section, re.M | re.S)[0].splitlines()
        self.assertIn(f"```sh\n{install}\n```", guide)
        self.assertEqual(run, "stay-safe --include-private")
        uvx, = re.findall(r"`(uvx [^`]+)`", section)
        self.assertIn(f"```sh\n{uvx}\n```", guide)
        self.assertIn("](docs/usage.md#from-pypi)", section)

    def test_local_request_commands_select_codex_claude_or_both_without_uvx(self):
        readme = (ROOT / "README.md").read_text()
        request = local_instructions(readme)
        source = [line for line in request.splitlines() if line.startswith("python3 ")]
        self.assertEqual(len(source), 1, "A reader with Python and no uvx needs the local request's source command")
        source = source[0]
        choices = re.findall(r"--agent (?:codex|claude)(?: --agent (?:codex|claude))?", " ".join(request.split()))
        expected = {"--agent codex": ["Codex"], "--agent claude": ["Claude Code"],
                    "--agent codex --agent claude": ["Codex", "Claude Code"]}
        self.assertCountEqual(choices, expected.keys())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            home, project = root / "home", root / "a different project"
            (home / ".codex").mkdir(parents=True)
            (home / ".claude").mkdir()
            (home / ".claude/settings.json").write_text('{"permissions":{"defaultMode":"default"}}')
            (home / ".codex/config.toml").write_text('notify = ["fixture-notifier"]\n')
            (project / ".claude").mkdir(parents=True)
            hook = {"type": "command", "command": "fixture-hook"}
            (project / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [hook]}]}}))
            binaries = isolated_python_bin(root)
            env = {"HOME": str(home), "PATH": str(binaries), "TMPDIR": tmp}
            argv = [str(ROOT / "stay_safe") if a == "/actual/path/to/stay_safe" else a for a in shlex.split(source)]
            for flags in choices:
                with self.subTest(flags=flags):
                    short = subprocess.run(argv + shlex.split(flags), cwd=project, env=env,
                                           text=True, capture_output=True, timeout=hang_guard(30))
                    self.assertIn(f"See it all: {source} {flags} --full", short.stdout)
                    run = subprocess.run(argv + shlex.split(flags) + ["--full"], cwd=project, env=env,
                                         text=True, capture_output=True, timeout=hang_guard(30))
                    headings = re.findall(r"^# (.+?) configuration diagnostic$", run.stdout, re.M)
                    self.assertEqual(headings, expected[flags])
                    self.assertEqual("hook 1 of matcher group 1 under `hooks.SessionStart`" in run.stdout, "Claude Code" in headings)
                    self.assertEqual("Your `notify` setting" in run.stdout, "Codex" in headings)
                    self.assertEqual(run.returncode, 2 if "Codex" in headings else 0, run.stderr)

    # Why: #339
    def test_git_and_zip_quickstarts_report_the_hook_in_my_project(self):
        readme = (ROOT / "README.md").read_text()
        usage = (ROOT / "docs/usage.md").read_text()
        usage = usage.split("### Tagged release\n", 1)[1].split("\n## Options", 1)[0]
        blocks = re.findall(r"^```sh\n(.*?)^```$", readme + "\n" + usage, re.M | re.S)
        clone, = [block for block in blocks if " fetch " in block]
        zip_section = usage.split("### Without Git", 1)[1].split("\n##", 1)[0]
        archive_command, = [block for block in re.findall(r"^```sh\n(.*?)^```$", readme, re.M | re.S)
                            if "/Downloads/" in block]
        self.assertIn(archive_command, zip_section)
        revision, = re.findall(r"https://github\.com/chalkbadger/stay-safe/archive/refs/tags/v(\d+\.\d+\.\d+)\.zip", zip_section)
        local_request = local_instructions(readme)
        pinned_zip = f"https://github.com/chalkbadger/stay-safe/archive/refs/tags/v{revision}.zip"
        self.assertIn(pinned_zip, local_request)
        self.assertIn(f"https://github.com/chalkbadger/stay-safe/blob/v{revision}/docs/usage.md#local-scan-recovery",
                      local_request)
        self.assertIn(f"]({pinned_zip})", readme)
        self.assertIn(revision, clone)
        self.assertIn(revision, archive_command)
        candidate = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            home = root / "home"
            home.mkdir()
            env = dict(HOME=str(home), TMPDIR=tmp, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file",
                       GIT_CONFIG_GLOBAL=str(root / "gitconfig"))
            binaries = isolated_python_bin(root)
            env["PATH"] = str(binaries) + os.pathsep + os.environ["PATH"]
            upstream = root / "upstream.git"
            subprocess.run(["git", "clone", "--bare", "--shared", str(ROOT), str(upstream)], env=env, check=True)
            subprocess.run(["git", "-C", str(upstream), "update-ref", f"refs/tags/v{revision}", candidate], env=env, check=True)
            subprocess.run(["git", "config", "--global", f"url.{upstream.as_uri()}.insteadOf",
                            "https://github.com/chalkbadger/stay-safe.git"], env=env, check=True, timeout=hang_guard())
            downloads = home / "Downloads"
            downloads.mkdir()
            archive = root / "source.zip"
            subprocess.run(["git", "archive", "--format=zip", f"--prefix=stay-safe-{revision}/",
                            "-o", str(archive), candidate], cwd=ROOT, env=env, check=True, timeout=hang_guard())
            with zipfile.ZipFile(archive) as release:
                release.extractall(downloads)
            project = root / "my project"
            (project / ".claude").mkdir(parents=True)
            hook = {"type": "command", "command": "true"}
            (project / ".claude/settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [hook]}]}}))
            before = set(home.rglob("*"))
            for route, command in (("Git", clone), ("ZIP", archive_command)):
                with self.subTest(route=route):
                    run = subprocess.run(["sh", "-ec", command.rstrip() + " --full"], cwd=project, env=env,
                                         text=True, capture_output=True, timeout=hang_guard(30))
                    self.assertIn("stay-safe read your Claude Code settings in `.claude/settings.json` without starting Claude Code.", run.stdout)
                    self.assertIn("hook 1 of matcher group 1 under `hooks.SessionStart`", run.stdout)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertEqual(set(home.rglob("*")), before)

    # Why: #300
    def test_cloud_quickstart_distinguishes_stopped_setup_from_scanner_status(self):
        usage = (ROOT / "docs/usage.md").read_text()
        section = usage.split("## Claude Code Cloud\n", 1)[1].split("\n## ", 1)[0]
        request = section.split("```text\n", 1)[1].split("```", 1)[0]
        links = [line for line in request.splitlines() if COMMIT_LINK.match(line)]
        self.assertEqual(len(links), 1, "The message should link to the pinned instructions")
        prompt = (ROOT / COMMIT_LINK.sub("", links[0], count=1)).read_text()
        command = prompt[prompt.index("stop_scan()"):prompt.index("\n\nShow the scanner")]
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        version = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(), re.M)[1]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bins = root / "bin"
            bins.mkdir()
            (bins / "python3").symlink_to(sys.executable)
            env = {"HOME": tmp, "TMPDIR": tmp, "PATH": str(bins) + os.pathsep + os.environ["PATH"],
                   "GIT_CONFIG_NOSYSTEM": "1", "GIT_ALLOW_PROTOCOL": "file", "CLAUDE_CODE_REMOTE": "true"}
            project = root / "connected repo"
            project.mkdir()
            def scan():
                return subprocess.run(["sh", "-c", command], cwd=project, env=env, timeout=hang_guard(30),
                                      text=True, capture_output=True)
            missing = scan()
            self.assertEqual((missing.returncode, missing.stdout), (1, ""))
            self.assertIn("No scan ran. Reconnect", missing.stderr)
            subprocess.run(["git", "init", "-q"], cwd=project, env=env, check=True)
            env["TMPDIR"] = str(project)
            inside = scan()
            self.assertEqual((inside.returncode, inside.stdout), (1, ""))
            self.assertIn("outside the checkout", inside.stderr)
            self.assertEqual(sorted(path.name for path in project.iterdir()), [".git"])
            env["TMPDIR"] = tmp
            blocked = scan()
            self.assertEqual((blocked.returncode, blocked.stdout), (1, ""))
            self.assertIn("No scan ran. The pinned scanner is unavailable", blocked.stderr)
            upstream = root / "upstream.git"
            subprocess.run(["git", "clone", "--bare", "--no-tags", "--depth=1", ROOT.as_uri(), str(upstream)],
                           env=env, check=True, timeout=hang_guard(30))
            subprocess.run(["git", "-C", str(upstream), "update-ref", f"refs/heads/v{version}", head], env=env, check=True)
            subprocess.run(["git", "config", "--global", f"url.{upstream.as_uri()}.insteadOf",
                            "https://github.com/chalkbadger/stay-safe.git"], env=env, check=True)
            (project / ".claude").mkdir()
            settings = project / ".claude/settings.json"
            settings.write_text('{"permissions":{"allow":["WebFetch"]}}')
            branch_only = scan()
            self.assertEqual((branch_only.returncode, branch_only.stdout), (1, ""))
            self.assertIn("No scan ran. The pinned scanner is unavailable", branch_only.stderr)
            subprocess.run(["git", "-C", str(upstream), "update-ref", f"refs/tags/v{version}", head], env=env, check=True)
            good = scan()
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertIn("WebFetch allow rule", good.stdout)
            settings.write_text('{"permissions":{"allow":23}}')
            gap = scan()
            self.assertEqual(gap.returncode, 2, gap.stderr)
            self.assertIn("It isn't a list", gap.stdout)
            self.assertEqual(gap.stderr.splitlines(True)[-1], closing_line(gap.stdout))

    # Why: #1281, #1627
    def test_readme_excerpt_and_full_example_match_the_printed_report(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("(tests/runs_without_a_coding_agent/sample.toml)", readme)
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--full", "--config", str(SAMPLE)], cwd=ROOT, env={},
                             text=True, capture_output=True, timeout=hang_guard())
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        guide = (ROOT / "docs" / "report.md").read_text(encoding="utf-8")
        self.assertIn("(example-report.md)", guide)
        saved = (ROOT / "docs" / "example-report.md").read_text(encoding="utf-8")
        example, = [item for item in finding_items(saved) if "Rule `commands_without_prompts`" in item]
        full = COMMIT_LINK.sub("<commit>/", example)
        findings = finding_items(run.stdout)
        approval_finding, = [item for item in findings if "Rule `commands_without_prompts`" in item]
        self.assertEqual(full, COMMIT_LINK.sub("<commit>/", approval_finding))
        readme_finding = COMMIT_LINK.sub("<commit>/", first_quote(readme))
        self.assertEqual(readme_finding, full)
        self.assertIn("(docs/example-report.md)", readme)
        credential_finding, = [item for item in findings if "Rule `legacy_sandbox_credential_reads`" in item]
        what, change, check = credential_finding.split("\n\n")[2:-1]
        self.assertIn("To also limit reads of credential files", what)
        self.assertTrue(change.startswith("*Change it:* if you also want to restrict credential reads,"))
        self.assertTrue(check.startswith("*Check:* If you switched to a profile to restrict credential reads,"))
        self.assertMultiLineEqual(
            FOOTER_REVISION.sub("Made by stay-safe", COMMIT_LINK.sub("<commit>/", saved)),
            FOOTER_REVISION.sub("Made by stay-safe", COMMIT_LINK.sub("<commit>/", run.stdout)),
        )

    # Why: #1749
    def test_claude_example_matches_the_scan_with_sharing_warning_and_push_prompts(self):
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--agent", "claude", "--config",
                              str(SAMPLE.with_name("settings.json")), "--format", "markdown"],
                             cwd=ROOT, env={}, text=True, capture_output=True, timeout=hang_guard())
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        saved = (ROOT / "docs" / "example-claude-report.md").read_text(encoding="utf-8")
        self.assertIn("**A hijacked agent could reach other people through your account.**", saved)
        self.assertIn("Bash(git push *)", paste_settings(saved)["permissions"]["ask"])
        self.assertMultiLineEqual(
            FOOTER_REVISION.sub("Made by stay-safe", COMMIT_LINK.sub("<commit>/", saved)),
            FOOTER_REVISION.sub("Made by stay-safe", COMMIT_LINK.sub("<commit>/", run.stdout)),
        )
