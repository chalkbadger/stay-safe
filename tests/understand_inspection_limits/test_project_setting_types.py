import json
import re

from stay_safe.claude_report import inspect
from tests.claude_load_support import LoadCase

SCHEMA = ("https://github.com/SchemaStore/schemastore/blob/5e3e9063eb6dc7aec2bbe2cbbf851533610af7b7/"
          "src/schemas/json/claude-code-settings.json")
REFERENCE = "https://code.claude.com/docs/en/settings-reference"
SAMPLES = (
    ("fictional", """$schema advisorModel agent apiKeyHelper askUserQuestionTimeout autoMemoryDirectory
           autoUpdatesChannel awsAuthRefresh awsCredentialExport browserExternalPageTools
           claudeMd defaultShell diffTool disableAutoMode disableDeepLinkRegistration
           editorMode effortLevel forceLoginGatewayUrl forceLoginMethod gcpAuthRefresh
           language minimumVersion model otelHeadersHelper outputStyle parentSettingsBehavior
           plansDirectory pluginTrustMessage prUrlTemplate preferredNotifChannel
           processWrapper requiredMaximumVersion requiredMinimumVersion teammateMode theme tui
           viewMode workflowSizeGuideline"""),
    (False, """agentPushNotifEnabled allowAllClaudeAiMcps allowManagedHooksOnly allowManagedMcpServersOnly
           allowManagedPermissionRulesOnly alwaysThinkingEnabled autoCompactEnabled
           autoConnectIde autoInstallIdeExtension autoMemoryEnabled autoScrollEnabled
           awaySummaryEnabled axScreenReader channelsEnabled disableAgentView disableAllHooks
           disableArtifact disableBrowserExternalNavigation disableBundledSkills
           disableClaudeAiConnectors disableMobileSimulatorTools disableRemoteControl
           disableSideloadFlags disableSkillShellExecution disableWorkflows
           emojiCompletionEnabled enableAllProjectMcpServers enableArtifact
           enforceAvailableModels externalEditorContext fastMode fastModePerSessionOptIn
           fileCheckpointingEnabled forceRemoteSettingsRefresh includeCoAuthoredBy
           includeGitInstructions inputNeededNotifEnabled permissionExplainerEnabled
           prefersReducedMotion remoteControlAtStartup requireCoworkFullVmSandbox
           respectGitignore respondToBashCommands showClearContextOnPlanAccept
           showThinkingSummaries showTurnDuration skipDangerousModePermissionPrompt
           skipWebFetchPreflight spinnerTipsEnabled syntaxHighlightingDisabled
           terminalProgressBarEnabled useAutoModeDuringPlan verbose voiceEnabled
           wheelScrollAccelerationEnabled workflowKeywordTriggerEnabled
           wslInheritsWindowsSettings"""),
    ([], """allowedChannelPlugins allowedHttpHookUrls allowedMcpServers availableModels
           blockedMarketplaces claudeMdExcludes companyAnnouncements deniedMcpServers
           disabledMcpjsonServers enabledMcpjsonServers fallbackModel footerLinksRegexes
           httpHookAllowedEnvVars managedMcpServers pluginSuggestionMarketplaces
           skippedMarketplaces skippedPlugins sshConfigs sshHostAllowlist
           strictKnownMarketplaces"""),
    (1, """cleanupPeriodDays skillListingMaxDescChars"""),
    ({}, """attribution autoMode enabledPlugins env extraKnownMarketplaces fileSuggestion hooks
           modelOverrides permissions pluginConfigs policyHelper sandbox skillOverrides
           spinnerTipsOverride spinnerVerbs statusLine subagentStatusLine vimInsertModeRemaps
           voice worktree"""),
    (0.5, """feedbackSurveyRate skillListingBudgetFraction"""),
    ("fictional", "forceLoginOrgUUID teammateDefaultModel"),
    ([], "forceLoginOrgUUID strictPluginOnlyCustomization"),
    (False, "strictPluginOnlyCustomization attribution"),
    ({}, "managedMcpServers"),
    (None, "teammateDefaultModel"),
    (1.5, "skillListingMaxDescChars cleanupPeriodDays"),
    (1, "feedbackSurveyRate skillListingBudgetFraction"),
)
APPROVE = {"allow": ["Bash(npm install *)"]}
DENY = {"deny": ["Bash"]}
MODE = {"defaultMode": "dontAsk"}
UNKNOWN = "We couldn't determine who decides."
SKIP = "Claude Code may skip .claude/settings.json"


class ProjectTypes(LoadCase):
    def project_report(self, data):
        self.shared.write_text(json.dumps(data), encoding="utf-8")
        return inspect([self.shared], discovered=True, scopes=["project"],
                       discovered_files={"settings-1": ".claude/settings.json"})

    # Why: #1965
    def test_schema_fields_name_the_correction_only_for_wrong_basic_types(self):
        for value, fields in SAMPLES:
            for field in fields.split():
                with self.subTest(field=field, value=value):
                    report = self.project_report({field: value})
                    self.assertFalse(report["_load_warning"], (field, SCHEMA, REFERENCE))
                    wrong = True if type(value) in (float, int) else 42
                    report = self.project_report({field: wrong})
                    warning = " ".join(report["_load_warning"])
                    self.assertIn(SKIP, warning, (field, SCHEMA))
                    self.assertIn(f"Fix or remove `{field}`, then rescan.", warning)
        with self.subTest(allowed_values_out_of_scope=True):
            self.assertFalse(self.project_report({"attribution": True})["_load_warning"])
        for data in ({"Model": 42, "fictional": None}, {"model": None}, {"fastMode": 1}):
            with self.subTest(data=data):
                self.assertEqual(bool(self.project_report(data)["_load_warning"]), "Model" not in data)

    # Why: #1965
    def test_remote_setting_correction_uses_the_single_boolean_gap(self):
        self.user.write_text('{"permissions":{"defaultMode":"default"}}', encoding="utf-8")
        for field in ("disableRemoteControl", "disableClaudeAiConnectors", "remoteControlAtStartup"):
            with self.subTest(field=field):
                self.shared.write_text(json.dumps({field: "yes"}), encoding="utf-8")
                correction = f"Fix or remove `{field}`, then rescan."
                opening = " ".join(self.scan().split())
                self.assertTrue(opening.startswith(SKIP))
                self.assertIn(correction, opening)
                report = json.loads(self.scan("--format", "json"))
                gap = f"settings-2: `{field}` should be true or false. stay-safe skipped it."
                self.assertEqual(report["inspection_gaps"], [gap])
                self.assertIn(correction, report["gap_notes"][gap])

    # Why: #1965
    def test_model_correction_in_the_opening_and_exports_until_repaired(self):
        self.user.write_text('{"permissions":{"defaultMode":"default"}}', encoding="utf-8")
        self.shared.write_text('{"model":"fictional"}', encoding="utf-8")
        intact = self.scan(status=0)
        self.assertNotIn(SKIP, intact)
        self.shared.write_text('{"model":42}', encoding="utf-8")
        for args in ((), ("--full",), ("--save",), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            with self.subTest(args=args):
                raw = self.scan(*args)
                text = " ".join(raw.split()).replace("`", "")
                self.assertIn(SKIP, text)
                self.assertIn("Fix or remove model, then rescan.", text)
                if not args:
                    self.assertTrue(text.startswith(SKIP))
                    self.assert_screen(raw)
        self.shared.write_text('{"model":"fictional"}', encoding="utf-8")
        self.assertEqual(self.scan(status=0), intact)

    def assert_screen(self, raw):
        self.assertLessEqual(len(raw.splitlines()), 24)
        self.assertLessEqual(max(map(len, raw.splitlines())), 80)

    # Why: #1965
    def test_combined_corrections_preserve_the_headline_risk_rows_and_overflow(self):
        self.user.write_text(json.dumps({"permissions": {"defaultMode": "auto", **APPROVE}}), encoding="utf-8")
        self.shared.write_text('{"model":42}', encoding="utf-8")
        local = self.shared.with_name("settings.local.json")
        for private in (False, True):
            with self.subTest(private=private):
                if private:
                    local.write_text('{"wheelScrollAccelerationEnabled":1,"permissions":{"defaultMode":"auto"}}', encoding="utf-8")
                    self.assertNotIn("wheelScrollAccelerationEnabled", self.scan(combined=True))
                raw = self.scan(*(["--include-private"] if private else []), combined=True)
                self.assert_screen(raw)
                text = " ".join(raw.split())
                self.assertIn(SKIP, text)
                self.assertLess(text.index(SKIP), text.index("1. Codex"))
                self.assertIn("Fix or remove `model`" + (" in .claude/settings.json" if private else "") + ", then rescan.", text)
                self.assertEqual("wheelScrollAccelerationEnabled" in text, private)
                if private:
                    self.assertIn("Fix or remove `wheelScrollAccelerationEnabled` in .claude/settings.local.json, then rescan.", text)
                self.assertIn("Your agent can do 10 risky things without asking you:", raw)
                reason = "Claude Code starts in auto mode by default" if private else "auto mode can approve it"
                self.assertEqual(re.findall(r"^\d+\. .*", "\n".join(" ".join(row.split()) for row in raw.splitlines()), re.M), [
                    "1. Codex: Run any command anywhere on your computer no prompts or sandbox",
                    f"2. Claude: Share code {reason}",
                    f"3. Claude: Delete files {reason}"])
                unchecked = 6 if private else 3
                self.assertIn(f"7 more like these. 1 other finding. Not checked: {unchecked}.", raw.splitlines())
                ordinary_reads = "Ordinary project reads with no matching rule: Already approved."
                self.assertNotIn(ordinary_reads, raw)
                full = self.scan(*(["--include-private"] if private else []), "--full", combined=True)
                self.assertIn(f"- {ordinary_reads}", full.splitlines())

    # Why: #1965
    def test_dontask_keeps_loaded_rules_and_reopens_answers_that_depend_on_the_project(self):
        for user, project, loaded, affected in (
            (APPROVE, DENY, "Blocked.", UNKNOWN),
            ({}, APPROVE, "Already approved.", UNKNOWN),
            ({**APPROVE, **DENY}, {}, "Blocked.", "Blocked."),
        ):
            self.user.write_text(json.dumps({"permissions": {**MODE, **user}}), encoding="utf-8")
            for model, expected in (("fictional", loaded), (42, affected), ("fictional", loaded)):
                with self.subTest(user=user, project=project, model=model):
                    self.shared.write_text(json.dumps({"model": model, "permissions": project}), encoding="utf-8")
                    report = json.loads(self.scan("--format", "json", status=2 if model == 42 else 0))
                    source = "settings-1" if user else "settings-2"
                    self.assert_finding(report, "saved_approval", source + ":permissions.allow.1", decision=expected)

    # Why: #1965
    def test_user_managed_and_selected_files_keep_their_own_answers(self):
        for path, rules in ((self.user, APPROVE), (self.shared, {**APPROVE, **DENY})):
            path.write_text(json.dumps({"model": 42, "permissions": {**MODE, **rules}}), encoding="utf-8")
        for scope in ("user", "managed"):
            self.assertFalse(inspect([self.user], discovered=True, scopes=[scope])["_load_warning"])
        raw = self.scan("--config", str(self.user), "--config", str(self.shared), "--format", "json", status=0)
        self.assertNotIn("Claude Code may skip", raw)
        for index, decision in enumerate(("Already approved.", "Blocked."), 1):
            self.assert_finding(json.loads(raw), "saved_approval", f"settings-{index}:permissions.allow.1", decision=decision)
