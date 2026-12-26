from collections import Counter
from pathlib import Path
import shutil
import subprocess
import sys

from tests.anyone_can_recheck_a_report.catalog_support import (AGENTS, CITATION_GAP, CatalogCase, FIRST, NUMBERED,
                                                              SECOND, change, entry, inventory_digest)
from tests.support import hang_guard

UNREADABLE = f"Incomplete fingerprint: incidents/{FIRST}.md could not be read."
CATALOG_UNREADABLE = "Incomplete fingerprint: incidents.md could not be read."
RETITLED = "incidents.md#i2-home-folder-added-to-a-delete-command"


def outcome(result):
    return result["tool_revision"], result["incident_links"], result["inspection_gaps"]


def summary(result):
    return (f'digest {result["tool_revision"][7:19]}, {FIRST} link {"present" if FIRST in result["incident_links"] else "missing"}, '
            f'citation gap {"yes" if CITATION_GAP in result["inspection_gaps"] else "no"}')


class CatalogSnapshotTests(CatalogCase):
    def setUp(self):
        super().setUp()
        self.repo = self.cited_checkout()
        self.prefix = f"https://github.com/chalkbadger/stay-safe/blob/{self.git(self.repo, 'rev-parse', 'HEAD')}/"
        self.first = self.repo / "incidents" / f"{FIRST}.md"
        self.body = entry(FIRST).encode()

    def digest_with(self, data):
        if data is None:
            self.first.unlink(missing_ok=True)
        else:
            self.first.write_bytes(data)
        return inventory_digest(self.repo, self.repo)

    # Why: #687
    def test_a_catalog_change_during_a_report_matches_one_control_and_the_next_report_sees_it(self):
        absent_digest, present_digest = self.digest_with(None), self.digest_with(self.body)
        self.assertNotEqual(absent_digest, present_digest)
        absent, present = change(self.first, None), change(self.first, self.body)
        for agent in AGENTS:
            with self.subTest(agent=agent):
                controls = self.drive(agent, self.repo, [{"setup": absent}, {"setup": present}], cwd=self.repo)
                without, with_file = controls
                self.assertEqual(without["cited"], with_file["cited"])
                self.assertIn(FIRST, with_file["cited"])
                self.assertEqual(without["tool_revision"], absent_digest)
                self.assertEqual(with_file["tool_revision"], present_digest)
                self.assertNotIn(FIRST, without["incident_links"])
                self.assertIn(CITATION_GAP, without["inspection_gaps"])
                self.assertEqual(with_file["incident_links"][FIRST], self.prefix + f"incidents/{FIRST}.md")
                self.assertEqual(with_file["incident_links"]["I2"], self.prefix + NUMBERED)
                self.assertNotIn(CITATION_GAP, with_file["inspection_gaps"])
                expected = {"absent": outcome(without), "present": outcome(with_file)}
                for start, end, points in (("absent", "present", without["points"]),
                                           ("present", "absent", with_file["points"])):
                    setup, inject = (absent, present) if start == "absent" else (present, absent)
                    steps = []
                    for point in range(1, points + 1):
                        steps += [{"setup": setup, "inject": {"at": point, "change": inject}}, {}]
                    results = self.drive(agent, self.repo, steps, cwd=self.repo)
                    for point, (during, after) in enumerate(zip(results[::2], results[1::2]), 1):
                        with self.subTest(start=start, point=point):
                            self.assertTrue(during["injected"])
                            self.assertTrue(outcome(during) in expected.values(),
                                            f"{summary(during)} matches neither control: {summary(without)}; "
                                            f"{summary(with_file)}")
                            self.assertTrue(outcome(after) == expected[end],
                                            f"next report: {summary(after)}, expected {end}")

    # Why: #687
    def test_one_report_reads_each_catalog_file_once_and_the_next_report_sees_changes(self):
        catalog = self.repo / "incidents.md"
        uncited = self.repo / "incidents" / f"{SECOND}.md"
        numbered = catalog.read_bytes()
        changed_first = self.body.replace(b"the user asked", b"the user first asked")
        self.assertNotEqual(changed_first, self.body)
        retitled = numbered.replace(b"## I2. Home directory added", b"## I2. Home folder added", 1)
        self.assertNotEqual(retitled, numbered)
        states = [[], [change(self.first, changed_first)], [change(uncited, entry(SECOND).encode())],
                  [change(uncited, entry(SECOND).encode() + b"\n")], [change(catalog, retitled)]]
        digests = []
        for state in states:
            for item in state:
                (self.repo / item["path"]).write_bytes(bytes.fromhex(item["data"]))
            digests.append(inventory_digest(self.repo, self.repo))
        self.assertEqual(len(set(digests)), len(digests))
        catalog.write_bytes(numbered)
        self.first.write_bytes(self.body)
        uncited.unlink()
        for agent in AGENTS:
            with self.subTest(agent=agent):
                steps = [{"setup": state[0]} if state else {} for state in states]
                results = self.drive(agent, self.repo, steps, cwd=self.repo)
                reads = Counter(("list" if event != "open" else "open", Path(path).relative_to(self.repo).as_posix())
                                for event, path in results[0]["events"])
                self.assertEqual(dict(reads), {("open", "incidents.md"): 1, ("list", "incidents"): 1,
                                               ("open", f"incidents/{FIRST}.md"): 1})
                links = {"I2": self.prefix + NUMBERED, FIRST: self.prefix + f"incidents/{FIRST}.md"}
                for index, (result, digest) in enumerate(zip(results, digests)):
                    with self.subTest(report=index + 1):
                        self.assertEqual(result["tool_revision"], digest)
                        expected = dict(links, I2=self.prefix + RETITLED) if index == 4 else links
                        self.assertEqual({i: result["incident_links"].get(i) for i in expected}, expected)
                        self.assertNotIn(SECOND, result["incident_links"])
                        self.assertNotIn(CITATION_GAP, result["inspection_gaps"])
                catalog.write_bytes(numbered)
                self.first.write_bytes(self.body)
                uncited.unlink()

    def install_wheel(self):
        source = self.cited_checkout("wheel-source")
        commit = self.git(source, "rev-parse", "HEAD")
        dist, site = self.root / "dist", self.root / "site"
        built = subprocess.run([sys.executable, "-m", "build", "--wheel", "--no-isolation", "--outdir", str(dist)],
                               cwd=source, capture_output=True, text=True, timeout=hang_guard(300))
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        wheel, = dist.glob("*.whl")
        installed = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--no-index",
                                    "--target", str(site), str(wheel)], capture_output=True, text=True, timeout=hang_guard(300))
        self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
        return site, site / "stay_safe" / "data", commit

    def check_layouts(self, damages):
        site, data, commit = self.install_wheel()
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        layouts = {"checkout": (self.repo, self.repo, self.repo, None, self.git(self.repo, "rev-parse", "HEAD")),
                   "wheel": (site, data, elsewhere, site, commit)}
        for layout, (code, folder, cwd, pythonpath, revision) in layouts.items():
            prefix = f"https://github.com/chalkbadger/stay-safe/blob/{revision}/"
            first = folder / "incidents" / f"{FIRST}.md"
            catalog = folder / "incidents.md"
            numbered = catalog.read_bytes()
            both = {"I2": prefix + NUMBERED, FIRST: prefix + f"incidents/{FIRST}.md"}
            cases = damages(first, catalog, both)
            for label, (damage, links, gaps) in cases.items():
                for agent in AGENTS:
                    with self.subTest(layout=layout, case=label, agent=agent):
                        damage()
                        try:
                            digest = inventory_digest(code, folder)
                            result, = self.drive(agent, folder, [{}], cwd=cwd, pythonpath=pythonpath)
                        finally:
                            if first.is_dir():
                                first.rmdir()
                            elif first.exists():
                                first.chmod(0o644)
                            first.write_bytes(self.body)
                            catalog.write_bytes(numbered)
                        self.assertEqual(result["source_revision"], revision)
                        self.assertEqual(result["tool_revision"], digest)
                        self.assertEqual({i: result["incident_links"][i] for i in ("I2", FIRST)
                                          if i in result["incident_links"]}, links)
                        self.assertCountEqual(result["inspection_gaps"], gaps)

    # Why: #687
    def test_checkout_and_installed_wheel_keep_links_gaps_and_an_inventory_digest(self):
        self.check_layouts(lambda first, catalog, both: {
            "intact": (lambda: None, both, []),
            "missing file": (first.unlink, {"I2": both["I2"]}, [CITATION_GAP]),
            "not a file": (lambda: (first.unlink(), first.mkdir()), {"I2": both["I2"]}, [CITATION_GAP, UNREADABLE]),
            "invalid UTF-8": (lambda: first.write_bytes(b"\xff" + self.body), {"I2": both["I2"]}, [CITATION_GAP]),
            "missing catalog": (catalog.unlink, {FIRST: both[FIRST]}, [CITATION_GAP, CATALOG_UNREADABLE])})

    # Why: #687
    def test_a_separate_incident_file_i_cannot_open_gives_a_gap_in_checkout_and_wheel(self):
        probe = self.root / "probe.md"
        probe.write_bytes(self.body)
        probe.chmod(0)
        try:
            with open(probe, "rb"):
                pass
        except PermissionError:
            pass
        else:
            self.skipTest("Not run: a file with mode 000 can still be opened here, for example as root.")
        finally:
            probe.chmod(0o644)
        self.check_layouts(lambda first, catalog, both: {
            "permission denied": (lambda: first.chmod(0), {"I2": both["I2"]}, [CITATION_GAP, UNREADABLE])})
