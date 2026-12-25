import json
import os
import subprocess


TITLE = "macOS Checks fail on main"
TRACKER_JOB = "Track workflow failures on main"
WORKFLOW_TITLES = {
    "Checks": "Checks fail on main",
    "Daily arm64 Mac": "Daily arm64 Mac fails on main",
}


def run_json(*args):
    result = subprocess.run(list(args), check=True, capture_output=True, text=True, timeout=60)
    return json.loads(result.stdout)


def run_jobs(repo, run_id):
    endpoint = f"{repo}/actions/runs/{run_id}/jobs?filter=latest&per_page=100"
    for page in run_json("gh", "api", "--paginate", "--slurp", endpoint):
        yield from page["jobs"]


def write_issue(method, endpoint, **fields):
    args = ["gh", "api", "--method", method, endpoint]
    for name, value in fields.items():
        args.extend(["--raw-field", f"{name}={value}"])
    subprocess.run(args, check=True, timeout=60)


def main():
    repository = os.environ["GITHUB_REPOSITORY"]
    repo = f"repos/{repository}"
    run_id = os.environ["GITHUB_RUN_ID"]
    commit = os.environ["GITHUB_SHA"]
    repository_url = f"{os.environ['GITHUB_SERVER_URL']}/{repository}"
    run_url = f"{repository_url}/actions/runs/{run_id}"

    workflow = os.environ.get("TRACK_WORKFLOW")
    jobs = list(run_jobs(repo, run_id))
    if workflow is None:
        jobs = [job for job in jobs if any(label.startswith("macos-") for label in job["labels"])]
        title, scope, run_name = TITLE, "macOS", "Checks"
    else:
        jobs = [job for job in jobs if job["name"] != TRACKER_JOB]
        title, scope, run_name = WORKFLOW_TITLES[workflow], workflow, workflow

    failed = [job["name"] for job in jobs if job["conclusion"] in ("failure", "timed_out")]
    green = bool(jobs) and all(job["conclusion"] == "success" for job in jobs)
    if not failed and not green:
        return

    main_ref = subprocess.run(
        ["git", "ls-remote", "--exit-code", f"{repository_url}.git", "refs/heads/main"],
        check=True, capture_output=True, text=True, timeout=60,
    )
    head = main_ref.stdout.split()[0]
    if head != commit:
        print(f"Skipped {scope} tracking issue update for {commit}: main is now at {head}.")
        return

    issues = f"{repo}/issues"
    pages = run_json("gh", "api", "--paginate", "--slurp", f"{issues}?state=open&per_page=100")
    number = next(
        (issue["number"] for page in pages for issue in page
         if issue["title"] == title and "pull_request" not in issue),
        None,
    )
    if failed:
        job_list = "\n".join(f"- {name}" for name in failed)
        body = f"{scope} jobs failed at `{commit}` in this [{run_name} run]({run_url}).\n\n{job_list}"
        if number is None:
            write_issue("POST", issues, title=title, body=body)
        else:
            write_issue("POST", f"{issues}/{number}/comments", body=body)
    elif number is not None:
        body = f"All {scope} jobs passed at `{commit}` in this [{run_name} run]({run_url})."
        write_issue("POST", f"{issues}/{number}/comments", body=body)
        write_issue("PATCH", f"{issues}/{number}", state="closed")


if __name__ == "__main__":
    main()
