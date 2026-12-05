# Shell environment inheritance
Issue: https://github.com/chalkbadger/stay-safe/issues/10

## [environment_inheritance] Each selected file reports its supported shell environment policy and flags `inherit = "all"`, explicit or default.
- [tests/environment_inheritance/test_policy.py](../tests/environment_inheritance/test_policy.py): Supported policy fixtures show each setting with its explicit or default origin, and `inherit = "all"`, explicit or default, is flagged whatever `ignore_default_excludes` says.
- [tests/environment_inheritance/test_policy.py](../tests/environment_inheritance/test_policy.py): Only `inherit` and `ignore_default_excludes` are understood; an invalid value or any other field gives an inspection gap and suppresses the environment finding.
- [tests/environment_inheritance/test_policy.py](../tests/environment_inheritance/test_policy.py): Markdown and JSON CLI output present the cited environment finding, and the exit status reflects inspection gaps only, not the finding.
