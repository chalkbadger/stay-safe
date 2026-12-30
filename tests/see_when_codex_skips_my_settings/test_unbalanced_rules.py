import json
import os
"""Codex parses every rules file into one policy. When one file fails to parse,
`load_exec_policy_with_warning` falls back to an empty policy, or only the managed
requirements' rules, and logs a warning:
https://github.com/openai/codex/blob/4c7187ed9a402e1fa20b8833552154d6c04d877c/codex-rs/core/src/exec_policy.rs#L732-L746
openai/codex#67761 item 2 reports `codex app-server` running a forbidden `touch`
this way next to a `broken.rules` with an unclosed `prefix_rule(`:
https://github.com/openai/codex/issues/67761
Our reply there: https://github.com/openai/codex/issues/67761#issuecomment-7753373255

Expected lines follow Starlark's lexical rules for comments, strings and brackets:
https://github.com/bazelbuild/starlark/blob/c0af0ea03dc90d3bbc021394b693e6957cc15030/spec.md#string-literals
"""

from stay_safe.report import inspect
from tests.support import ConfigCase, closing_line, gap_items, run_home

CONFIG = 'approval_policy="on-request"\nsandbox_mode="read-only"\n'
BROKEN = 'prefix_rule(pattern=["ls"], decision="allow"\n'
FORBID = 'prefix_rule(pattern=["touch"], decision="forbidden")\n'
MULTILINE = 'prefix_rule(\n    pattern=["git", "push"],\n    decision="forbidden",\n)\n'
UNCHECKED = 'rules-1: Rules contain lines that are not inspected.'
RESTART = UNCHECKED + " Restart Codex after editing the rules file."
OTHER = 'rules-1: Other rules files exist and were not inspected.'
WITHHELD = ('rules-1: A rules file whose name was withheld has an unbalanced bracket or quote '
            'starting on line {line}; Codex may ignore every rules file.')
WITHHELD_MANY = ('rules-1: {count} rules files whose names were withheld have an unbalanced bracket or quote '
                 'starting on line {line}; Codex may ignore every rules file.')
EFFECT = ("When one rules file can't be parsed, Codex may ignore every rules file, so rules that forbid a "
          "command or ask first may not apply in any of them.")


def gap(name, line):
    return (f'rules-1: Rules file {name} has an unbalanced bracket or quote starting on line {line}; '
            'Codex may ignore every rules file.')


def item(name, line, file):
    return (f"**Not checked: whether Codex uses your rules.** Your rules file `{name}` has an unbalanced "
            f"bracket or quote starting on line {line}. {EFFECT}\n\n"
            f"*What to do:* Fix the bracket or quote that starts on line {line} of `{name}`, then run "
            f"stay-safe again.\n\n*File `{file}`*")


def withheld_item(line, file=None):
    return (f"**Not checked: whether Codex uses your rules.** A rules file has an unbalanced bracket or quote "
            f"starting on line {line}. Its name is left out of this report. {EFFECT}\n\n"
            f"*What to do:* Find the `.rules` file with an unbalanced bracket or quote on line {line}, fix it, "
            "then run stay-safe again." + (f"\n\n*File `{file}`*" if file else ""))


def withheld_many_item(count, line):
    return (f"**Not checked: whether Codex uses your rules.** {count} rules files have an unbalanced bracket or "
            f"quote starting on line {line}. Their names are left out of this report. {EFFECT}\n\n"
            f"*What to do:* Find the `.rules` files with an unbalanced bracket or quote on line {line}, fix them, "
            "then run stay-safe again.")


def unbalanced(gaps):
    return [text for text in gaps if 'unbalanced' in text]


class UnbalancedRulesTests(ConfigCase):
    def codex_home(self, default=None, others=()):
        home = self.root / 'codex'
        rules = home / 'rules'
        rules.mkdir(parents=True)
        (home / 'config.toml').write_text(CONFIG)
        if default is not None:
            (rules / 'default.rules').write_text(default)
        for name, text in others:
            (rules / name).write_text(text)
        return home

    def discover(self, home, format_name):
        run = run_home(self.root, '--agent', 'codex', '--format', format_name, CODEX_HOME=str(home))
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        return run.stdout

    def select(self, text, name, format_name):
        rules = self.root / name
        rules.write_text(text)
        config = self.config(CONFIG)
        run = run_home(self.root, '--agent', 'codex', '--config', str(config), '--rules', str(rules),
                       '--format', format_name)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        return run.stdout

    def scan(self, text):
        path = self.root / 'scan.rules'
        path.write_text(text)
        return unbalanced(inspect([], rules_path=path)['inspection_gaps'])

    # Why: #665
    def test_a_selected_file_with_an_unclosed_rule_names_the_file_and_line_in_every_report(self):
        report = json.loads(self.select(BROKEN, 'broken.rules', 'json'))
        self.assertCountEqual(report['inspection_gaps'], [gap('broken.rules', 1), UNCHECKED])
        sarif = json.loads(self.select(BROKEN, 'broken.rules', 'sarif'))
        notes = [note['message']['text'] for note in sarif['runs'][0]['invocations'][0]['toolExecutionNotifications']]
        self.assertEqual(unbalanced(notes), [gap('broken.rules', 1)])
        markdown = gap_items(self.select(BROKEN, 'broken.rules', 'markdown'))
        self.assertEqual([text for text in markdown if 'unbalanced' in text], [item('broken.rules', 1, 'rules-1')])

    # Why: #665
    def test_a_selected_file_of_valid_multiline_rules_keeps_only_the_some_lines_item(self):
        report = json.loads(self.select(MULTILINE, 'team.rules', 'json'))
        self.assertEqual(report['inspection_gaps'], [RESTART])
        markdown = self.select(MULTILINE, 'team.rules', 'markdown')
        self.assertNotIn('unbalanced', markdown)
        self.assertIn('**Not checked: some lines in your rules file.**', markdown)

    # Why: #665
    def test_a_broken_file_found_beside_default_rules_is_named_once_and_goes_away_when_fixed(self):
        home = self.codex_home(FORBID, [('broken.rules', BROKEN)])
        report = json.loads(self.discover(home, 'json'))
        self.assertCountEqual(report['inspection_gaps'], [RESTART, OTHER, gap('broken.rules', 1)])
        markdown = gap_items(self.discover(home, 'markdown'))
        self.assertEqual([text for text in markdown if 'unbalanced' in text],
                         [item('broken.rules', 1, '$CODEX_HOME/rules/broken.rules')])
        (home / 'rules' / 'broken.rules').write_text(BROKEN.rstrip('\n') + ')\n')
        report = json.loads(self.discover(home, 'json'))
        self.assertCountEqual(report['inspection_gaps'], [RESTART, OTHER])

    # Why: #665
    def test_a_broken_default_rules_is_named_and_its_valid_neighbor_is_not(self):
        home = self.codex_home('\n# saved by Codex\n' + BROKEN, [('team.rules', FORBID)])
        report = json.loads(self.discover(home, 'json'))
        self.assertCountEqual(report['inspection_gaps'], [UNCHECKED, OTHER, gap('default.rules', 3)])
        markdown = gap_items(self.discover(home, 'markdown'))
        self.assertEqual([text for text in markdown if 'unbalanced' in text],
                         [item('default.rules', 3, '$CODEX_HOME/rules/default.rules')])

    # Why: #665
    def test_a_neighbor_with_a_name_that_cannot_be_shown_is_reported_without_its_name(self):
        home = self.codex_home(FORBID, [('.private-team.rules', 'x = 1\n' + BROKEN)])
        report = json.loads(self.discover(home, 'json'))
        self.assertCountEqual(report['inspection_gaps'], [RESTART, OTHER, WITHHELD.format(line=2)])
        out = self.discover(home, 'markdown')
        self.assertEqual([text for text in gap_items(out) if 'unbalanced' in text],
                         [withheld_item(2)])
        self.assertNotIn('private-team', out)

    # Why: #665
    def test_a_selected_file_with_a_name_that_cannot_be_shown_is_reported_without_its_name(self):
        report = self.select(BROKEN, '.acme-client.rules', 'json')
        self.assertCountEqual(json.loads(report)['inspection_gaps'], [WITHHELD.format(line=1), UNCHECKED])
        sarif = self.select(BROKEN, '.acme-client.rules', 'sarif')
        markdown = self.select(BROKEN, '.acme-client.rules', 'markdown')
        self.assertEqual([text for text in gap_items(markdown) if 'unbalanced' in text], [withheld_item(1, 'rules-1')])
        for out in (report, sarif, markdown):
            self.assertNotIn('acme', out)

    # Why: #665
    def test_two_broken_neighbors_are_each_named_with_their_own_line(self):
        home = self.codex_home(FORBID, [('broken.rules', BROKEN), ('second.rules', 'x = 1\n' + BROKEN)])
        report = json.loads(self.discover(home, 'json'))
        self.assertCountEqual(report['inspection_gaps'],
                              [RESTART, OTHER, gap('broken.rules', 1), gap('second.rules', 2)])
        markdown = gap_items(self.discover(home, 'markdown'))
        self.assertCountEqual([text for text in markdown if 'unbalanced' in text],
                              [item('broken.rules', 1, '$CODEX_HOME/rules/broken.rules'),
                               item('second.rules', 2, '$CODEX_HOME/rules/second.rules')])

    # Why: #665
    def test_neighbors_with_withheld_names_broken_on_the_same_line_are_counted_in_one_item(self):
        home = self.codex_home(FORBID, [('.alpha-client.rules', BROKEN), ('.beta-client.rules', BROKEN),
                                        ('.delta-client.rules', BROKEN),
                                        ('.gamma-client.rules', 'x = 1\n' + BROKEN)])
        out = self.discover(home, 'json')
        self.assertCountEqual(json.loads(out)['inspection_gaps'],
                              [RESTART, OTHER, WITHHELD_MANY.format(count=3, line=1), WITHHELD.format(line=2)])
        markdown = self.discover(home, 'markdown')
        self.assertCountEqual([text for text in gap_items(markdown) if 'unbalanced' in text],
                              [withheld_many_item(3, 1), withheld_item(2)])
        for text in (out, markdown):
            self.assertNotIn('client', text)

    # Why: #665
    def test_a_neighbor_outside_the_file_limits_is_not_checked(self):
        home = self.codex_home(FORBID)
        rules = home / 'rules'
        target = self.root / 'outside.rules'
        target.write_text(BROKEN)
        (rules / 'linked.rules').symlink_to(target)
        (rules / 'large.rules').write_text(BROKEN + '#' * (1024 * 1024))
        (rules / 'latin.rules').write_bytes(b'# caf\xe9\n' + BROKEN.encode())
        os.mkfifo(rules / 'pipe.rules')
        report = json.loads(self.discover(home, 'json'))
        self.assertCountEqual(report['inspection_gaps'], [RESTART, OTHER])

    # Why: #665
    def test_brackets_and_quotes_in_comments_and_strings_do_not_count(self):
        balanced = [
            MULTILINE,
            '# an open ( [ { and a quote " here\n' + FORBID,
            "# don't\n" + FORBID,
            'prefix_rule(pattern=["echo", ")]}"], decision="allow")\n',
            "prefix_rule(pattern=['echo', '(['], decision='allow')\n",
            'x = ["#"]\n',
            'x = "a\\")"\n',
            'x = """a ( "b"\n ) \' ]"""\n',
            "x = '''\n(\n'''\n",
            'x = r"\\"("\n',
            "x = r'\\\\'\n",
            'x = "a\\\nb("\n',
            '',
            '# only a comment\n',
        ]
        for text in balanced:
            with self.subTest(text=text):
                self.assertEqual(self.scan(text), [])

    # Why: #665
    def test_the_line_where_an_unbalanced_bracket_or_quote_starts_is_named(self):
        cases = [
            (BROKEN, 1),
            (FORBID + '\n' + 'prefix_rule(pattern=["ls"]\n', 3),
            ('prefix_rule(\n    pattern=["ls"],\n    decision="allow"\n' + FORBID, 1),
            (FORBID + ')\n', 2),
            ('prefix_rule(pattern=["ls"), decision="allow")\n', 1),
            ('prefix_rule(pattern=["ls], decision="allow")\n', 1),
            (FORBID + 'x = "abc\ndef"\n', 2),
            (FORBID + 'x = """abc\n' + FORBID, 2),
            ("x = '''abc\"\"\"\n", 1),
            ('x = "abc\\', 1),
            ('x = r"abc\\"\n', 1),
            ('x = [\n  "#",\n', 1),
            ('x = """doc\nline2\n"""\nprefix_rule(pattern=["ls"], decision="allow"\n', 4),
            ('x = """a\nb"""\n)\n', 3),
            ('prefix_rule(\n    pattern=["ls",\n', 1),
            ('prefix_rule(\n    pattern=["ls",\n    decision="allow")\n', 2),
        ]
        for text, line in cases:
            with self.subTest(text=text):
                self.assertEqual(self.scan(text), [gap('scan.rules', line)])

    # Why: #665
    def test_the_scope_says_other_rules_files_are_checked_only_for_balance(self):
        home = self.codex_home(FORBID)
        scope = json.loads(self.discover(home, 'json'))['scope']
        self.assertEqual(scope[0], 'Selected files are independent snapshots and are not merged. Other rules files '
                                   'in the Codex folder are checked only for unbalanced brackets and quotes; '
                                   'their rules are not read.')
