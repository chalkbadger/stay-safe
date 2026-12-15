import json
import re
import subprocess
import sys
import zipfile

from stay_safe.provenance import identify
from tests.independent_incidents.test_incidents import FIRST, entry
from tests.support import section
from tests.anyone_can_recheck_a_report.git_support import GitCase

REVISION_FILE = "stay_safe/release.txt"
SECRET = "private-secret-value"


class ReleaseArchiveTests(GitCase):
    def archive(self, checkout):
        commit = self.git(checkout, "rev-parse", "HEAD")
        zipped = self.root / "release.zip"
        self.git(checkout, "archive", "--format=zip", "--prefix=stay-safe-test/", "-o", str(zipped), "HEAD")
        with zipfile.ZipFile(zipped) as archive:
            archive.extractall(self.root / "unzipped")
        copy = self.root / "unzipped" / "stay-safe-test"
        self.assertFalse((copy / ".git").exists())
        return copy, commit

    def run_default(self, copy, format_name):
        self.require_no_system_folder()
        home = self.root / "home"
        (home / ".codex").mkdir(parents=True, exist_ok=True)
        (home / ".codex" / "config.toml").write_text('approval_policy="never"\nsandbox_mode="read-only"\n',
                                                     encoding="utf-8")
        return subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--format", format_name], cwd=copy,
                              env={"HOME": str(home), "CODEX_HOME": str(home / ".codex")},
                              text=True, capture_output=True, timeout=10)

    def test_unzipped_archive_reports_archived_commit_and_links_in_both_formats(self):
        self.check_archive(self.checkout(), ("I2", "I3", "I24"))

    def test_unzipped_archive_links_numbered_and_separate_incidents_in_one_finding(self):
        checkout = self.checkout()
        (checkout / "incidents" / f"{FIRST}.md").write_text(entry(FIRST), encoding="utf-8")
        rules = checkout / "stay_safe/rules.py"
        rules.write_text(rules.read_text(encoding="utf-8").replace('"I2",', f'"I2", "{FIRST}",', 1),
                         encoding="utf-8")
        self.git(checkout, "add", "stay_safe/rules.py", f"incidents/{FIRST}.md")
        self.git(checkout, "commit", "-m", "Cite a separate incident alongside the numbered ones")
        self.check_archive(checkout, ("I2", "I3", "I24", FIRST))

    def check_archive(self, checkout, required):
        copy, commit = self.archive(checkout)
        prefix = "https://github.com/chalkbadger/stay-safe/blob/" + commit + "/"
        run = self.run_default(copy, "json")
        report = json.loads(run.stdout)
        self.assertEqual((report["provenance"]["source_revision"], report["provenance"]["source_status"],
                          report["provenance"]["local_modifications"]),
                         (commit, "release archive commit", "not checked"))
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertEqual(report["inspection_gaps"], [])
        risk, = [r for r in report["risks"] if r["rule"] == "commands_without_prompts"]
        self.assertEqual((risk["rule_source"], risk["interpretation_source"]),
                         (prefix + "stay_safe/rules.py", prefix + "harnesses/codex.md"))
        for identifier in required:
            self.assertIn(identifier, risk["incidents"])
        index = (copy / "docs/rules.md").read_text(encoding="utf-8")
        numbered = dict(re.findall(r"\[(I\d+)\]\(\.\./(incidents\.md#[^)]+)\)", index))
        cited = {identifier for finding in report["risks"] for identifier in finding["incidents"]}
        self.assertIn("I23", cited)
        expected = {i: prefix + (numbered[i] if i.startswith("I") else f"incidents/{i}.md") for i in cited}
        self.assertEqual(report["incident_links"], expected)
        run = self.run_default(copy, "markdown")
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertIn(f"\nMade by stay-safe `{commit[:7]}` (release archive) · report format 3 · ", run.stdout)
        self.assertIn(f"\n[Full scope of this report]({prefix}docs/report.md#full-scope)\n", run.stdout)
        sources = section(run.stdout, "Sources")
        self.assertIn(f"({prefix}stay_safe/rules.py)", sources)
        self.assertIn(f"({prefix}harnesses/codex.md)", sources)
        findings = [line for line in run.stdout.splitlines() if line.startswith("*How it has gone wrong:*")]
        for finding in report["risks"]:
            links = [f"[{i}]({expected[i]})" for i in finding["incidents"]]
            self.assertTrue(any(all(link in line for link in links) for line in findings), (links, findings))
        self.assertTrue(run.stdout.splitlines()[2].endswith(", 0 things not checked."), run.stdout.splitlines()[2])
        self.assertNotIn("/blob/main/", run.stdout)

    def test_placeholder_or_malformed_revision_file_gives_revision_unknown(self):
        copy, commit = self.archive(self.checkout())
        cases = {
            "placeholder": "$Format:%H$\n",
            "absent": None,
            "empty": "",
            "non-hex": SECRET.ljust(40, "x") + "\n",
            "39 hex": commit[:39] + "\n",
            "41 hex": commit + "a\n",
            "uppercase hex": commit.upper() + "\n",
            "all zeros": "0" * 40 + "\n",
            "hex then text": commit + " " + SECRET + "\n",
            "two lines": commit + "\n" + SECRET + "\n",
            "invalid UTF-8": b"\xff" + commit.encode(),
        }
        for label, value in cases.items():
            with self.subTest(label):
                path = copy / REVISION_FILE
                path.unlink(missing_ok=True)
                if isinstance(value, bytes):
                    path.write_bytes(value)
                elif value is not None:
                    path.write_text(value, encoding="utf-8")
                result = identify(copy)
                self.assertEqual((result["source_revision"], result["source_status"]), (None, "revision unknown"))
                self.assertNotIn(SECRET, json.dumps(result))

    def test_git_checkout_uses_git_and_ignores_revision_file(self):
        checkout = self.checkout()
        commit = self.git(checkout, "rev-parse", "HEAD")
        self.git(checkout, "commit", "--allow-empty", "-m", "Second commit")
        other = self.git(checkout, "rev-parse", "HEAD")
        self.git(checkout, "reset", "-q", "--hard", commit)
        self.assertNotEqual(other, commit)
        worktree = self.root / "worktree"
        self.git(checkout, "worktree", "add", "-q", "-b", "linked", str(worktree), commit)
        self.assertTrue((worktree / ".git").is_file())
        for label, root in (("git folder", checkout), ("worktree", worktree)):
            with self.subTest(label):
                (root / REVISION_FILE).write_text(other + "\n", encoding="utf-8")
                result = identify(root)
                self.assertEqual((result["source_revision"], result["source_status"], result["local_modifications"]),
                                 (commit, "checkout commit", "not checked"))
        (worktree / ".git").write_text("gitdir: " + str(self.root / "missing-gitdir") + "\n", encoding="utf-8")
        (checkout / ".git" / "HEAD").unlink()
        for label, root in (("worktree with a broken pointer", worktree), ("git folder without HEAD", checkout)):
            with self.subTest(label):
                result = identify(root)
                self.assertEqual((result["source_revision"], result["source_status"]), (None, "revision unknown"))
