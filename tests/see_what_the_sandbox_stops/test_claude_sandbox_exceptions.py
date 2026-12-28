import json
from unittest.mock import patch

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, run_home, section, without_rule_links

EXCLUDED = "sandbox.excludedCommands"
WRITES = "sandbox.filesystem.allowWrite"
DIRECTORIES = "permissions.additionalDirectories"
SOCKETS = "sandbox.network.allowUnixSockets"
COMMAND_RULE = "sandbox_excluded_commands"
WRITE_RULE = "sandbox_broad_writes"
RULES = (COMMAND_RULE, WRITE_RULE)
OUTSIDE = "sandbox contains fields outside reader coverage; their values were withheld."


def settings(*, excluded=(), writes=(), directories=(), **options):
    return {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False, "autoAllowBashIfSandboxed": False,
                        "failIfUnavailable": True, "excludedCommands": list(excluded),
                        "filesystem": {"allowWrite": list(writes)}, **options},
            "permissions": {"defaultMode": "default", "additionalDirectories": list(directories)}}


def exceptions(report):
    return [risk for risk in report["risks"] if risk["rule"] in RULES]


class ClaudeSandboxExceptions(ConfigCase):
    def selected(self, *data):
        with patch("pathlib.Path.home", return_value=self.root / "personal-home"):
            return inspect([self.config(json.dumps(item), f"settings-{i}.json") for i, item in enumerate(data)])

    # Why: #730, #1345
    def test_excluded_patterns_warn_once_even_with_retry_off_and_empty_list_clears_it(self):
        report = self.selected(settings(excluded=["docker *", "other *"]))
        self.assertEqual(len(exceptions(report)), 1)
        risk, = exceptions(report)
        self.assertEqual(risk["rule"], COMMAND_RULE)
        self.assertEqual(risk["entry"], f"settings-1:{EXCLUDED}")
        self.assertIn("run unsandboxed", risk["title"])
        self.assertIn("normal permission rules", risk["explanation"])
        self.assertIn(EXCLUDED, risk["advice"])
        self.assertEqual(exceptions(self.selected(settings())), [])

    # Why: #730, #1345
    def test_root_home_and_home_ancestors_warn_from_either_write_list(self):
        home = self.root / "personal-home"
        for field, argument in ((WRITES, "writes"), (DIRECTORIES, "directories")):
            for broad in ("~", "~/", "/", str(home), str(home.parent)):
                with self.subTest(field=field, broad=broad):
                    risks = exceptions(self.selected(settings(**{argument: [broad]})))
                    self.assertEqual(len(risks), 1)
                    risk, = risks
                    self.assertEqual(risk["rule"], WRITE_RULE)
                    self.assertEqual(risk["entry"], f"settings-1:{field}")
                    self.assertIn("home directory", risk["title"])
                    self.assertIn(field, risk["advice"])

    # Why: #1593
    def test_broad_write_advice_separates_external_sandbox_config_from_unsandboxed_sessions(self):
        advice = ("When you run Claude Code in an external sandbox, keep its `~/.claude.json` separate "
                  "from the copy used by unsandboxed sessions.")
        report = self.selected(settings(writes=["~"]))
        risk, = exceptions(report)
        self.assertEqual(risk["rule"], WRITE_RULE)
        self.assertIn(advice, risk["advice"])
        self.assertIn(advice, render(report, "markdown"))
        excluded = self.selected(settings(excluded=["docker *"]))
        command, = exceptions(excluded)
        self.assertEqual(command["rule"], COMMAND_RULE)
        self.assertNotIn(advice, command["advice"])
        self.assertNotIn(advice, render(excluded, "markdown"))
        for path in ("~/.claude.json", "~/project"):
            with self.subTest(path=path):
                narrow = self.selected(settings(writes=[path]))
                self.assertEqual(exceptions(narrow), [])
                self.assertNotIn(advice, render(narrow, "markdown"))

    # Why: #730
    def test_selected_allow_write_accepts_the_sandbox_absolute_path_prefix(self):
        home = self.root / "personal-home"
        home.mkdir()
        path = str(home) if home.drive else f"/{home}"
        for listing in (settings(writes=[path]), settings(writes=[str(home)])):
            config = self.config(json.dumps(listing), "settings.json")
            run = run_home(home, "--agent", "claude", "--config", str(config), "--format", "markdown",
                           USERPROFILE=str(home))
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertIn(f"Rule `{WRITE_RULE}`", without_rule_links(run.stdout))
            self.assertIn(f"- Sandbox: on, with exceptions in `{WRITES}`", run.stdout)
            self.assertNotIn("personal-home", run.stdout)
        if not home.drive:
            self.assertEqual(exceptions(self.selected(settings(directories=[path]))), [])
            parent = self.selected(settings(writes=[f"/{home.parent}"]))
            self.assertEqual([risk["rule"] for risk in exceptions(parent)], [WRITE_RULE])
            narrow = self.selected(settings(writes=[f"/{home / 'build'}"]))
            self.assertEqual(exceptions(narrow), [])

    # Why: #730
    def test_a_filesystem_root_still_warns_when_it_differs_from_the_home_root(self):
        root = "//server/share/" if self.root.drive else "//"
        report = self.selected(settings(directories=[root]))
        self.assertEqual([risk["rule"] for risk in exceptions(report)], [WRITE_RULE])

    # Why: #730
    def test_narrow_paths_and_uninterpreted_patterns_do_not_give_a_broad_write_warning(self):
        home = self.root / "personal-home"
        for path in (str(home / "build"), str(home.with_name("personal")), "/tmp/build", "~/.cache",
                     "relative", str(home.parent / "*"), str(home / "..")):
            for argument in ("writes", "directories"):
                with self.subTest(path=path, argument=argument):
                    self.assertEqual(exceptions(self.selected(settings(**{argument: [path]}))), [])

    # Why: #730
    def test_selected_files_have_separate_warnings_and_name_all_exceptions_in_setup(self):
        example = {"sandbox": {"enabled": True, "excludedCommands": ["docker *"],
                               "filesystem": {"allowWrite": ["~"]}}}
        baseline = self.selected({"sandbox": {"enabled": True}})
        report = self.selected(example)
        self.assertEqual(len(report["risks"]), len(baseline["risks"]) + 2)
        self.assertEqual([risk["rule"] for risk in report["risks"] if risk["rule"] not in RULES],
                         [risk["rule"] for risk in baseline["risks"]])
        both = settings(excluded=["docker *"], writes=["~"], directories=["~/"],
                        network={"allowUnixSockets": ["agent.sock"]})
        report = self.selected(both, settings(writes=["/"]), settings(directories=["~"]))
        writes = [risk for risk in exceptions(report) if risk["rule"] == WRITE_RULE]
        self.assertEqual([risk["entry"] for risk in writes],
                         [f"settings-1:{WRITES}", f"settings-2:{WRITES}", f"settings-3:{DIRECTORIES}"])
        self.assertIn(WRITES, writes[0]["advice"])
        self.assertIn(DIRECTORIES, writes[0]["advice"])
        self.assertNotIn(DIRECTORIES, writes[1]["advice"])
        self.assertNotIn(WRITES, writes[2]["advice"])
        self.assertEqual([risk["entry"] for risk in exceptions(report) if risk["rule"] == COMMAND_RULE],
                         [f"settings-1:{EXCLUDED}"])
        setup = section(render(report, "markdown"), "Claude Code setup")
        first, second, third = [line for line in setup.splitlines() if line.startswith("- Sandbox: on")]
        for field in (EXCLUDED, WRITES, DIRECTORIES, SOCKETS):
            self.assertIn(f"`{field}`", first)
        self.assertNotIn(EXCLUDED, second + third)
        self.assertIn(f"`{WRITES}`", second)
        self.assertIn(f"`{DIRECTORIES}`", third)

    # Why: #730
    def test_off_or_unknown_sandbox_gives_no_warnings_and_keeps_the_inspection_gap(self):
        for enabled in (False, None, "yes"):
            with self.subTest(enabled=enabled):
                data = settings(excluded=["docker *"], writes=["~"], directories=["~/"], enabled=enabled)
                if enabled is None:
                    del data["sandbox"]["enabled"]
                report = self.selected(data)
                self.assertEqual(exceptions(report), [])
                self.assertNotIn("with exceptions in", section(render(report, "markdown"), "Claude Code setup"))
                self.assertIn(f"settings-1: {OUTSIDE}", report["inspection_gaps"])

    # Why: #730
    def test_malformed_lists_are_named_under_not_checked(self):
        for malformed in ("wrong-shape", None, ["~", 1]):
            with self.subTest(malformed=malformed):
                data = settings(excluded=["docker *"], writes=["~"], directories=["~"])
                data["sandbox"]["excludedCommands"] = malformed
                data["sandbox"]["filesystem"]["allowWrite"] = malformed
                data["permissions"]["additionalDirectories"] = malformed
                report = self.selected(data)
                self.assertEqual(exceptions(report), [])
                gaps = section(render(report, "markdown"), "Claude Code not checked")
                for field in (EXCLUDED, WRITES, DIRECTORIES):
                    self.assertIn(f"`{field}`", gaps)
                self.assertNotIn("wrong-shape", gaps)

    # Why: #730
    def test_discovery_reports_one_warning_of_each_kind_from_combined_files(self):
        home, project = self.root / "home", self.root / "project"
        for folder in (home, project):
            (folder / ".claude").mkdir(parents=True)
        user = settings(excluded=["first private pattern"], writes=[str(home.parent)])
        shared = {"sandbox": {"excludedCommands": ["second private pattern"],
                              "network": {"allowUnixSockets": ["agent.sock"]}},
                  "permissions": {"additionalDirectories": ["~/"]}}
        for folder, data in ((home, user), (project, shared)):
            (folder / ".claude" / "settings.json").write_text(json.dumps(data), encoding="utf-8")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=project, USERPROFILE=str(home))
        self.assertEqual(run.returncode, 2, run.stderr)
        report = json.loads(run.stdout)
        self.assertCountEqual([risk["rule"] for risk in exceptions(report)], RULES)
        write, = [risk for risk in exceptions(report) if risk["rule"] == WRITE_RULE]
        self.assertIn(WRITES, write["advice"])
        self.assertIn(DIRECTORIES, write["advice"])
        setup = section(render(report, "markdown"), "Claude Code setup")
        line, = [line for line in setup.splitlines() if line.startswith("- Sandbox: on")]
        for field in (EXCLUDED, WRITES, DIRECTORIES, SOCKETS):
            self.assertIn(f"`{field}`", line)
