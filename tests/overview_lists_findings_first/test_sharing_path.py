import json
import re
from html import unescape

from stay_safe.report import render, render_all
from tests.overview_lists_findings_first.test_overview import QUIET
from tests.overview_lists_findings_first.test_web_approvals import settings
from tests.sharing_support import SCRIPT, SHARE, SHORT, SharingCase


class SharingPath(SharingCase):
    # Why: #1706
    def test_overlapping_paths_lead_once_and_withhold_arguments_in_each_format(self):
        report = self.scan(settings("WebFetch", SCRIPT, "Bash(git push private-target)"))
        for fmt in ("markdown", "plain", "html", "json", "sarif"):
            raw = render(report, fmt)
            self.assertNotIn("private-target", raw)
            if fmt == "html":
                raw = unescape(re.sub("<[^>]+>", "", raw))
            if fmt == "json":
                rows = json.loads(raw)["risks"]
                raw = str(rows[0])
            if fmt == "sarif":
                rows = json.loads(raw)["runs"][0]["results"]
                raw = rows[0]["message"]["text"]
            if fmt in ("json", "sarif"):
                self.assertEqual(sum(SHARE in str(row) for row in rows), 1)
                self.assertNotRegex(str(rows[1:]), r"settings-1:permissions.allow.[123]\b")
            else:
                first, _, rest = raw.partition("Claude Code finding 2")
                self.assertIn(SHARE, first)
                self.assertNotRegex(rest.split("Configuration")[0], r"Rule .*settings-1:permissions.allow.[123]\b")
            for phrase in (SHARE, SHORT, "your settings allow", "required reviews", "WebFetch", SCRIPT,
                           "git push", "outside auto mode", "could still push", "project information"):
                self.assertIn(phrase, raw)
        self.assertIn(SHARE, render_all([(self.report(QUIET), {}), (report, {})]).split("# Codex configuration")[0])
