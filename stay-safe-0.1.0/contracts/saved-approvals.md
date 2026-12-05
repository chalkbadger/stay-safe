# Saved command approvals
Issue: https://github.com/chalkbadger/stay-safe/issues/29

## [saved_approvals] The report lists saved-format approval candidates from Codex's rules files and tells you when a rules file is missing, unreadable, or contains rules it does not evaluate.
- [tests/saved_approvals/test_rules.py](../tests/saved_approvals/test_rules.py): For each approval in Codex's saved one-line format, the report gives its file line number and count of saved command parts.
- [tests/saved_approvals/test_rules.py](../tests/saved_approvals/test_rules.py): An approval whose first word is exactly one of `git gh npm npx pnpm yarn node python python3 pip pip3 uv cargo go make docker kubectl curl wget ssh bash sh rm mv cp chmod` shows that name; any other first word, such as `sudo`, `/usr/bin/git` or `Git`, shows no word.
- [tests/saved_approvals/test_rules.py](../tests/saved_approvals/test_rules.py): An approval with one saved command part, such as `curl`, is marked broad because it puts no limits on later arguments; approvals with more parts are not labelled broad.
- [tests/saved_approvals/test_rules.py](../tests/saved_approvals/test_rules.py): The report explains the saved permission to run commands beginning with those parts outside Codex's restricted environment without asking again.
- [tests/saved_approvals/test_rules.py](../tests/saved_approvals/test_rules.py): A `prompt` or `forbidden` line, alone or beside an `allow` line, counts as an unsupported line: the check is incomplete, and the `allow` line stays listed.
- [tests/saved_approvals/test_rules.py](../tests/saved_approvals/test_rules.py): The report checks only the files you select, without combining their rules; with no selection, it checks `config.toml` and `rules/default.rules` in the Codex home.
- [tests/saved_approvals/test_other_rules_files.py](../tests/saved_approvals/test_other_rules_files.py): In a run with no file arguments, another `.rules` file beside `default.rules` adds a gap that names no file, and the run exits `2`.
- [tests/saved_approvals/test_other_rules_files.py](../tests/saved_approvals/test_other_rules_files.py): That other file is not read: an approval in it is not listed.
- [tests/saved_approvals/test_other_rules_files.py](../tests/saved_approvals/test_other_rules_files.py): A name that does not end in `.rules`, such as `default.rules.bak`, adds no gap.
- [tests/saved_approvals/test_other_rules_files.py](../tests/saved_approvals/test_other_rules_files.py): A `rules/` directory that cannot be listed gives a gap and exit `2`.
- [tests/saved_approvals/test_rules.py](../tests/saved_approvals/test_rules.py): The report says when no default approvals file exists without treating that absence as a problem, but marks the check incomplete when a selected file is missing.
- [tests/saved_approvals/test_rules.py](../tests/saved_approvals/test_rules.py): Except for blank lines and comments, lines outside the supported format make the check incomplete while readable approvals remain listed, without checking whether the whole rules file is valid.
- [tests/saved_approvals/test_rules.py](../tests/saved_approvals/test_rules.py): An unreadable rules file is reported as an incomplete check, with no approvals listed for that file.
- [tests/saved_approvals/test_rules.py](../tests/saved_approvals/test_rules.py): In a Git checkout, the readable report and the JSON version both keep the incident references for each approval entry.
- [tests/saved_approvals/test_rules.py](../tests/saved_approvals/test_rules.py): After you remove a saved approval and run the report again, its entry and explanation disappear.
- [tests/saved_approvals/test_rules.py](../tests/saved_approvals/test_rules.py): The report's scope calls listed entries saved-format approval candidates whose syntax context and current effect (whether Codex would allow them now) are not checked.
