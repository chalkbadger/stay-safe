import json
import subprocess
import sys
import zipfile

from tests.anyone_can_recheck_a_report.git_support import GitCase
from tests.support import ROOT, hang_guard
from tests.test_incident_diff import ENTRY, LAST


def unused_id(prefix):
    for suffix in range(10000):
        identifier = f"loss-{prefix}{suffix:04d}"
        if not (ROOT / "incidents" / (identifier + ".md")).exists():
            return identifier
    raise AssertionError(f"No unused fixture ID for {prefix}")


FIRST, SECOND, THIRD = (unused_id(prefix) for prefix in ("0a", "10", "ff"))


def entry(identifier):
    return ENTRY.format(n=1).strip().replace("I1.", identifier + ".") + "\n"


class IncidentTests(GitCase):
    def setUp(self):
        super().setUp()
        self.repo = self.checkout()
        self.folder = self.repo / "incidents"

    def commit(self):
        self.git(self.repo, "add", ".")
        self.git(self.repo, "commit", "-qm", "Add evidence")

    def guard(self, base, head="HEAD"):
        return subprocess.run([sys.executable, "-I",
                               self.repo / "scripts/check_incident_diff.py", base, head],
                              cwd=self.repo, text=True, capture_output=True, timeout=hang_guard(15))

    def add(self, identifier):
        self.folder.mkdir(exist_ok=True)
        path = self.folder / (identifier + ".md")
        path.write_text(entry(identifier))
        return path

    def test_parallel_additions_keep_both_ids_and_text_in_either_order(self):
        for identifier in (FIRST, SECOND):
            self.git(self.repo, "switch", "-c", identifier, "main")
            self.add(identifier)
            self.commit()
        trees = []
        for first, second in ((FIRST, SECOND), (SECOND, FIRST)):
            self.git(self.repo, "switch", "--detach", first)
            self.git(self.repo, "merge", "--no-edit", second)
            for base, head in (("main", first), (first, "HEAD")):
                result = self.guard(base, head)
                self.assertEqual((result.returncode, result.stderr), (0, ""))
                self.assertIn("1 new entries", result.stdout)
            for identifier in (FIRST, SECOND):
                self.assertEqual((self.folder / (identifier + ".md")).read_text(), entry(identifier))
            self.assertEqual(self.git(self.repo, "diff", "--name-only", "main"),
                             f"incidents/{FIRST}.md\nincidents/{SECOND}.md")
            trees.append(self.git(self.repo, "rev-parse", "HEAD^{tree}"))
        self.assertEqual(trees[0], trees[1])

    def test_catalog_points_to_the_incident_directory(self):
        self.assertTrue("](incidents/)" in (ROOT / "incidents.md").read_text())
        self.assertTrue((ROOT / "incidents").is_dir())

    def test_invalid_separate_entries_fail_the_catalog_check(self):
        self.git(self.repo, "switch", "-c", "additions")
        for text, error in ((entry(SECOND), "heading"), (entry("I??"), "heading"),
                            (entry(FIRST) * 2, "heading"),
                            (entry(FIRST).replace("a folder", "word " * 10), "title has"),
                            (entry(FIRST).replace("https:", "http:"), "no https link")):
            with self.subTest(error=error):
                self.add(FIRST).write_text(text)
                self.commit()
                result = self.guard("main")
                self.assertEqual((result.returncode, result.stdout), (1, ""))
                self.assertIn(error, result.stderr)
                self.assertIn(FIRST, result.stderr)

    def test_valid_addition_does_not_hide_a_placeholder_or_unrelated_file(self):
        self.git(self.repo, "switch", "-c", "batch")
        self.add(FIRST)
        for name in ("incidents/loss-tbd.md", "incidents/notes.md", "notes.md"):
            with self.subTest(name=name):
                extra = self.repo / name
                extra.write_text(entry(extra.stem))
                self.commit()
                result = self.guard("main")
                self.assertEqual((result.returncode, result.stdout), (1, ""))
                self.assertIn(name, result.stderr)
                extra.unlink()

    def test_published_field_accepts_a_body_extension_but_keeps_its_label(self):
        path = self.add(FIRST)
        self.commit()
        original = self.git(self.repo, "rev-parse", "HEAD")
        path.write_text(entry(FIRST).replace("the user asked", "the user first asked"))
        self.commit()
        result = self.guard(original)
        self.assertEqual(result.returncode, 0, result.stderr)
        path.write_text(entry(FIRST).replace("What happened:", "What actually happened:"))
        self.commit()
        result = self.guard(original)
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertIn(FIRST, result.stderr)
        self.assertIn("What happened:", result.stderr)

    def test_existing_file_accepts_an_extra_source_but_rejects_replacement_and_removal(self):
        path = self.add(FIRST)
        self.commit()
        path.write_text(entry(FIRST).strip() + ", [Another](https://example.org/2)\n")
        self.commit()
        result = self.guard("HEAD^")
        self.assertEqual(result.returncode, 0, result.stderr)
        path.write_text(entry(FIRST).replace("Agent deleted", "Agent moved"))
        self.commit()
        result = self.guard("HEAD^")
        self.assertEqual(result.returncode, 1)
        self.assertIn("title changed", result.stderr)
        path.unlink()
        self.commit()
        self.assertEqual(self.guard("HEAD^").returncode, 1)

    def test_one_limit_covers_numbered_and_separate_entries(self):
        catalog = self.repo / "incidents.md"
        with catalog.open("a") as output:
            output.write(ENTRY.format(n=LAST + 1))
        self.add(FIRST)
        self.add(SECOND)
        self.commit()
        result = self.guard("HEAD^")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.add(THIRD)
        self.commit()
        result = self.guard("HEAD^^")
        self.assertEqual(result.returncode, 1)
        self.assertIn("4 new entries, limit 3", result.stderr)

    def build_package(self, folder, *options):
        built = subprocess.run([sys.executable, "-m", "build", "--no-isolation", *options], cwd=self.repo,
                               text=True, capture_output=True, timeout=hang_guard(90))
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        installed = self.root / folder
        with zipfile.ZipFile(next((self.repo / "dist").glob("*.whl"))) as wheel:
            wheel.extractall(installed)
        return installed

    def test_rebuilt_wheel_matches_the_current_checkout(self):
        path = self.add(FIRST)
        self.commit()
        relative = "stay_safe/data/incidents/" + path.name
        first = self.build_package("first", "--wheel")
        self.assertEqual((first / relative).read_text(), entry(FIRST))
        self.git(self.repo, "switch", "--detach", "HEAD^")
        self.assertEqual(self.git(self.repo, "status", "--porcelain"), "")
        rebuilt = self.build_package("rebuilt", "--wheel")
        config = self.config('approval_policy="never"\nsandbox_mode="read-only"')
        reports = []
        for root in (self.repo, rebuilt):
            result = self.run_cli(root, config)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            provenance = json.loads(result.stdout)["provenance"]
            self.assertEqual(provenance["source_revision"], self.git(self.repo, "rev-parse", "HEAD"))
            reports.append(provenance["tool_revision"])
        self.assertEqual(reports[0], reports[1])
        self.assertFalse((rebuilt / relative).exists())

    def test_checkout_and_wheel_link_both_kinds_and_fingerprint_new_evidence(self):
        path = self.add(FIRST)
        rules = self.repo / "stay_safe/rules.py"
        rules.write_text(rules.read_text().replace('"I2", "I3", "I24"', f'"I2", "{FIRST}"'))
        self.commit()
        revision = self.git(self.repo, "rev-parse", "HEAD")
        prefix = "https://github.com/chalkbadger/stay-safe/blob/" + revision + "/"
        installed = self.build_package("installed")
        codex = self.config('approval_policy="never"\nsandbox_mode="read-only"')
        claude = self.config('{"permissions":{"defaultMode":"bypassPermissions"}}', "settings.json")

        def report(agent, config, status, fmt="json"):
            result = subprocess.run([sys.executable, "-B", "-S", "-m", "stay_safe", "--agent", agent,
                                     "--config", config, "--format", fmt], cwd=root,
                                    text=True, capture_output=True, timeout=hang_guard(15))
            self.assertEqual(result.returncode, status, result.stderr)
            return json.loads(result.stdout) if fmt == "json" else result.stdout

        agents = (("codex", codex), ("claude", claude))
        hashes = []
        for root, file in ((self.repo, path), (installed, installed / "stay_safe/data/incidents" / path.name)):
            for agent, config in agents:
                data = report(agent, config, 0)
                self.assertEqual(data["incident_links"][FIRST], prefix + f"incidents/{FIRST}.md")
                self.assertEqual(data["incident_links"]["I2"], prefix + "incidents.md#i2-home-directory-added-to-a-delete-command")
                markdown = report(agent, config, 0, "markdown")
                links = [line for line in markdown.splitlines() if line.startswith("*How it has gone wrong:*")]
                self.assertTrue(any(f"[{FIRST}]({data['incident_links'][FIRST]})" in line
                                    and f"[I2]({data['incident_links']['I2']})" in line for line in links), links)
                hashes.append(data["provenance"]["tool_revision"])
            file.write_text(entry(FIRST).replace("a folder", "two folders"))
            for agent, config in agents:
                self.assertNotEqual(report(agent, config, 0)["provenance"]["tool_revision"], hashes[-1])
            file.unlink()
            for agent, config in agents:
                missing = report(agent, config, 2)
                self.assertIn("Committed incident citations are incomplete; source links are unavailable.", missing["inspection_gaps"])
                self.assertNotIn(FIRST, missing["incident_links"])
                self.assertIn("I2", missing["incident_links"])
        self.assertEqual(len(set(hashes)), 1)
