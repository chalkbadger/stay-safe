import json
import os
import re
from unittest.mock import patch

from stay_safe.report import inspect
from tests.support import ConfigCase, ROOT


class PublishedMeaningTests(ConfigCase):
    def test_reader_matches_every_published_meaning_example(self):
        text = (ROOT / "harnesses/codex.md").read_text(encoding="utf-8")
        rows = {}
        for line in text.splitlines():
            if not line.startswith("| `"):
                continue
            setting, value, meaning, source, status = [part.strip() for part in line.strip("|").split("|")]
            key = (setting.strip("`"), value.strip("`"))
            self.assertNotIn(key, rows)
            self.assertIn(status, {"documented", "documented in source", "documented: retired", "documented: deprecated",
                                   "inferred", "confirmed by the maintainer", "disputed", "open"})
            self.assertRegex(text, rf"(?m)^{re.escape(source)}: https://(?:github.com/openai/codex/blob/[0-9a-f]{{40}}/|learn.chatgpt.com/docs/config-file/config-reference$)")
            match = re.search(r"(?:^| )Catalog: (.+)\. Rules: (.+)\. Gap: (yes|no)\.$", meaning)
            self.assertIsNotNone(match, key)
            catalog, rules, gap = match.groups()
            rows[key] = (None if catalog == "none" else re.findall(r"`([^`]+)`", catalog),
                         [] if rules == "none" else re.findall(r"`([^`]+)`", rules), gap == "yes")
        fixtures = json.loads((ROOT / "tests/see_every_connection_and_setting/meanings.json").read_text(encoding="utf-8"))
        keys = [(case["setting"], case["value"]) for case in fixtures]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(set(keys), set(rows), "Every meaning needs a fixture, and every fixture needs a meaning.")
        baseline = [('approval_policy="on-request"', ("approval_policy", "on-request")),
                    ('sandbox_mode="read-only"', ("sandbox_mode", "read-only")),
                    (None, ("shell_environment_policy", "omitted"))]
        control = inspect([self.config("\n".join(line for line, _ in baseline if line), "control.toml")])
        self.assertEqual(control["inspection_gaps"], [])
        for _, row in baseline:
            self.assertEqual([r["rule"] for r in control["risks"] if r["entry"] == "config-1:" + row[0]], rows[row][1])
        for case in fixtures:
            key = (case["setting"], case["value"])
            with self.subTest(setting=key[0], value=key[1]):
                workspace = self.root.resolve() if case.get("workspace") else None
                config = case["config"].replace("{workspace}", str(workspace)) if workspace else case["config"]
                rules = self.config(case["rules"], "default.rules") if "rules" in case else None
                with patch.dict(os.environ, {"CODEX_HOME": str(self.root.resolve() / "user-settings")}):
                    report = inspect([self.config(config)], rules_path=rules, workspace=workspace,
                                     check_header_credentials=case.get("check_header_credentials", False))
                gaps = case.get("gaps", [])
                rejected = any(gap.startswith("Codex cannot load this configuration") for gap in gaps)
                if rejected:
                    self.assertEqual(report["risks"], [])

                catalog = {e["name"]: e["observations"] for e in report["catalog"]}

                def assert_entry(name, row):
                    observations, rules, _ = rows[row]
                    self.assertEqual(catalog.get(name), observations, name)
                    self.assertEqual([r["rule"] for r in report["risks"] if r["entry"] == "config-1:" + name], rules, name)

                assert_entry(case["entry"], key)
                for line, row in baseline:
                    kept = (line in case["config"].splitlines() if line
                            else "shell_environment_policy" not in case["config"])
                    if kept and row[0] != case["entry"]:
                        if rejected:
                            self.assertEqual(catalog.get(row[0]), rows[row][0], row[0])
                        else:
                            assert_entry(row[0], row)
                self.assertEqual(bool(gaps), rows[key][2])
                self.assertEqual(report["inspection_gaps"],
                                 [text if text.startswith("rules-") else "config-1: " + text for text in gaps])
