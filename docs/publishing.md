# Publish the package

A release is one pull request and one tag. The `Release` workflow does the rest.

## Prepare

1. Choose the next version. Published versions cannot be uploaded again.
2. Run `python3 scripts/set_version.py X.Y.Z --with-data`. It rewrites the version in
   `pyproject.toml` and in the README, the usage guide and both scanner instruction files.
   The command verifies the public data signature before changing any files.
   Commit the refreshed `stay_safe/stay-safe-v1.json` as part of the release PR.
   Commit the updated `docs/local-scan-prompt.txt` and push that commit to GitHub.
   Open the published file at its full commit ID and compare it with the local
   instructions. Once they match exactly, update both README links to that ID,
   push the README change, and check that both published links open the file.
   The README tests read the local copy without fetching the pinned URL.
   PyPI shows the README from the uploaded package, and it cannot be changed after
   upload, so these change before the build.
   For the first release with the [cloud quickstart](usage.md#claude-code-cloud), run the published message through
   [the hosted acceptance cases](https://github.com/chalkbadger/stay-safe/issues/300).
3. Review `release-notes/vX.Y.Z.md`. The preparation command appends pending entries from
   `release-notes/unreleased.md` to the version draft and resets the pending file to its heading.
   Create the draft yourself when there are no pending entries. Commit both files when they change.
   Write `RELEASE_COMMIT` wherever the notes name
   or link the source commit; the workflow replaces it with the tagged commit.
4. Open a pull request. Get [README approval](../CONTRIBUTING.md#readme-approval)
   from @weiks on the final revision before merging. `tests/test_version_pins.py`
   fails if any install command names another version.

## Release

Run the full matrix on `main` after a wave settles. Start both workflows:

```sh
gh workflow run checks.yml --ref main
gh workflow run arm64.yml --ref main
```

Before tagging, run `gh workflow run checks.yml --ref main` if needed. Confirm
that the four Intel Mac Python jobs and the Intel Mac Python recovery job
passed on the exact commit you intend to tag. A scheduled Checks run on that
same commit can supply the results.

Tag the merge commit on `main` and push the tag:

```sh
git tag vX.Y.Z MERGE_COMMIT
git push origin vX.Y.Z
```

The workflow then:

1. checks the Intel Mac Python jobs and Python recovery on the exact tagged commit and prints
   each job's result;
2. checks that the tagged commit is on `main`, that the tag matches every version
   pin, and that the notes file exists;
3. checks that the tagged bundle matches the public chalkbadger data before building,
   including changes published on the same day;
4. runs `python check_tests.py` and `python -m build`;
5. uploads both distributions to PyPI with trusted publishing, so no token is stored;
6. runs the public package with `uvx --python 3.11 stay-safe@X.Y.Z` on a committed
   synthetic config, in Markdown and SARIF, and records the version, tagged commit,
   platform, Python, exit statuses and the report's own commit in the run summary;
7. creates the GitHub release from the notes file.

If a step before the upload fails, delete the tag, fix the problem and tag again.
If the bundle has fallen behind, rerun the preparation command for the same version
and merge the refreshed bundle before tagging again.
If a step after the upload fails, the version is spent: fix the problem and publish
a new version.

## One-time setup

On PyPI, under the project's publishing settings, add a trusted publisher for
GitHub with owner `chalkbadger`, repository `stay-safe`, workflow `release.yml` and
environment `pypi`. In the repository settings, the `pypi` environment can require
a reviewer, so each upload waits for the maintainer's approval.

## By hand

Before running `uv publish`, find the run for the exact tagged commit in
[Checks](https://github.com/chalkbadger/stay-safe/actions/workflows/checks.yml).
Verify that all [required Mac jobs](../scripts/check_release_macos.py) passed.
If the workflow cannot run, build from a clean checkout of the tagged commit:

```sh
python3 -m pip install build "setuptools>=77" wheel
python3 scripts/set_version.py --check --with-data X.Y.Z
python3 check_tests.py
python3 -m build
uv publish dist/*
```

Use PyPI's credential prompt or its supported environment configuration; never
commit a token. The build rejects a dirty checkout or an archive without a full
source revision. Then verify in a new directory:

```sh
uvx --python 3.11 stay-safe@X.Y.Z --help
uvx --python 3.11 stay-safe@X.Y.Z --save
```

The explicit Python option matters: uv 0.13.8 on a Mac whose only PATH Python
was 3.9.6 rejected the package without it instead of selecting a newer interpreter.
