import json
import subprocess
import sys

from tests.support import ConfigCase, HARD_WORDS, NEAR_PROGRAMS, PROGRAMS, ROOT


class ShareableRulesTests(ConfigCase):
    def test_invalid_json_escape_does_not_disclose_private_source(self):
        path = self.config(r'prefix_rule(pattern=["curl", "private\qvalue"], decision="allow")', 'warning.rules')
        gap = 'rules-1: Rules contain lines that are not inspected.'
        try:
            json.loads(r'["curl", "private\qvalue"]')
        except ValueError as error:
            raw_error = str(error)  # Python's own message, e.g. "Invalid \escape: line 1 column 19 (char 18)"
        for fmt in ['markdown', 'json']:
            with self.subTest(format=fmt):
                run = subprocess.run([sys.executable, '-B', '-m', 'stay_safe', '--rules', str(path), '--format', fmt],
                                     cwd=ROOT, capture_output=True, text=True, timeout=10)
                self.assertEqual((run.returncode, run.stderr), (2, ''))
                if fmt == 'json':
                    report = json.loads(run.stdout)
                    self.assertEqual((report['catalog'], report['risks'], report['inspection_gaps']), ([], [], [gap]))
                else:
                    self.assertEqual(run.stdout.split('## Inspection gaps\n\n', 1)[1], f'- {gap}\n')
                for leaked in ('private', raw_error.split(':')[0], str(path)):
                    self.assertNotIn(leaked, run.stdout)

    def test_no_saved_approval_word_other_than_a_listed_first_word_appears_in_either_format(self):
        # Codex writes each approved word into the rules file as given (openai/codex@a54329e,
        # codex-rs/execpolicy/src/amend.rs L65-L81), so any word may be private (stay-safe issue #60).
        private = [
            ['deploy', 'Hunter2Secret', 'acct12345'],                 # ordinary-looking password and account ID
            ['vaultlogin', '123e4567-e89b-12d3-a456-426614174000'],   # UUID-like string
            ['notifybot', 'xoxb-20481-93710-QWxPz7KkLm'],              # credential format stay-safe does not recognise
            ['backupctl'],                                           # one-word approval
            ['git', 'Hunter2Secret'],                                # listed first word, private second word
        ] + [['curl', word] for word in HARD_WORDS]
        # Listed names after the first word and first words near a listed name (stay-safe issue #89).
        near = [['deploy', 'git'], ['deploy', 'rm', 'curl']] + [[word, 'status'] for word in NEAR_PROGRAMS]
        approvals = private + near
        # The same approvals with every word except a listed first word replaced by a placeholder.
        placeholders = [[word if i == 0 and word in PROGRAMS else f'w{n}x{i}' for i, word in enumerate(words)]
                        for n, words in enumerate(approvals)]
        ids = [f'rules-1:prefix_rule.{line}' for line in range(1, len(approvals) + 1)]
        (self.root / 'placeholders').mkdir()
        paths = [self.config(''.join(f'prefix_rule(pattern={json.dumps(words)}, decision="allow")\n'
                                     for words in rows), name)
                 for rows, name in [(approvals, 'private-source.rules'),
                                    (placeholders, 'placeholders/private-source.rules')]]
        for fmt in ['markdown', 'json']:
            with self.subTest(format=fmt):
                runs = [subprocess.run([sys.executable, '-B', '-m', 'stay_safe', '--rules', str(path), '--format', fmt],
                                       cwd=ROOT, capture_output=True, text=True, timeout=10) for path in paths]
                run = runs[0]
                self.assertEqual(run.stderr, '')
                for entry in ids:
                    self.assertIn(entry, run.stdout)
                if fmt == 'json':
                    report = json.loads(run.stdout)
                    self.assertEqual([(e['id'], e['kind']) for e in report['catalog']],
                                     [(entry, 'saved approval') for entry in ids])
                    self.assertEqual([(r['rule'], r['entry']) for r in report['risks']],
                                     [('saved_approval', entry) for entry in ids])
                for word in [word for words in private for word in words if word and word not in PROGRAMS]:
                    self.assertNotIn(word, run.stdout)
                    self.assertNotIn(json.dumps(word)[1:-1], run.stdout)
                self.assertNotIn(str(paths[0]), run.stdout)
                self.assertEqual(run.stdout, runs[1].stdout)
