import json
import os
from pathlib import Path
import runpy
from subprocess import CompletedProcess
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "macos_main_issue.py"
TITLE = "macOS Checks fail on main"
REPO = "chalkbadger/stay-safe"
SHA = "9865a172e1a04385ed9626032047f64cb7818009"
RUN = 51584474568
RUN_URL = f"https://github.com/{REPO}/actions/runs/{RUN}"
API = f"repos/{REPO}"
JOBS = f"https://api.github.com/{API}/actions/runs/{RUN}/jobs"
ISSUES = f"{API}/issues"
RECOVERY = "Python 3.8 to 3.15 recovery"
MATRIX = "test (macos-latest, 3.11)"
SECOND_MATRIX = "test (macos-latest, 3.10)"
LINUX = "Every cited test ran and passed"
OPEN_ISSUE = {"number": 1325, "title": TITLE, "state": "open", "body": "First failing commit: abc123"}
SIMILAR_ISSUE = {"number": 1323, "title": TITLE + " again", "state": "open"}
PULL_REQUEST = {"number": 1324, "title": TITLE, "state": "open", "pull_request": {}}


def recorded_job(name, conclusion, label="macos-26-intel", attempt=1):
    return {
        "name": name, "labels": [label], "status": "completed", "conclusion": conclusion,
        "run_attempt": attempt,
    }


class MacosMainIssueTests(unittest.TestCase):
    def updates(self, macos, issues, later_jobs=(), latest_jobs=None):
        linux = recorded_job(LINUX, "failure", "ubuntu-24.04")
        responses = {
            JOBS + "?filter=all&per_page=100&page=1": {"jobs": macos + [linux]},
            JOBS + "?filter=all&per_page=100&page=2": {"jobs": list(later_jobs)},
            JOBS + "?filter=latest&per_page=100&page=1": {
                "jobs": (macos if latest_jobs is None else latest_jobs) + [linux],
            },
            JOBS + "?filter=latest&per_page=100&page=2": {"jobs": list(later_jobs)},
            ISSUES + "?state=open&per_page=100": issues,
        }
        writes = []

        def run(args, **kwargs):
            if args[0] == "curl":
                data = responses[args[-1]]
            elif args[:4] == ["gh", "api", "--paginate", "--slurp"]:
                data = responses[args[4]]
            elif args[:3] == ["gh", "api", "--method"]:
                method, endpoint = args[3:5]
                fields = dict(field.split("=", 1) for field in args[6::2])
                writes.append((method, endpoint, fields))
                data = {"number": 1325}
            else:
                self.fail(f"Unexpected command: {args}")
            return CompletedProcess(args, 0, stdout=json.dumps(data))

        self.assertTrue(SCRIPT.is_file(), "The workflow has no macOS tracking issue command")
        env = {
            "GITHUB_API_URL": "https://api.github.com",
            "GITHUB_REPOSITORY": REPO,
            "GITHUB_RUN_ID": str(RUN),
            "GITHUB_SERVER_URL": "https://github.com",
            "GITHUB_SHA": SHA,
        }
        with patch.dict(os.environ, env, clear=True), patch("subprocess.run", side_effect=run):
            runpy.run_path(str(SCRIPT), run_name="__main__")
        return writes

    def assert_failure_body(self, body, *failed):
        for value in (SHA, RUN_URL, *failed):
            self.assertIn(value, body)
        self.assertNotIn(RECOVERY, body)
        self.assertNotIn(LINUX, body)

    # Why: #1325
    def test_opens_exactly_one_issue_listing_all_failed_macos_jobs(self):
        jobs = [
            recorded_job(RECOVERY, "success"),
            recorded_job(MATRIX, "failure"),
            recorded_job(SECOND_MATRIX, "failure"),
        ]
        [(method, endpoint, fields)] = self.updates(jobs, [[SIMILAR_ISSUE, PULL_REQUEST]])
        self.assertEqual((method, endpoint, fields["title"]), ("POST", ISSUES, TITLE))
        self.assert_failure_body(fields["body"], MATRIX, SECOND_MATRIX)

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
        jobs = [recorded_job(f"Other job {index}", "success", "ubuntu-24.04") for index in range(99)]
        later_jobs = [recorded_job(MATRIX, "failure")]
        [(method, endpoint, fields)] = self.updates(jobs, [[]], later_jobs)
        self.assertEqual((method, endpoint), ("POST", ISSUES))
        self.assert_failure_body(fields["body"], MATRIX)

    # Why: #1325
    def test_rerunning_one_job_keeps_other_macos_results_and_replaces_its_old_result(self):
        recovery = recorded_job(RECOVERY, "failure")
        retry = recorded_job(MATRIX, "success", attempt=2)
        jobs = [retry, recorded_job(MATRIX, "failure"), recovery]
        writes = self.updates(jobs, [[OPEN_ISSUE]], latest_jobs=[retry])
        self.assertEqual(len(writes), 1, writes)
        [(method, endpoint, fields)] = writes
        self.assertEqual((method, endpoint), ("POST", ISSUES + "/1325/comments"))
        self.assertIn(SHA, fields["body"])
        self.assertIn(RECOVERY, fields["body"])
        self.assertNotIn(MATRIX, fields["body"])

        jobs[-1] = recorded_job(RECOVERY, "success")
        [comment, close] = self.updates(jobs, [[OPEN_ISSUE]], latest_jobs=[retry])
        self.assertEqual(comment[:2], ("POST", ISSUES + "/1325/comments"))
        self.assertIn("All macOS jobs passed", comment[2]["body"])
        self.assertEqual(close, ("PATCH", ISSUES + "/1325", {"state": "closed"}))
