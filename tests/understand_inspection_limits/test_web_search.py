import json

from stay_safe.report import inspect, markdown
from tests.support import ConfigCase, ReportRuns, section


class WebSearchTests(ConfigCase, ReportRuns):
    # Why: #321
    def test_full_access_explains_when_cached_search_can_go_live(self):
        path = self.config('approval_policy="on-request"\nsandbox_mode="danger-full-access"\nweb_search="cached"')
        args = ("--agent", "codex", "--config", str(path), "--format")
        run = self.run_cli(*args, "json")
        report = json.loads(run.stdout)
        self.assertEqual(run.returncode, 2)
        entry = next(e for e in report["catalog"] if e["name"] == "web_search")
        self.assertEqual(entry["observations"],
                         ["cached", "Codex can switch this preference to live search with full access"])
        self.assertEqual(report["inspection_gaps"], [
            "config-1: With cached web search and full access, the provider's external web access "
            "and the allowed search modes were not checked."])
        self.assertIn("unrestricted_filesystem", [r["rule"] for r in report["risks"]])

        human = self.run_cli(*args, "markdown")
        self.assertIn("Web search: `cached` (Codex can switch this preference to live search with full access)",
                      section(human.stdout, "Your setup"))
        gap = section(human.stdout, "Not checked")
        self.assertIn("Codex prefers live search over your cached setting if your model provider allows "
                      "external web access and your search-mode requirements allow live search.", gap)
        self.assertIn('web_search = "disabled"', gap)
        self.assertIn('sandbox_mode = "read-only"', gap)

    # Why: #321
    def test_other_search_and_sandbox_modes_keep_the_configured_preference(self):
        for sandbox, mode in (("workspace-write", "cached"), ("read-only", "cached"),
                              ("danger-full-access", "disabled"), ("danger-full-access", "indexed"),
                              ("danger-full-access", "live")):
            with self.subTest(sandbox=sandbox, mode=mode):
                path = self.config(f'sandbox_mode="{sandbox}"\nweb_search="{mode}"')
                report = inspect([path])
                self.assertEqual(report["inspection_gaps"], [
                    "config-1: approval_policy is absent; the reader does not infer its effective value."])
                self.assertIn(f"- Web search: `{mode}`", section(markdown(report), "Your setup").splitlines())

    # Why: #321
    def test_cached_search_and_full_access_in_separate_files_stay_independent(self):
        cached = self.config('approval_policy="on-request"\nweb_search="cached"', "cached.toml")
        full = self.config('approval_policy="on-request"\nsandbox_mode="danger-full-access"', "full.toml")
        for paths, source in (([cached, full], "config-1"), ([full, cached], "config-2")):
            with self.subTest(source=source):
                report = inspect(paths)
                self.assertEqual(report["inspection_gaps"], [
                    f"{source}: sandbox_mode is absent; the reader does not infer its effective value."])
                self.assertIn("- Web search: `cached`", section(markdown(report), "Your setup").splitlines())
