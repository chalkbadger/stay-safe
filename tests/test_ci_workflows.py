from functools import partial
import json
from pathlib import Path
import re
import runpy
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree

from scripts.ci_shard import pytest_collection_modifyitems
from tests import test_macos_main_issue as tracker
from tests.test_macos_main_issue import ISSUES, NEWER_SHA, RUN_URL, SHA, recorded_job


ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
LINUX_SHARDS = ("junit-linux-1.xml", "junit-linux-2.xml")
MAC_JOBS = (
    "test (macos-latest, 3.9)", "test (macos-latest, 3.10)",
    "test (macos-latest, 3.11)", "test (macos-latest, 3.x)",
    "Python 3.8 to 3.15 recovery",
)


def workflow(name):
    path = WORKFLOWS / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


def job_ids(source):
    jobs = source.partition("\njobs:\n")[2]
    return set(re.findall(r"^  ([\w-]+):$", jobs, re.MULTILINE))


class WorkflowTests(unittest.TestCase):
    # Why: #1628
    def test_report_size_gates_both_events_and_comments_on_same_repo_failure(self):
        source = workflow("report-size.yml")
        for event in ("pull_request", "merge_group"):
            self.assertRegex(source, rf"(?m)^  {event}:$")
        self.assertIn("github.event.pull_request.base.sha || github.event.merge_group.base_sha", source)
        self.assertIn(
            'notes=()\n'
            'if [[ "$GITHUB_EVENT_NAME" == pull_request ]]; then notes+=(--require-release-note); fi\n'
            'status=0\n'
            'python3 scripts/report_size.py --base "$BASE" --fail-on-repeat-increase "${notes[@]}" > "$table" || status=$?\n'
            'cat "$table" >> "$GITHUB_STEP_SUMMARY"\n'
            """printf 'table=%s\\n' "$(base64 -w0 "$table")" >> "$GITHUB_OUTPUT"\n"""
            'exit "$status"',
            "\n".join(line.strip() for line in source.splitlines()),
        )
        self.assertIn("!cancelled() && github.event_name == 'pull_request' && "
                      "github.event.pull_request.head.repo.full_name == github.repository", source)
        self.assertIn("TABLE: ${{ needs.measure.outputs.table }}", source)

    # Why: #1447
    def test_pr_and_queue_run_two_shards_and_one_required_gate(self):
        source = workflow("pr-checks.yml")
        for event in ("pull_request", "merge_group"):
            self.assertRegex(source, rf"(?m)^  {event}:$")
        self.assertEqual(job_ids(source), {"test", "cited-tests"})
        self.assertIn("shard: [1, 2]", source)
        self.assertIn("--ci-shard ${{ matrix.shard }}", source)
        self.assertIn("name: Every cited test ran and passed", source)
        self.assertIn("needs: test\n    if: ${{ always() }}", source)
        self.assertIn("SHARD_RESULT: ${{ needs.test.result }}", source)
        self.assertIn("python scripts/check_shard_reports.py reports", source)
        self.assertIn("wirth validate --base HEAD^1", source)
        self.assertIn("Require README approval from @weiks", source)
        for filename in ("open-codex-cases.yml", "report-size.yml", "incidents.yml"):
            self.assertIn("merge_group", workflow(filename), filename)

    # Why: #1630
    def test_linux_shard_runs_pytest_with_a_symlinked_temp_directory(self):
        source = workflow("pr-checks.yml")
        step = source.partition("- name: Run this shard of the Linux suite")[2].partition("\n      - ")[0]
        self.assertIn(
            'mkdir "$RUNNER_TEMP/pytest-real"\nln -s "$RUNNER_TEMP/pytest-real" "$RUNNER_TEMP/pytest-link"\n'
            'TMPDIR="$RUNNER_TEMP/pytest-link" python -m pytest tests ',
            "\n".join(line.strip() for line in re.sub(r"\\\n *", "", step).splitlines()),
        )

    # Why: #1631
    def test_queue_and_pr_compare_native_linux_and_windows_reports(self):
        source = workflow("fixture-parity.yml")
        for event in ("merge_group", "pull_request"):
            self.assertRegex(source, rf"(?m)^  {event}:$")
        self.assertNotIn("macos", source)
        for setting in (
            "ubuntu-24.04", "windows-latest", "STAY_SAFE_PLATFORM_REPORTS:",
            "test_fixture_home_reports_both_agents_in_markdown_and_json",
            "name: fixture-${{ matrix.platform }}", "if-no-files-found: error",
            "needs: generate", "needs.generate.result", "pattern: fixture-*", "path: reports",
            "if: ${{ !cancelled() }}",
            "name: Linux and Windows fixture reports match",
            "run: bash scripts/compare_fixtures.sh",
        ):
            self.assertIn(setting, source)

    # Why: #1447, #1488
    def test_full_main_run_keeps_nine_reports_and_all_platform_checks(self):
        source = workflow("checks.yml")
        self.assertEqual(job_ids(source), {
            "test", "real-subprocess", "windows-readers", "cited-tests",
            "fixture-parity", "old-python", "python-recovery", "track-failures",
        })
        windows = source.split("\n  windows-readers:\n", 1)[1]
        windows = re.split(r"(?m)^  [\w-]+:", windows, maxsplit=1)[0]
        self.assertNotRegex(windows, r"(?m)^    if *:")
        triggers = source.partition("\non:\n")[2].partition("\npermissions:")[0]
        self.assertRegex(triggers, r"(?m)^  schedule:$")
        self.assertRegex(triggers, r"(?m)^  workflow_dispatch:$")
        self.assertNotRegex(triggers, r"(?m)^  (pull_request|merge_group|push):$")
        for setting in (
            "os: [ubuntu-24.04, macos-latest]", "python: ['3.9', '3.10', '3.11', '3.x']",
            "macos-26-intel", "EXPECTED_REPORTS: 9", "wirth check reports/junit-*.xml",
            "STAY_SAFE_TEST_REAL_SUBPROCESS: '1'", "STAY_SAFE_PLATFORM_REPORTS:",
            "test_claude_windows_managed_settings.py", "run: bash scripts/compare_fixtures.sh",
            "old_python_check.py", "Python 3.8 to 3.15 recovery",
            "Track workflow failures on main", "github.ref == 'refs/heads/main'",
        ):
            self.assertIn(setting, source)
        comparison = (ROOT / "scripts/compare_fixtures.sh").read_text(encoding="utf-8")
        self.assertIn("python3 -m scripts.fixture_parity", comparison)
        self.assertIn("diff -u linux.md windows.md", comparison)
        self.assertIn("diff -u linux.json windows.json", comparison)
        arm64 = workflow("arm64.yml")
        self.assertIn("test \"$(uname -m)\" = arm64", arm64)
        self.assertIn("Track workflow failures on main", arm64)
        self.assertIn("github.ref == 'refs/heads/main'", arm64)

    # Why: #1447, #1488
    def test_linux_shards_partition_every_collected_item_once(self):
        collection = list(range(7))
        shards = []
        for shard in (1, 2):
            config = Mock()
            config.getoption.return_value = shard
            items = collection.copy()
            pytest_collection_modifyitems(config, items)
            removed = [item for item in collection if item not in items]
            config.hook.pytest_deselected.assert_called_once_with(items=removed)
            shards.append(items)
        self.assertCountEqual(shards[0] + shards[1], collection)

    # Why: #1447
    def test_shard_gate_refuses_bad_results_and_requires_both_real_reports(self):
        script = ROOT / "scripts" / "check_shard_reports.py"
        self.assertIn(script.name, workflow("pr-checks.yml"))
        with tempfile.TemporaryDirectory() as temp:
            reports = Path(temp)
            for name in LINUX_SHARDS:
                (reports / name).write_text(
                    '<testsuites><testsuite><testcase name="test_pass"/></testsuite></testsuites>',
                    encoding="utf-8",
                )
            args = [str(script), temp]

            def check(result):
                with patch.dict("os.environ", {"SHARD_RESULT": result}):
                    with patch.object(sys, "argv", args), patch("subprocess.run") as run:
                        run.return_value.returncode = 0
                        with self.assertRaises(SystemExit) as exit:
                            runpy.run_path(str(script), run_name="__main__")
                        return exit.exception.code, run.call_args

            status, called = check("success")
            self.assertEqual(status, 0)
            self.assertEqual(called.args[0], ["wirth", "check", *(str(reports / name) for name in LINUX_SHARDS)])
            for result in ("failure", "cancelled", "skipped", ""):
                with self.subTest(result=result):
                    status, called = check(result)
                    self.assertNotEqual(status, 0)
                    self.assertIsNone(called)
            for name in LINUX_SHARDS:
                with self.subTest(report=name):
                    path = reports / name
                    passed = path.read_text(encoding="utf-8")
                    path.unlink()
                    status, called = check("success")
                    self.assertNotEqual(status, 0)
                    self.assertIsNone(called)
                    failed = ElementTree.fromstring(passed)
                    ElementTree.SubElement(failed.find(".//testcase"), "failure")
                    ElementTree.ElementTree(failed).write(path)
                    status, called = check("success")
                    self.assertNotEqual(status, 0)
                    self.assertIsNone(called)
                    path.write_text(passed, encoding="utf-8")

    # Why: #1447
    def test_release_checks_the_tagged_sha_and_rejects_missing_or_failed_mac_jobs(self):
        script = ROOT / "scripts" / "check_release_macos.py"
        self.assertIn("python -m scripts.check_release_macos", workflow("release.yml"))
        checks = [{"id": number, "name": name, "status": "completed", "conclusion": "success",
                   "app": {"slug": "github-actions"}} for number, name in enumerate(MAC_JOBS)]
        args = ["gh", "api", "--paginate", "--slurp",
                f"repos/chalkbadger/stay-safe/commits/{SHA}/check-runs?filter=all&per_page=100"]

        def release(records):
            with patch.dict("os.environ", {"GITHUB_SHA": SHA, "GITHUB_REPOSITORY": "chalkbadger/stay-safe"}):
                with patch("subprocess.run") as run:
                    run.return_value.stdout = json.dumps([{"check_runs": records[:3]}, {"check_runs": records[3:]}])
                    with self.assertRaises(SystemExit) as exit:
                        runpy.run_path(str(script), run_name="__main__")
                    self.assertEqual(run.call_args.args[0], args)
                    return exit.exception.code

        self.assertEqual(release(checks), 0)
        failed_arm64 = {**checks[0], "name": "arm64 Mac tests", "id": 100, "conclusion": "failure"}
        self.assertEqual(release([*checks, failed_arm64]), 0)
        for check in checks:
            with self.subTest(name=check["name"]):
                missing = [record for record in checks if record is not check]
                self.assertNotEqual(release(missing), 0)
                failed = {**check, "id": 100, "conclusion": "failure"}
                unrelated = {**check, "id": 101, "app": {"slug": "other-app"}}
                self.assertNotEqual(release([*checks, failed, unrelated]), 0)

    # Why: #1447
    def test_each_main_workflow_tracks_current_failures_and_ignores_stale_runs(self):
        helper = tracker.MacosMainIssueTests()

        for name, job, platform, title in (
            ("Checks", "windows-readers", "windows-latest", "Checks fail on main"),
            ("Daily arm64 Mac", "arm64 Mac tests", "macos-latest", "Daily arm64 Mac fails on main"),
        ):
            updates = partial(helper.updates, workflow=name)
            with self.subTest(workflow=name):
                failures = [recorded_job(job, "failure", platform)]
                writes = updates(failures, [[]])
                self.assertEqual(len(writes), 1)
                [(method, endpoint, fields)] = writes
                self.assertEqual((method, endpoint, fields["title"]), ("POST", ISSUES, title))
                for value in (SHA, RUN_URL, job):
                    self.assertIn(value, fields["body"])
                issue = {"number": 321, "title": title}
                [(method, endpoint, _)] = updates(failures, [[issue]])
                self.assertEqual((method, endpoint), ("POST", ISSUES + "/321/comments"))
                self.assertEqual(updates(failures, [[issue]], head=NEWER_SHA), [])
                green = [{**failures[0], "conclusion": "success"}]
                self.assertEqual(updates(green, [[issue]], head=NEWER_SHA), [])
                self.assertEqual(updates(green, [[issue]])[-1], ("PATCH", ISSUES + "/321", {"state": "closed"}))
