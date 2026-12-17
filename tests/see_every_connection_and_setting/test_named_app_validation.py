from stay_safe.report import inspect
from tests.support import ConfigCase


class NamedAppValidationTests(ConfigCase):
    # Why: #184
    def test_app_and_tool_accept_each_codex_approval_mode(self):
        top = 'approval_policy="on-request"\nsandbox_mode="read-only"\n[apps.cal]\n'
        for field in ("default_tools_approval_mode", "tools.delete.approval_mode"):
            for mode in ("auto", "prompt", "writes", "approve"):
                with self.subTest(field=field, mode=mode):
                    report = inspect([self.config(top + f'{field}="{mode}"\n')])
                    self.assertEqual(report["inspection_gaps"], [])
                    parent = "apps.cal" if field == "default_tools_approval_mode" else "apps.cal.tools.delete"
                    entry = next(row for row in report["catalog"] if row["name"] == parent)
                    self.assertIn(f"tool approval: {mode}", entry["observations"])

