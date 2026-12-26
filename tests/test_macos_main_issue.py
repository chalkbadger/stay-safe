import json
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import runpy
from subprocess import CalledProcessError, CompletedProcess
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "macos_main_issue.py"
TITLE = "Checks fail on main"
REPO = "chalkbadger/stay-safe"
SHA = "9865a172e1a04385ed9626032047f64cb7818009"
NEWER_SHA = "de68a80062826d42c5eba7ff9d52efc166f0a7a7"
RUN = 51584474568
RUN_URL = f"https://github.com/{REPO}/actions/runs/{RUN}"
API = f"repos/{REPO}"
ISSUES = f"{API}/issues"
RECOVERY = "Python 3.8 to 3.15 recovery"
MATRIX = "test (macos-latest, 3.11)"
SECOND_MATRIX = "test (macos-latest, 3.10)"
LINUX = "Every cited test ran and passed"
OPEN_ISSUE = {"number": 1325, "title": TITLE, "state": "open", "body": "First failing commit: abc123"}
SIMILAR_ISSUE = {"number": 1323, "title": TITLE + " again", "state": "open"}
PULL_REQUEST = {"number": 1324, "title": TITLE, "state": "open", "pull_request": {}}


def recorded_job(name, conclusion, label="macos-26-intel"):
    return {"name": name, "labels": [label], "conclusion": conclusion}


class MacosMainIssueTests(unittest.TestCase):
    def updates(self, jobs, issues, *, workflow="Checks", later_jobs=None, run_id=RUN, sha=SHA,
                head=None, head_status=0, writes=None):
        endpoint = f"{API}/actions/runs/{run_id}/jobs?filter=latest&per_page=100"
        pages = [{"jobs": jobs}]
        if later_jobs is not None:
            pages.append({"jobs": later_jobs})
        responses = {
            endpoint: pages,
            ISSUES + "?state=open&per_page=100": issues,
        }
        if writes is None:
            writes = []

        def run(args, **kwargs):
            if args == ["git", "ls-remote", "--exit-code", f"https://github.com/{REPO}.git", "refs/heads/main"]:
                stdout = "" if head_status else f"{head or sha}\trefs/heads/main\n"
                result = CompletedProcess(args, head_status, stdout=stdout)
                if kwargs.get("check"):
                    result.check_returncode()
                return result
            if args[:4] == ["gh", "api", "--paginate", "--slurp"]:
                self.assertEqual(os.environ["GH_TOKEN"], "offline-test-token")
                data = responses[args[4]]
            elif args[:3] == ["gh", "api", "--method"]:
                method, endpoint = args[3:5]
                fields = dict(field.split("=", 1) for field in args[6::2])
                writes.append((method, endpoint, fields))
                data = {"number": 1325}
            else:
                self.fail(f"Unexpected command: {args}")
            return CompletedProcess(args, 0, stdout=json.dumps(data))

        self.assertTrue(SCRIPT.is_file(), "The workflow has no workflow tracking issue command")
        env = {
            "GH_TOKEN": "offline-test-token",
            "GITHUB_REPOSITORY": REPO,
            "GITHUB_RUN_ID": str(run_id),
            "GITHUB_SERVER_URL": "https://github.com",
            "GITHUB_SHA": sha,
            "TRACK_WORKFLOW": workflow,
        }
        with patch.dict(os.environ, env, clear=True), patch("subprocess.run", side_effect=run):
            runpy.run_path(str(SCRIPT), run_name="__main__")
        return writes

    def assert_failure_body(self, body, *failed):
        for value in (SHA, RUN_URL, *failed):
            self.assertIn(value, body)
        self.assertNotIn(RECOVERY, body)
        if LINUX not in failed:
            self.assertNotIn(LINUX, body)
        self.assertNotIn("Track workflow failures on main", body)

    # Why: #1325
    def test_opens_exactly_one_issue_listing_all_failed_workflow_jobs(self):
        jobs = [
            recorded_job(RECOVERY, "success"),
            recorded_job(MATRIX, "failure"),
            recorded_job(SECOND_MATRIX, "timed_out"),
            recorded_job(LINUX, "failure", "ubuntu-24.04"),
            recorded_job("Track workflow failures on main", "failure", "ubuntu-24.04"),
        ]
        [(method, endpoint, fields)] = self.updates(jobs, [[SIMILAR_ISSUE, PULL_REQUEST]])
        self.assertEqual((method, endpoint, fields["title"]), ("POST", ISSUES, TITLE))
        self.assert_failure_body(fields["body"], MATRIX, SECOND_MATRIX, LINUX)

    # Why: #1325
    def test_comments_on_exact_open_issue_and_preserves_its_first_failure(self):
        jobs = [
            recorded_job("New coverage job", "failure", "macos-26"),
            recorded_job(RECOVERY, "skipped"),
        ]
        [(method, endpoint, fields)] = self.updates(jobs, [[SIMILAR_ISSUE], [OPEN_ISSUE]])
        self.assertEqual((method, endpoint), ("POST", ISSUES + "/1325/comments"))
        self.assert_failure_body(fields["body"], "New coverage job")

    # Why: #1325
    def test_comments_with_green_commit_before_closing_the_open_issue(self):
        jobs = [recorded_job(MATRIX, "success"), recorded_job(RECOVERY, "success")]
        [comment, close] = self.updates(jobs, [[OPEN_ISSUE]])
        self.assertEqual(comment[:2], ("POST", ISSUES + "/1325/comments"))
        self.assertIn(SHA, comment[2]["body"])
        self.assertEqual(close, ("PATCH", ISSUES + "/1325", {"state": "closed"}))

    # Why: #1325
    def test_green_run_without_a_tracking_issue_posts_nothing(self):
        jobs = [recorded_job(MATRIX, "success"), recorded_job(RECOVERY, "success")]
        self.assertEqual(self.updates(jobs, [[SIMILAR_ISSUE]]), [])

    # Why: #1340
    def test_stale_failed_run_skips_opening_an_issue(self):
        jobs = [recorded_job(MATRIX, "failure")]
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(self.updates(jobs, [[]], head=NEWER_SHA), [])
        self.assertEqual(output.getvalue().splitlines(), [
            f"Skipped Checks tracking issue update for {SHA}: main is now at {NEWER_SHA}.",
        ])

    # Why: #1340
    def test_stale_green_run_skips_closing_the_open_issue(self):
        jobs = [recorded_job(MATRIX, "success"), recorded_job(RECOVERY, "success")]
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(self.updates(jobs, [[OPEN_ISSUE]], head=NEWER_SHA), [])
        self.assertEqual(output.getvalue().splitlines(), [
            f"Skipped Checks tracking issue update for {SHA}: main is now at {NEWER_SHA}.",
        ])

    # Why: #1340
    def test_failed_main_head_read_raises_without_writing_the_issue(self):
        jobs = [recorded_job(MATRIX, "failure")]
        writes = []
        with self.assertRaises(CalledProcessError) as error:
            self.updates(jobs, [[]], head_status=128, writes=writes)
        self.assertEqual(error.exception.returncode, 128)
        self.assertEqual(writes, [])

    # Why: #1325
    def test_cancelled_skipped_or_missing_macos_jobs_leave_the_issue_as_it_is(self):
        for jobs in (
            [recorded_job(MATRIX, "success"), recorded_job(RECOVERY, "cancelled")],
            [recorded_job(MATRIX, "success"), recorded_job(RECOVERY, "skipped")],
            [],
        ):
            with self.subTest(jobs=jobs):
                self.assertEqual(self.updates(jobs, [[OPEN_ISSUE]]), [])
                self.assertEqual(self.updates(jobs, [[]]), [])

    # Why: #1325
    def test_later_pages_can_contain_failed_macos_jobs(self):
        jobs = [recorded_job(f"Other job {index}", "success", "ubuntu-24.04") for index in range(100)]
        later_jobs = [recorded_job(MATRIX, "failure")]
        [(method, endpoint, fields)] = self.updates(jobs, [[]], later_jobs=later_jobs)
        self.assertEqual((method, endpoint), ("POST", ISSUES))
        self.assert_failure_body(fields["body"], MATRIX)

    # Why: #1325
    def test_closes_the_issue_only_once_skipped_rerun_jobs_also_pass(self):
        run_id = 51202717996
        sha = "de68a80062826d42c5eba7ff9d52efc166f0a7a7"
        jobs = [
            recorded_job("test (macos-latest, 3.10)", "success", "macos-26-intel"),
            recorded_job("old-python (ubuntu-24.04)", "success", "ubuntu-24.04"),
            recorded_job("test (macos-latest, 3.9)", "success", "macos-26-intel"),
            recorded_job("test (macos-latest, 3.11)", "success", "macos-26-intel"),
            recorded_job("test (ubuntu-24.04, 3.x)", "success", "ubuntu-24.04"),
            recorded_job("Python 3.8 to 3.15 recovery", "success", "macos-26-intel"),
            recorded_job("test (ubuntu-24.04, 3.9)", "success", "ubuntu-24.04"),
            recorded_job("windows-readers", "skipped", "windows-latest"),
            recorded_job("test (ubuntu-24.04, 3.10)", "success", "ubuntu-24.04"),
            recorded_job("test (ubuntu-24.04, 3.11)", "success", "ubuntu-24.04"),
            recorded_job("test (macos-latest, 3.x)", "success", "macos-26-intel"),
            recorded_job("Every cited test ran and passed", "success", "ubuntu-24.04"),
            recorded_job("Linux and Windows fixture reports match", "skipped", "ubuntu-24.04"),
        ]
        self.assertEqual(self.updates(jobs, [[OPEN_ISSUE]], run_id=run_id, sha=sha), [])
        for job in jobs:
            if job["conclusion"] == "skipped":
                job["conclusion"] = "success"
        [comment, close] = self.updates(jobs, [[OPEN_ISSUE]], run_id=run_id, sha=sha)
        self.assertEqual(comment[:2], ("POST", ISSUES + "/1325/comments"))
        self.assertIn(f"All Checks jobs passed at `{sha}`", comment[2]["body"])
        self.assertIn(f"https://github.com/{REPO}/actions/runs/{run_id}", comment[2]["body"])
        self.assertEqual(close, ("PATCH", ISSUES + "/1325", {"state": "closed"}))
