import json

from tests.managed_settings import KEY, MCP_FILE, MODE_RULE, ManagedSettingsCase


class ManagedPolicyLinkTests(ManagedSettingsCase):
    # Why: #978
    def test_file_links_keep_the_gap_and_warn_only_when_the_text_does_not_stay_inside(self):
        inside = self.system / "private-link-target-inside"
        outside = self.root / "private-link-target-outside"
        for target in (inside, outside):
            target.write_text(json.dumps({KEY: True}), encoding="utf-8")
        drop_in = self.drop_ins / "10-linked.json"
        mcp = self.system / MCP_FILE

        for path, target, warned in (
            (self.managed, inside.name, False),
            (self.managed, self.system_path(inside), False),
            (self.managed, outside, True),
            (drop_in, "../" + inside.name, False),
            (drop_in, "../../" + outside.name, True),
            (drop_in, "another-folder/../" + inside.name, True),
            (mcp, inside.name, False),
            (mcp, outside, True),
        ):
            path.symlink_to(target)
            public_path = self.system_path(path)
            for fmt in ("json", "markdown"):
                with self.subTest(path=path.name, target=target, format=fmt):
                    run = self.scan(fmt, access="inventory")
                    self.assertEqual(run.returncode, 2, run.stderr)
                    self.assertIn("1 thing not checked", run.stderr)
                    self.assertNotIn(KEY, run.stdout)
                    if fmt == "json":
                        report = json.loads(run.stdout)
                        gap, = report["inspection_gaps"]
                        warnings = [risk["explanation"] for risk in report["risks"] if risk["rule"] == MODE_RULE]
                        finding = " ".join(warnings)
                    else:
                        gap = run.stdout.partition("## Claude Code not checked")[2]
                        finding = run.stdout.partition("## Claude Code findings")[2].partition("## Claude Code not checked")[0]
                    self.assertIn(public_path, gap)
                    self.assertIn("symbolic link", gap)
                    self.assertEqual(MODE_RULE in run.stdout, warned)
                    if warned:
                        self.assertIn(public_path, finding)
                        self.assertIn("symbolic link", finding)
            path.unlink()
