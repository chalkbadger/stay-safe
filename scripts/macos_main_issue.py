from itertools import count
import json
import os
import subprocess


TITLE = "macOS Checks fail on main"


def run_json(*args):
    result = subprocess.run(list(args), check=True, capture_output=True, text=True, timeout=60)
    return json.loads(result.stdout)


def run_jobs(api, repo, run_id):
    endpoint = f"{api}/{repo}/actions/runs/{run_id}/jobs?filter=all&per_page=100"
    for page in count(1):
        jobs = run_json("curl", "--fail", "--silent", "--show-error", f"{endpoint}&page={page}")["jobs"]
        yield from jobs
        if len(jobs) < 100:
            return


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
    run_url = f"{os.environ['GITHUB_SERVER_URL']}/{repository}/actions/runs/{run_id}"

    macos = {}
    for job in run_jobs(os.environ["GITHUB_API_URL"], repo, run_id):
        if not any(label.startswith("macos-") for label in job["labels"]):
            continue
        name = job["name"]
        if name not in macos or job["run_attempt"] > macos[name]["run_attempt"]:
            macos[name] = job
    failed = [name for name, job in macos.items() if job["conclusion"] in ("failure", "timed_out")]
    green = bool(macos) and all(job["conclusion"] == "success" for job in macos.values())
    if not failed and not green:
        return

    issues = f"{repo}/issues"
    pages = run_json("gh", "api", "--paginate", "--slurp", f"{issues}?state=open&per_page=100")
    number = next(
        (issue["number"] for page in pages for issue in page
         if issue["title"] == TITLE and "pull_request" not in issue),
        None,
    )
    if failed:
        job_list = "\n".join(f"- {name}" for name in failed)
        body = f"macOS jobs failed at `{commit}` in this [Checks run]({run_url}).\n\n{job_list}"
        if number is None:
            write_issue("POST", issues, title=TITLE, body=body)
        else:
            write_issue("POST", f"{issues}/{number}/comments", body=body)
    elif number is not None:
        body = f"All macOS jobs passed at `{commit}` in this [Checks run]({run_url})."
        write_issue("POST", f"{issues}/{number}/comments", body=body)
        write_issue("PATCH", f"{issues}/{number}", state="closed")


if __name__ == "__main__":
    main()
