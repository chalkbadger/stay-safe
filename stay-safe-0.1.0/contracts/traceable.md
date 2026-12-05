# Fixed evidence links
Issue: https://github.com/chalkbadger/stay-safe/issues/19

## [traceable] A report names the exact code version that produced it, so a reviewer can check its findings later.
- [tests/traceable/test_revision.py](../tests/traceable/test_revision.py): The report names the commit it ran from and links its rules and evidence at that commit.
- [tests/traceable/test_revision.py](../tests/traceable/test_revision.py): If the commit can't be determined, the report says so, leaves out the links, keeps the findings and exits 2.
- [tests/traceable/test_revision.py](../tests/traceable/test_revision.py): The report says it checks neither local edits nor whether the commit is on GitHub.
- [tests/traceable/test_revision.py](../tests/traceable/test_revision.py): Editing a source file changes its hash but not the reported commit.
- [tests/traceable/test_layouts.py](../tests/traceable/test_layouts.py): In every supported checkout layout, the reported commit matches `git rev-parse HEAD`.
- [tests/traceable/test_revision.py](../tests/traceable/test_revision.py): A checkout with Windows line endings still reports its commit and links.
- [tests/traceable/test_invalid_metadata.py](../tests/traceable/test_invalid_metadata.py): Malformed Git metadata gives "revision unknown" and exit 2, and never shows the file's contents.
- [tests/traceable/test_ref_names.py](../tests/traceable/test_ref_names.py): Branch names are accepted or rejected exactly as `git check-ref-format` decides.
- [tests/traceable/test_fingerprints.py](../tests/traceable/test_fingerprints.py): A missing source file gives a gap naming it, keeps the findings and exits 2.
