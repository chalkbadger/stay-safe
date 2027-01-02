import re

from . import Claim, Rule


SOURCE = "stay_safe/claims/skills.py"


APPROVES_WHILE_IN_USE = Claim(
    what_we_claim="a skill approves it while in use",
    what_we_look_for="Rules under `allowed-tools` in a skill's `SKILL.md`, in the Claude Code home or in the project's "
                     "`.claude/skills`. Each rule gets the same action labels as a saved approval, from skill_actions in "
                     "claude_web.py. skill_path there finds a skill that completes a way to act through your account.",
    why_we_believe_it="Documented by Claude Code, linked under Skill frontmatter in harnesses/claude-code.md: a skill's "
                      "`allowed-tools` approve those tools while it is in use, and the approval clears when you send a "
                      "message after the turn that used the skill.",
    when_false_or_uncertain="False for a rule your ask or deny rules cover, and when managed settings allow only managed "
                            "rules (approvals_count). The report can still show a file approval when a deny for a parent "
                            "folder covers it. The duration is stated for the main conversation. `allowed-tools` in a form stay-safe can't read gives a Not checked item. Plugin "
                            "skills aren't checked, and a scan with `--config` leaves skills out.",
    tests=("overview_lists_findings_first/test_skill_sharing.py::test_one_skill_leads_once_with_turn_and_shareable_rules",
           "overview_lists_findings_first/test_skill_sharing.py::test_only_settings_can_supply_a_missing_step_and_blocks_win",
           "overview_lists_findings_first/test_skill_sharing.py::test_skill_approvals_keep_the_saved_actions_without_a_false_clear",
           "overview_lists_findings_first/test_skill_sharing.py::test_skill_edit_and_duration_follow_the_grant_once",
           "overview_lists_findings_first/test_skill_sharing.py::test_push_skill_keeps_settings_actions_and_adds_evidence_to_existing_path",
           "overview_lists_findings_first/test_skill_sharing.py::test_skill_edit_tracks_remaining_actions",
           "understand_inspection_limits/test_skill_grants.py::test_unknown_grant_or_unreadable_skill_prevents_a_clean_scan",
           "understand_inspection_limits/test_skill_grants.py::test_settings_and_skill_grants_agree_on_unchecked_rules"))


APPROVAL_DURATION = ("In the main conversation, skill approvals clear when you send a message "
                     "after the turn that uses the skill ends.")
APPROVAL_EDIT = "Narrow or remove `allowed-tools` in the skill file."
APPROVAL_CHECK = "Check `allowed-tools` in the skill file."


def approvals_count(managed_rules_only):
    return not managed_rules_only


def approved_by(location, approvals):
    return (f"Skill approval from `allowed-tools` in `{location}`. {APPROVAL_DURATION} "
            f"Approvals outside auto mode: {', '.join(approvals)}.")


def approved_actions(location, actions):
    pairs = [title + " (" + ", ".join(f"`{item}`" for item in items) + ")" for title, items in actions.items()]
    return ", ".join(pairs) + f" from `allowed-tools` in `{location}`."


def approval_note(details, duration_shown):
    note = "Skills can approve these actions during use: " + " ".join(details)
    return note if duration_shown else f"{note} {APPROVAL_DURATION} {APPROVAL_EDIT}"


def approval_first_screen_edit(location):
    edit = f"Narrow or remove allowed-tools in {location}."
    return edit if location and len(edit) <= 80 else "Narrow or remove allowed-tools in the skill files listed in --full."


RUNS_ON_LOAD = Claim(
    what_we_claim="{rule}: {location} may run unprompted when the skill loads. Remove or reword.",
    what_we_look_for="A command between backticks after an exclamation mark in a skill's text (LOAD_COMMAND), including "
                     "inside examples and code blocks, or in a fenced block opened with `!`. One of your Bash allow rules "
                     "covers it, or the same skill's `allowed-tools` do, which gives the OWN_LOAD warning.",
    why_we_believe_it="Claude Code's docs say these commands run when a skill loads, linked under Skill commands in "
                      "harnesses/claude-code.md, and never ask first: an approved command runs. Any other stops "
                      "the skill, or in auto mode is left for Claude to run under that mode's checks. A project skill's `allowed-tools` count even in a `-p` run in a folder you never trusted. "
                      "Incident skill-656c8c describes a quoted example that ran and wrote a "
                      "GitHub token to a file.",
    when_false_or_uncertain="False when an ask or deny rule covers the command, or `disableSkillShellExecution` is on "
                            "(load_commands_off). Managed-only rules ignore the skill's own approval. For that "
                            "approval, one matching part of a joined command is enough to warn, although every part needs "
                            "approval. Your own rules are compared only with a SIMPLE_COMMAND. Not checked: an Edit rule "
                            "that blocks a redirect, a hook that blocks the command, and a skill that selects "
                            "PowerShell, which can fall back to Bash. command_warning in claude_skills.py decides which "
                            "saved approvals count.",
    tests=("each_risk_shows_its_cause/test_skill_commands.py::test_a_skill_that_approves_its_own_load_command_warns_with_its_line",
           "each_risk_shows_its_cause/test_skill_commands.py::test_rules_and_switches_that_stop_a_load_command_clear_the_skills_own_warning",
           "each_risk_shows_its_cause/test_skill_commands.py::test_commands_in_a_fenced_load_block_count_like_inline_ones",
           "each_risk_shows_its_cause/test_skill_commands.py::test_quoted_command_names_the_skill_line_and_approval_once",
           "each_risk_shows_its_cause/test_skill_commands.py::test_examples_and_bash_patterns_in_a_personal_skill",
           "each_risk_shows_its_cause/test_skill_commands.py::test_attached_marker_stays_literal",
           "each_risk_shows_its_cause/test_skill_commands.py::test_two_commands_on_one_line_count_once_per_skill",
           "each_risk_shows_its_cause/test_skill_commands.py::test_redirect_compares_the_command_for_allow_ask_and_deny",
           "each_risk_shows_its_cause/test_skill_commands.py::test_competing_rules_and_selected_settings",
           "each_risk_shows_its_cause/test_skill_commands.py::test_skill_shell_switch_follows_settings_precedence",
           "each_risk_shows_its_cause/test_skill_commands.py::test_managed_rules_and_unchecked_local_settings",
           "overview_lists_findings_first/test_first_screen.py::test_approved_inline_skill_command_gets_one_private_row_even_on_a_mixed_screen",
           "each_risk_shows_its_cause/test_skill_commands.py::test_skill_shell_checks_bash_fallback_except_explicit_powershell"))


LOAD_COMMAND = re.compile(r"(?<!\S)!`([^`\r]+)`")
SIMPLE_COMMAND = re.compile(r"""[\w./+-][\w ./+:,@%='"\t-]*(?:>>?[ \t]*[\w./-]+)?""")
COMMAND_JOIN = re.compile(r"\|[|&]?|&&?|;|\$?\(|\)")
WRAPPER = re.compile(r"(?:(?:timeout(?: +-\S+)* +\S+|time|nice(?: +-n +\S+| +-\S+)?|nohup|stdbuf(?: +-\S+)+"
                     r"|command(?! +-v)|builtin|noglob|xargs(?= +[^ -])|[A-Za-z_][A-Za-z0-9_]*=\S*) +)+")
LOAD_FENCE = re.compile(r"[ \t]*```+![ \t]*")
OWN_LOAD = "{location} may run each time the skill loads, because the skill approves it. Remove the command or that approval."
LOAD_FIRST_SCREEN = "A skill has an approved command that may run on load. See --full."


def load_commands_off(switches):
    return next((switch for switch in switches if isinstance(switch, bool)), False)


def commands_on_load(body):
    fenced = False
    for number, line in enumerate(body.splitlines(), 1):
        if fenced and line.strip().startswith("```"):
            fenced = False
            continue
        if LOAD_FENCE.fullmatch(line):
            fenced = True
            continue
        found = [line] if fenced and not line.lstrip().startswith("#") else [match[1] for match in LOAD_COMMAND.finditer(line)]
        for command in filter(None, map(str.strip, found)):
            yield number, command


def approved_on_load(commands, allows, stops, covers):
    found = []
    for path, lines in commands:
        previous = None
        for line, command in lines:
            if not SIMPLE_COMMAND.fullmatch(command):
                continue
            command = command.partition(">")[0].rstrip()
            if line == previous or any(covers(pattern, command) for pattern in stops):
                continue
            allow = next((allow for allow in allows if covers(allow[0], command)), None)
            if allow:
                found.append((f"{path}:{line}", allow))
                previous = line
    return found


def approved_by_the_skill(path, lines, rules, stops, covers):
    found = {}
    for line, command in lines:
        parts = [WRAPPER.sub("", part.partition(">")[0].strip()) for part in COMMAND_JOIN.split(command)]
        matched = lambda patterns: any(covers(pattern, part) for pattern in patterns for part in parts)
        if matched(rules) and not matched(stops):
            found[f"`{path}:{line}`"] = None
    return list(found)


def more_lines(found):
    more = len(found) - 1
    return " 1 more line matches." if more == 1 else f" {more} more lines." if more else ""


def own_load_warning(found):
    return OWN_LOAD.format(location=found[0]) + more_lines(found)


def load_warning(found):
    location, (_, _, number, _) = found[0]
    extra = more_lines(found)
    return RUNS_ON_LOAD.what_we_claim.format(rule=f"Bash allow rule {number}", location=location) + extra


FORKED_SKILL_HOOKS = Rule(
    "forked_skill_hooks",
    "Claude Code 2.1.357 was reported to skip hooks in a skill's frontmatter when it runs with `context: fork`.",
    ("hook-425cfa",),
    "Move the guard to hooks in Claude Code settings. For a restriction that must hold, use `permissions.deny` "
    "for tool calls or `sandbox.filesystem.denyRead` to restrict sandboxed file reads.",
    SOURCE,
)
OWN_HOOKS_SKIPPED = Claim(
    what_we_claim="Claude Code may skip the hooks for the {skill}.",
    what_we_look_for="`context: fork` together with `hooks` in a skill's frontmatter.",
    why_we_believe_it="Reported by users, not by the maker: anthropics/claude-code#120102 on 2.1.357 and #40630 on 2.1.87. "
                      "Incident hook-425cfa describes a guard hook that never ran, so a protected file was read.",
    when_false_or_uncertain="False for a skill that runs inline or has no hooks. Other Claude Code versions are unconfirmed. "
                            "Frontmatter in a form stay-safe can't read gives a Not checked item.",
    tests=("see_what_my_hooks_can_do/test_claude_skill_hooks.py::test_forked_user_and_project_skills_with_hooks_get_guard_advice",
           "overview_lists_findings_first/test_first_screen.py::test_forked_skill_names_the_guard_that_may_be_skipped",
           "see_what_my_hooks_can_do/test_claude_skill_hooks.py::test_unsupported_and_unreadable_frontmatter_get_scoped_gaps"))


HOOKS_REPORT = "[Claude Code issue #120102](https://github.com/anthropics/claude-code/issues/120102)"
HOOKS_FIRST_SCREEN = "A skill's guard hook may not run"


def own_hooks_may_be_skipped(context, has_hooks):
    return context == "fork" and has_hooks


def hooks_finding(skill, explanation):
    return OWN_HOOKS_SKIPPED.what_we_claim.format(skill=skill), f"The {skill} configures its own hooks. {explanation}"
