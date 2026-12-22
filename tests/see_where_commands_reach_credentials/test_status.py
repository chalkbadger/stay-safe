import json

from stay_safe.report import inspect, render
from tests.support import closing_line, ConfigCase, copy_checkout, run_checkout, section
from tests.split_parts_support import COMPLETE


class StatusTests(ConfigCase):
    # Why: #129
    def test_gateway_and_otel_helpers_name_unchecked_commands(self):
        quiet = COMPLETE + 'shell_environment_policy={inherit="none"}\nfeatures.apps=false\nnotify=["kept-program"]\n'
        generic = "config-1: Configuration contains fields outside reader coverage; their values were withheld."
        gateway = "Model-provider setting gateway_oauth.credential_export is for a credential command. Stay-safe did not check its value."
        otel = "otel.headers_helper is for a command that supplies telemetry headers. Stay-safe did not check its value."
        cases = (
            ("gateway_oauth.credential_export", "credential_export", "[model_providers.corp.gateway_oauth]\n", gateway),
            ("otel.headers_helper", "headers_helper", "[otel]\n", otel),
        )
        values = (None, '""', '"private-helper"', '{}', '{command="private-helper", args=["private-arg"]}')
        for label, key, table, message in cases:
            for selected in (False, True):
                for value in values:
                    with self.subTest(setting=label, selected=selected, value=value):
                        text = quiet
                        if label.startswith("gateway") and selected:
                            text += 'model_provider="corp"\n'
                        text += table
                        if label.startswith("otel") and selected:
                            text += 'exporter={otlp-http={endpoint="https://example.com/v1/logs", protocol="json"}}\n'
                        if value is not None:
                            text += f'{key}={value}\n'
                        path = self.config(text)
                        report = inspect([path])
                        expected = [generic] if selected or label.startswith("otel") else []
                        if value is not None:
                            expected.append("config-1: " + message)
                        self.assertCountEqual(report["inspection_gaps"], expected)
                        self.assertEqual([(r["rule"], r["entry"]) for r in report["risks"]],
                                         [("configured_program", "config-1:notify"),
                                          ("legacy_sandbox_credential_reads", "config-1:sandbox_mode")])
                        human = render(report, "markdown")
                        unchecked = section(human, "Not checked") if expected else ""
                        self.assertEqual(unchecked.count("**Not checked:"), len(expected))
                        if value is not None:
                            plain = ("**Not checked: a model provider's `gateway_oauth.credential_export`.** This setting "
                                     "is for a credential command. Stay-safe did not check its value.\n\n"
                                     "*What to do:* Find `gateway_oauth.credential_export` under "
                                     "`[model_providers.<name>]` and review its value. If it specifies a command, check that you trust it."
                                     if label.startswith("gateway") else
                                     "**Not checked: `otel.headers_helper`.** This setting is for a command that supplies "
                                     "telemetry headers. Stay-safe did not check its value.\n\n"
                                     "*What to do:* Review `otel.headers_helper`. If it specifies a command, check that you trust it.")
                            self.assertIn(plain + "\n\n*File `config-1`*", unchecked)
                        for output in (human, json.dumps(report)):
                            for private in ("private-helper", "private-arg", "kept-program"):
                                self.assertNotIn(private, output)

        both = ('[model_providers.corp.gateway_oauth.credential_export]\n'
                'command="private-helper"\nargs=["private-arg"]\n'
                '[otel]\nheaders_helper="private-helper private-arg"\n')
        other_fields = "some settings in your config file"
        cli_cases = (
            (both, [generic, "config-1: " + gateway, "config-1: " + otel],
             [other_fields, "a model provider's `gateway_oauth.credential_export`", "`otel.headers_helper`"]),
            ('[model_providers.corp]\ngateway_oauth=false\n', ["config-1: gateway_oauth must be a table."],
             ["your `gateway_oauth` settings"]),
            ('otel="private-helper"\n', [generic], [other_fields]),
            ('otel=["private-arg"]\n', [generic], [other_fields]),
        )
        checkout = copy_checkout(self.root / "checkout")
        for settings, gaps, labels in cli_cases:
            with self.subTest(settings=settings):
                path = str(self.config(quiet + settings))
                human = run_checkout(checkout, "--config", path, "--format", "markdown", cwd=self.root)
                machine = run_checkout(checkout, "--config", path, "--format", "json", cwd=self.root)
                self.assertCountEqual(json.loads(machine.stdout)["inspection_gaps"], gaps)
                unchecked = section(human.stdout, "Not checked")
                self.assertEqual(unchecked.count("**Not checked:"), len(labels))
                for label in labels:
                    self.assertIn(f"**Not checked: {label}.**", unchecked)
                for run in (human, machine):
                    self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                    for private in ("private-helper", "private-arg", "kept-program"):
                        self.assertNotIn(private, run.stdout + run.stderr)

    # Why: #118
    def test_aws_credentials_name_each_unchecked_command(self):
        checkout = copy_checkout(self.root / "checkout")
        quiet = COMPLETE + 'shell_environment_policy={inherit="none"}\nfeatures.apps=false\n'
        keys = ("credential_export", "auth_refresh")
        generic = "config-1: Configuration contains fields outside reader coverage; their values were withheld."
        for selected in (False, True):
            for settings, inline in (((), None), (keys[:1], None), (keys[1:], None), (keys, None),
                                     (keys, "{}"), (keys[:1], '"private-arg"'), (keys[1:], '"private-arg"')):
                with self.subTest(selected=selected, settings=settings, inline=inline):
                    text = quiet + ('model_provider="amazon-bedrock"\n' if selected else "")
                    text += '[model_providers.amazon-bedrock.aws]\nregion="us-west-2"\n'
                    for key in settings:
                        if inline is None:
                            text += f'[model_providers.amazon-bedrock.aws.{key}]\ncommand="private-{key}"\nargs=["private-arg"]\n'
                        else:
                            text += f'{key}={inline}\n'
                    path = str(self.config(text))
                    human = run_checkout(checkout, "--config", path, cwd=self.root)
                    machine = run_checkout(checkout, "--config", path, "--format", "json", cwd=self.root)
                    expected = [generic] if selected else []
                    for key in settings:
                        label = f"aws.{key}"
                        expected.append(f"config-1: Model-provider setting {label} is for a credential command. Stay-safe did not check its value.")
                        self.assertIn(f"**Not checked: a model provider's `{label}`.** This setting is for a credential command. "
                                      "Stay-safe did not check its value.\n\n"
                                      f"*What to do:* Find `{label}` under `[model_providers.<name>]` and review its value. "
                                      "If it specifies a command, check that you trust it.\n\n*File `config-1`*",
                                      section(human.stdout, "Not checked"))
                    report = json.loads(machine.stdout)
                    self.assertCountEqual(report["inspection_gaps"], expected)
                    self.assertEqual([risk["rule"] for risk in report["risks"]], ["legacy_sandbox_credential_reads"])
                    self.assertEqual(section(human.stdout, "Not checked").count("**Not checked:"), len(expected))
                    for run in (human, machine):
                        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)) if expected else (0, ""))
                        for private in ("private-arg", "private-auth_refresh", "private-credential_export"):
                            self.assertNotIn(private, run.stdout)
        auth = self.config(quiet + '[model_providers.corp.auth]\ncommand="private-export"\n')
        control = run_checkout(checkout, "--config", str(auth), cwd=self.root)
        self.assertEqual(control.returncode, 2)
        self.assertIn("a model provider's sign-in command", section(control.stdout, "Not checked"))

        malformed = self.config(quiet + '[model_providers.corp]\naws=false\n', "bad.toml")
        other = self.config(quiet + '[model_providers.first.aws.credential_export]\n'
                            '[model_providers.second.aws.auth_refresh]\n')
        args = ("--config", str(malformed), "--config", str(other))
        report = run_checkout(checkout, *args, "--format", "json", cwd=self.root)
        self.assertEqual(report.returncode, 2)
        self.assertCountEqual(json.loads(report.stdout)["inspection_gaps"], [
            "config-1: aws must be a table.",
            "config-2: Model-provider setting aws.auth_refresh is for a credential command. Stay-safe did not check its value.",
            "config-2: Model-provider setting aws.credential_export is for a credential command. Stay-safe did not check its value."])
        output = section(run_checkout(checkout, *args, cwd=self.root).stdout, "Not checked")
        self.assertIn("**Not checked: your `aws` settings.**", output)
