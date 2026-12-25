import json
import sys
from unittest import skipUnless
from unittest.mock import patch

from tests.codex_requirements import LISTS, SOURCE, RequirementsCase
from tests.support import finding_items


@skipUnless(sys.platform in ("darwin", "linux"), "Unix system requirements discovery")
class CodexSystemPolicyAccessTests(RequirementsCase):
    # Why: #1363
    def test_requirements_file_and_folder_warnings_name_the_path_and_cause(self):
        self.requirements.write_text(LISTS, encoding="utf-8")
        rule = "writable_managed_settings"
        folder = SOURCE.rsplit("/", 1)[0]
        for mode, owners, cause in (
            (0o775, (0, 0), None),
            (0o755, (12345, 0), "owned by an account other than root"),
            (0o775, (0, 12345), "group-write bit"),
            (0o777, (0, 0), "other-write bit"),
        ):
            for fixture, label, kind in ((self.requirements, SOURCE, "file"), (self.system, folder, "folder")):
                self.requirements.chmod(0o644)
                self.system.chmod(0o755)
                fixture.chmod(mode)
                ownership = {fixture: owners}
                with self.subTest(path=label, cause=cause):
                    advice = f"The {kind} should be owned by root and writable only by administrators."
                    for fmt in ("json", "markdown"):
                        with self.subTest(format=fmt):
                            output = self.scan(fmt, "--agent", "codex", ownership=ownership)
                            if fmt == "json":
                                warnings = [f"{risk['title']} {risk['explanation']} {risk['advice']}"
                                            for risk in self.findings_for_rule(json.loads(output), rule)]
                            else:
                                warnings = [item for item in finding_items(output) if rule in item]
                            if cause is None:
                                self.assertEqual(warnings, [])
                            else:
                                self.assertEqual(len(warnings), 1, warnings)
                                for text in (f"`{label}`", cause, "Ask your administrator", advice):
                                    self.assertIn(text, warnings[0])

        with patch("stay_safe.cli.read_system_requirements",
                   side_effect=AssertionError("selected config inspected system requirements")):
            for fmt in ("json", "markdown"):
                with self.subTest(format=fmt, selected_config=True):
                    self.assertNotIn(rule, self.scan(fmt, "--agent", "codex", "--config", str(self.settings)))
