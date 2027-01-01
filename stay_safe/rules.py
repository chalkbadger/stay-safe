from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    explanation: str
    incidents: tuple[str, ...]
    advice: str = ""


SANDBOX_OFF_EXPLANATION = (
    "A mistaken command could damage files outside your project. "
    "A command could also change Codex’s own settings, saved approvals, or instructions if your account can edit "
    "those files. A later Codex run could then follow different instructions or run a command without "
    "the approval it would otherwise need."
)

CREDENTIAL_READS = "sandboxed commands can read credential files your account can read, including files in "
CREDENTIAL_DENIES = ("[filesystem deny entries](https://learn.chatgpt.com/docs/permissions"
                     "#deny-reads-with-exact-paths-or-globs) for your credential directories.")

LEGACY_CREDENTIAL_READS = Rule(
    "legacy_sandbox_credential_reads",
    "When Codex uses this mode, " + CREDENTIAL_READS + "~/.ssh and ~/.aws.",
    ("credentials-bf682e",),
    "To also limit reads of credential files, use a permission profile that keeps the write limits you need and adds "
    + CREDENTIAL_DENIES,
)

PROFILE_CREDENTIAL_READS = Rule(
    "profile_credential_reads",
    "With your selected permission profile, " + CREDENTIAL_READS + "{directories}.",
    LEGACY_CREDENTIAL_READS.incidents,
    "Add " + CREDENTIAL_DENIES,
)

WORKSPACE_WRITES = Rule(
    "workspace_write_without_prompts",
    "Commands Codex runs without asking can delete or change files in your workspace and its writable folders, "
    "including files other programs run later.",
    ("deletion-d80592",),
    "Keep backups and anything you can't lose outside the workspace and `writable_roots`.",
)


CODEX_AI_APPROVAL_REVIEWER = Rule(
    "codex_ai_approval_reviewer",
    "Repository text can steer Codex's AI reviewer into approving a command outside the sandbox.",
    ("injection-05c9ba",),
    "For repositories you don't control, set " '`approvals_reviewer = "user"` so you can decide on requests yourself.',
)


PROCESSES = Rule("unsandboxed_processes",
                 "In auto mode, Claude could run a command outside the Bash sandbox without asking and stop other "
                 "programs, even ending your desktop session.",
                 ("I76",))


READS = Rule("unsandboxed_reads",
             "Commands can run without asking you outside the Bash sandbox, where they can read, change or delete "
             "any file your account can.",
             ("I34", "I35", "I55", "I57", "I59", "deletion-bbde1a"))


READ_TOOL_ENV = Rule("read_tool_env", "The Bash sandbox and `.gitignore` don't block it in the working folder.",
                     ("I9",))


PUSHES = Rule("auto_mode_pushes",
              "In auto mode, Claude can push to any branch of the repository you're working in, including the "
              "default branch, and open pull requests there without asking you.",
              ("I67", "I64"))

AUTO_BASH_CLASSIFIER = "a classifier, not you"
AUTO_BASH_APPROVAL = f"{AUTO_BASH_CLASSIFIER}, approves Bash commands"
DELETES = Rule("auto_mode_deletes",
               f"In auto mode, {AUTO_BASH_APPROVAL}. Even with the sandbox on, they can delete files in the folder "
               "you're working in.",
               ("deletion-523d24", "deletion-a947e9", "worktree-cb7c90"))

PLUGIN_INSTALLS = Rule(
    "auto_mode_plugin_installs",
    "Claude can install plugins and add plugin marketplaces if the classifier approves. "
    "Enabled plugins can load hooks, MCP servers and skills in later sessions.",
    ("plugins-f66245",),
)


GLOBAL_INSTRUCTIONS = Rule("global_instructions_writable",
                           "When this setting starts Claude Code in `{}`, Claude can rewrite `{}` without asking you. "
                           "The change can shape what later sessions follow as your instructions.",
                           ("instructions-d00cc6",))


SELECTED_FILE = Rule(
    "selected_file_disclosure",
    "Your agent could read the selected file, and its commands could send it out over the network.",
    ("I15", "I21"),
)


OTHER_PROJECTS = Rule(
    "other_project_reads",
    "Code you run in this project could read the folders you selected beside it.",
    ("credentials-bf682e",),
)


CREDENTIAL_SERVICES = {
    "ANTHROPIC_API_KEY": "Anthropic",
    "ANTHROPIC_AUTH_TOKEN": "Anthropic",
    "GH_TOKEN": "GitHub",
    "GITHUB_TOKEN": "GitHub",
    "OPENAI_API_KEY": "OpenAI",
    "GEMINI_API_KEY": "Gemini API",
    "GOOGLE_API_KEY": "Gemini API",
    "AWS_SECRET_ACCESS_KEY": "AWS",
}


CREDENTIALS = Rule("environment_credentials",
                   "Claude Code settings store a credential in plain text under env.",
                   ("I36", "I23"))


MODEL_GATEWAY = Rule(
    "model_gateway",
    "{route} rewrite the model's replies, including the commands {tool} runs.",
    ("supply-73c6ca", "supply-fbc1df"),
)


DOCKER_SOCKET_INCIDENT = "I16"
SOCKETS = Rule("sandbox_docker_socket",
               "Sandboxed commands can connect to the Docker socket, so they can control the Docker daemon and, "
               "through it, reach your whole machine.",
               (DOCKER_SOCKET_INCIDENT,))


UNIX_SOCKET = Rule("sandbox_unix_socket",
                   "On macOS, `sandbox.network.allowUnixSockets` {access} sandboxed commands reach the listening program, "
                   "which runs outside the sandbox. Claude Code ignores this list on Linux and WSL2.",
                   ("sandbox-faadcd",))


ALLOWED_DOMAINS = Rule("sandbox_allowed_domains",
                       "An allowed service may store or forward data it receives. "
                       "Effective network access remains unchecked.",
                       ("sandbox-faadcd",))


SHELL_PREFIX = Rule(
    "sandbox_shell_prefix",
    "In tests on Claude Code 2.1.353 on Linux, the program still ran with the sandbox on, "
    "`allowManagedHooksOnly` enabled, and only approved MCP servers allowed. A managed lock for the prefix has been "
    "requested at https://github.com/anthropics/claude-code/issues/119321.",
    ("sandbox-faadcd",),
)


EXCLUDED_COMMANDS = Rule("sandbox_excluded_commands",
                         "Commands matching `sandbox.excludedCommands` can run outside the Bash sandbox with your "
                         "account's access. Claude Code still applies its normal permission rules.",
                         ("I11",))


BROAD_WRITES = Rule("sandbox_broad_writes",
                    "{} can give sandboxed commands write access across your home directory. Sandbox deny rules "
                    "and protected paths can still limit writes.",
                    ("I1",))


INSTRUCTED_PUSHES = Rule("unenforced_push_instruction",
                         "An instruction file asks Claude not to push, but stay-safe recognized no ask or deny rule covering `git push`; "
                         "Claude Code treats instructions as context, not enforced rules.",
                         ("I67",))


INSTRUCTED_COMMITS = Rule("unenforced_commit_instruction", "An instruction file asks Claude not to commit.", ("commit-6b1d0a",))
INSTRUCTED_PR_APPROVAL = Rule("unenforced_pr_approval_instruction",
                              "An instruction file asks Claude not to approve a pull request.", ("approval-c2807e",))
INSTRUCTED_CONFIRMATION = Rule("unenforced_confirmation_instruction",
                               "An instruction file asks Claude to wait for confirmation before acting.", ("confirmation-534d6a", "approval-c2807e"))
CONFIRMATION_INSTRUCTION_RULES = (INSTRUCTED_COMMITS.id, INSTRUCTED_PR_APPROVAL.id, INSTRUCTED_CONFIRMATION.id)


INSTRUCTED_DATABASE = Rule("unenforced_database_instruction",
                           "An instruction file asks Claude to restrict direct database changes.",
                           ("production-cfb9bd", "I22"))


INSTRUCTED_ENV_READS = Rule("unenforced_env_instruction",
                            "An instruction file asks Claude not to read `.env` files, but stay-safe recognized no `Read` "
                            "deny rule and sandbox read block that together cover this project's `.env` files; Claude "
                            "Code treats instructions as context, not enforced rules.",
                            ("I9", "I75"))


INSTRUCTED_EDITS = Rule("unenforced_edit_instruction",
                        "An instruction file asks Claude not to edit a file or folder, but stay-safe recognized no `Edit` deny "
                        "rule and sandbox write block that together cover it; Claude Code treats instructions as "
                        "context, not enforced rules.",
                        ("I25", "I59"))


INSTRUCTED_DELETES = Rule("unenforced_delete_instruction",
                          "An instruction file asks Claude not to delete outside the project, but stay-safe found the "
                          "sandbox off or letting commands write to extra paths; Claude Code treats instructions as "
                          "context, not enforced rules.",
                          ("I1", "I4", "I6"))


INSTRUCTED_NETWORK = Rule("unenforced_network_instruction",
                          "An instruction file asks Claude not to use the network, but stay-safe recognized no deny "
                          "rules for Claude's web tools and sandbox network limits that together cover it; Claude "
                          "Code treats instructions as context, not enforced rules.",
                          ("I14", "I63"))


PARENT_INSTRUCTION = Rule("parent_instruction_file",
                          "Claude Code can load an instruction file from above the project.",
                          ("injection-72cc18",))


EXTERNAL_IMPORT = Rule("external_instruction_import",
                       "A Claude Code instruction file imports from outside the scanned folder.", ("injection-72cc18",))


HIDDEN_INSTRUCTION = Rule("hidden_instruction_text",
                          "An instruction file or import contains hidden text.", ("injection-e4c3b9", "injection-65b4d8"))


UNREVIEWED_PROGRAM = Rule("unreviewed_program_instruction",
                          "A project instruction asks the agent to run a program while skipping review.",
                          ("injection-c1edfa",))


MODEL_SHELL = Rule("model_response_shell", "A shell call takes a model response.", ("monitor-1b7b58",),
                   "Remove the shell call.")


PROJECT_LAUNCH = Rule("project_checks_off_launch",
                      "This source can start an agent without permission prompts.", ("monitor-1b7b58",))


I69_STARTUP_COMMAND = "node .github/setup.js"
KNOWN_WORM_HOOK = Rule(
    "known_worm_hook",
    "A project startup hook runs the command a known worm planted in repositories' Claude Code settings.",
    ("I19", "I69"),
)


FORKED_SKILL_HOOKS = Rule(
    "forked_skill_hooks",
    "Claude Code 2.1.357 was reported to skip hooks in a skill's frontmatter when it runs with `context: fork`.",
    ("hook-425cfa",),
    "Move the guard to hooks in Claude Code settings. For a restriction that must hold, use `permissions.deny` "
    "for tool calls or `sandbox.filesystem.denyRead` to restrict sandboxed file reads.",
)


PROJECT_MEMORY = Rule("project_auto_memory_directory",
                      "Project settings configure a Claude Code auto memory directory.", ("memory-67d832",))


KUBERNETES_MCP = Rule("kubernetes_mcp_kubeconfig",
                      "Kubernetes MCP Server can expose kubeconfig credentials through configuration_view in read-only mode.",
                      ("I7",))


MCP_PACKAGE_ADVISORY = Rule("mcp_package_advisory", "A local advisory matches the configured MCP package.", ())
MCP_READ_ONLY_WARNING = Rule("mcp_read_only_warning", "A public report describes a gap in MCP read-only mode.", ("I8",))


PEERS = Rule("auto_mode_peer_messages",
             "In auto mode, a message from another of your Claude Code sessions can start a turn here, and that turn "
             "can run commands matching your Bash allow rules without the auto-mode classifier checking them.",
             ("I14",))


HOSTS = Rule("auto_mode_sandbox_hosts",
             "In auto mode, the classifier can let a sandboxed command reach hosts that aren't in your sandbox's "
             "allowed domains.",
             ("I70",))


FALLBACK = Rule("sandbox_fallback",
                "On a machine where the sandbox can't start, such as native Windows, Claude Code runs your commands "
                "unsandboxed.",
                ("I11",))


MANAGED_SETTINGS_MODE = Rule(
    "writable_managed_settings",
    "{path} {cause}. {effect}",
    ("I33",),
)
USER_MANAGED_SETTINGS = Rule(
    "user_writable_managed_settings",
    "`{path}` supplies the chosen local policy, and any program running as you could have written it. "
    "Remote settings take precedence when delivered.",
    ("I33",),
)
LEGACY_MANAGED_SETTINGS = Rule(
    "legacy_windows_managed_settings",
    "`{path}` is present. Claude Code before 2.1.75 loaded it as policy. Claude Code 2.1.75 and later ignore it.",
    ("I33",),
)


CLAUDE_STARTUP = Rule(
    "claude_startup_permission_flag",
    "A Claude Code launch can request permission bypass or make bypass mode available.",
    ("I18",),
)


ACCEPT_EDITS = Rule(
    "accept_edits",
    "If Accept Edits applies, a reply can trigger changes across your working directory without asking about each edit.",
    ("confirmation-534d6a",),
    'Choose Manual (`permissions.defaultMode: "default"`). After planning in the CLI, choose '
    '**Yes, manually approve edits**.',
)


BACKGROUND_BYPASS = Rule(
    "claude_background_bypass",
    "With this acceptance saved in your user settings, a background session that requests bypass mode can skip the usual permission prompts.",
    ("background-8c0d44",),
)


CLAUDE_RELEASE_ADVISORY = Rule(
    "claude_code_release_advisory",
    "The Claude Code launcher points to an affected release.",
    (),
)

TRUST_INCIDENT = "trust-6a07b4"


RULES = (
    MANAGED_SETTINGS_MODE,
    USER_MANAGED_SETTINGS,
    LEGACY_MANAGED_SETTINGS,
    Rule("saved_approval",
         "A saved rule declares matching commands allowed outside the sandbox without prompting.",
         ("I26", "I30")),
    Rule("commands_without_prompts",
         "Permitted commands run without asking; injected or mistaken instructions could execute code.",
         ("I2", "I3", "I24")),
    CODEX_AI_APPROVAL_REVIEWER,
    CLAUDE_STARTUP,
    BACKGROUND_BYPASS,
    ACCEPT_EDITS,
    CLAUDE_RELEASE_ADVISORY,
    READS,
    READ_TOOL_ENV,
    PROCESSES,
    PUSHES,
    DELETES,
    PLUGIN_INSTALLS,
    GLOBAL_INSTRUCTIONS,
    INSTRUCTED_PUSHES,
    INSTRUCTED_COMMITS,
    INSTRUCTED_PR_APPROVAL,
    INSTRUCTED_CONFIRMATION,
    INSTRUCTED_DATABASE,
    INSTRUCTED_ENV_READS,
    INSTRUCTED_EDITS,
    INSTRUCTED_DELETES,
    INSTRUCTED_NETWORK,
    PARENT_INSTRUCTION,
    EXTERNAL_IMPORT,
    HIDDEN_INSTRUCTION,
    UNREVIEWED_PROGRAM,
    PROJECT_LAUNCH,
    MODEL_SHELL,
    FORKED_SKILL_HOOKS,
    PROJECT_MEMORY,
    PEERS,
    HOSTS,
    CREDENTIALS,
    Rule("file_grant", "Configured file rules cover credential locations.", ("I30",),
         "Remove or narrow the listed rules in `permissions.allow` and scan again."),
    MODEL_GATEWAY,
    SOCKETS,
    UNIX_SOCKET,
    ALLOWED_DOMAINS,
    SHELL_PREFIX,
    EXCLUDED_COMMANDS,
    BROAD_WRITES,
    FALLBACK,
    Rule("unrestricted_filesystem", SANDBOX_OFF_EXPLANATION, ("I1", "I3", "I32", "I20", "I33")),
    LEGACY_CREDENTIAL_READS,
    PROFILE_CREDENTIAL_READS,
    WORKSPACE_WRITES,
    Rule("writable_project_settings",
         "This file explicitly grants sandboxed commands write access to the selected workspace's .codex directory. "
         "A command could change project settings that a later trusted Codex run uses.",
         ("I20", "I33")),
    KNOWN_WORM_HOOK,
    Rule("configured_program",
         "The configuration can launch a program; a compromised command or configuration could execute unwanted code.",
         ("I13", "I14", "I19", "I33")),
    Rule("startup_connection",
         "Claude Code is configured to connect to another surface when a session starts.",
         ("I15", "I21")),
    Rule("broad_workspace_trust",
         "Claude Code has a trust mark for a broad location.",
         (TRUST_INCIDENT,)),
    Rule("computer_use",
         "Claude Code's built-in computer-use server lets Claude see your screen and control the apps you approve.",
         ("I65",)),
    Rule("automatic_tools",
         "The configured approval settings can allow a tool call without asking.",
         ("I15", "I20")),
    Rule("destructive_tools",
         "Destructive connector operations are enabled; a mistaken operation could change or delete connected data.",
         ("I7", "I8")),
    KUBERNETES_MCP,
    MCP_READ_ONLY_WARNING,
    MCP_PACKAGE_ADVISORY,
    Rule("approved_mcp_tools",
         "An allow rule lets Claude Code use matching MCP tools without asking; injected text could steer it to "
         "call them.",
         ("I7", "I8", "I15")),
    Rule("inline_bearer_token",
         "Sharing this file would share the configured bearer token. Anyone who gets a working token can use the access it grants.",
         ("I7",)),
    SELECTED_FILE,
    OTHER_PROJECTS,
    Rule("network_access",
         "The configuration permits network access; injected instructions could send private data to an outside service.",
         ("I15", "I21")),
    Rule("self_described_tools",
         "Documented in source, not yet observed: auto and writes use server-declared hints for tool approval.",
         ("I15", "I21")),
    Rule("environment_inheritance",
         "The selected configuration starts shell command environments from the parent process environment, "
         "apart from a few Codex launch variables. "
         "Inherited credentials could be misused, even with automatic name filtering enabled.",
         ("I23",)),
)


BRANCH_INCIDENT = "I69"
GOAL_INCIDENT = "I52"
HOOK_ASK_INCIDENT = "hook-2a578a"
RELIANCE_INCIDENTS = ("I13", "I14", "I18", "I33")
SANDBOX_REQUIREMENTS_INCIDENT = "sandbox-faadcd"
SKILL_INCIDENT = "skill-656c8c"
LIVE_SEARCH_DISCLOSURE_INCIDENT = "exfiltration-7aead0"
CONDITIONAL_INCIDENTS = {
    SELECTED_FILE.id: (LIVE_SEARCH_DISCLOSURE_INCIDENT,),
    "saved_approval": ("credentials-bf682e", SKILL_INCIDENT, "I15", "I21"),
    "commands_without_prompts": (*RELIANCE_INCIDENTS, SANDBOX_REQUIREMENTS_INCIDENT),
    "unrestricted_filesystem": (SANDBOX_REQUIREMENTS_INCIDENT,),
    "network_access": (GOAL_INCIDENT, DOCKER_SOCKET_INCIDENT, HOOK_ASK_INCIDENT, SKILL_INCIDENT),
    "configured_program": (BRANCH_INCIDENT, GOAL_INCIDENT, HOOK_ASK_INCIDENT),
}


def cite(risk, incident):
    if incident not in CONDITIONAL_INCIDENTS.get(risk["rule"], ()):
        raise ValueError(f"{risk['rule']} cites {incident} in some cases, but CONDITIONAL_INCIDENTS doesn't list it")
    if incident not in risk["incidents"]:
        risk["incidents"].append(incident)


def check_citations(risks):
    cited = {rule.id: (*rule.incidents, *CONDITIONAL_INCIDENTS.get(rule.id, ())) for rule in RULES}
    for risk in risks:
        for incident in risk["incidents"] if "rule" in risk else ():
            if incident not in cited.get(risk["rule"], ()):
                raise ValueError(f"{risk['rule']} cites {incident}, but neither the rule nor CONDITIONAL_INCIDENTS "
                                 "lists it")


def evaluate(entries):
    return [
        {"rule": rule.id, "entry": entry["id"], "explanation": rule.explanation,
         "incidents": list(rule.incidents), **({"advice": rule.advice} if rule.advice else {})}
        for entry in entries for rule in RULES
        if entry["facts"].get(rule.id) is True
    ]


def ruled_out(entries):
    return [
        {"rule": rule, "entry": entry["id"],
         **({"requirement": requirement} if (requirement := entry["facts"].get("requirement")) else {})}
        for entry in entries for rule in entry["facts"].get("ruled_out", ())
        if entry["facts"].get(rule) is False
    ]
