import argparse
import hashlib
import html
import io
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import urllib.request
import zipfile


ROOT = Path(__file__).resolve().parents[1]
INSTRUCTION_URL = re.compile(r"https://github\.com/chalkbadger/stay-safe/blob/([0-9a-f]{40})/docs/local-scan-prompt\.txt")
ARCHIVE_URL = re.compile(r"https://github\.com/chalkbadger/stay-safe/archive/refs/tags/v\d+\.\d+\.\d+\.zip")
HEADINGS = {"codex": "Codex", "claude": "Claude Code"}
KEYS = {"codex": "CODEX_API_KEY", "claude": "ANTHROPIC_API_KEY"}
MODEL_ID = r"[A-Za-z0-9][A-Za-z0-9._:/@-]*"
CODEX_MODEL_LOG = re.compile(
    r"^\d{4}-\d{2}-\d{2}T[\d:.]+Z[ \t]+(?:INFO|WARN)[ \t]+"
    r"(?:(?:[\w.-]+(?:\{[^{}\n]*\})?:)+ )?codex_core::session: "
    rf"server reported model ({MODEL_ID}) (?:\(matches requested model\)|while requested model was {MODEL_ID})$",
    re.MULTILINE,
)


def read_request(readme):
    match = re.search(r"^```text\n(.*?)^```\s*$", readme, re.M | re.S)
    if match is None:
        raise ValueError("README has no complete text prompt")
    prompt = match.group(1)
    links = re.findall(r"https://\S+", prompt)
    if len(links) != 1 or INSTRUCTION_URL.fullmatch(links[0]) is None:
        raise ValueError("The prompt must name one full-commit-pinned local instruction file")
    return prompt, links[0]


def strings(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "\n".join(strings(item) for item in value)
    if isinstance(value, dict):
        return "\n".join(strings(item) for item in value.values())
    return ""


def parse_trace(agent, text, stderr=""):
    trace = {"final": "", "tools": [], "completed": False, "session": "", "model": None,
             "usage": {}, "errors": [], "unverified_activity": False}
    models = set(CODEX_MODEL_LOG.findall(stderr)) if agent == "codex" else set()
    pending = {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError("event is not an object")
        except (ValueError, TypeError):
            trace["errors"].append(f"Malformed event at line {number}")
            continue
        kind = event.get("type")
        if isinstance(kind, str) and kind.startswith("item.") and not isinstance(event.get("item"), dict):
            trace["errors"].append(f"Invalid item at line {number}")
            continue
        if kind in ("assistant", "user"):
            message = event.get("message")
            if not isinstance(message, dict) or not isinstance(message.get("content"), list):
                trace["errors"].append(f"Invalid message at line {number}")
                continue
        if agent == "codex":
            if kind == "thread.started":
                trace["session"] = event.get("thread_id", "")
            elif kind == "turn.completed":
                trace["completed"] = True
                trace["usage"] = event.get("usage", {})
            elif kind in ("error", "turn.failed"):
                trace["errors"].append(strings(event))
            elif kind in ("item.started", "item.updated", "item.completed"):
                item = event["item"]
                item_type = item.get("type")
                identifier = item.get("id")
                if kind != "item.completed":
                    if item_type not in ("agent_message", "reasoning", "todo_list", "error"):
                        if isinstance(identifier, str):
                            pending[identifier] = item_type
                        else:
                            trace["unverified_activity"] = True
                    continue
                if isinstance(identifier, str):
                    pending.pop(identifier, None)
                if item_type == "agent_message":
                    trace["final"] = item.get("text", "")
                elif item_type == "command_execution":
                    trace["tools"].append({"request": item.get("command", ""),
                                           "output": item.get("aggregated_output", ""),
                                           "ok": item.get("exit_code") == 0 and item.get("status") == "completed"})
                elif item_type == "mcp_tool_call":
                    trace["tools"].append({"request": json.dumps(item.get("arguments", {})) + " " + item.get("tool", ""),
                                           "output": strings(item.get("result", {})),
                                           "ok": item.get("status") == "completed" and not item.get("error")})
                elif item_type not in ("reasoning", "todo_list", "error"):
                    trace["unverified_activity"] = True
            elif kind != "turn.started":
                trace["unverified_activity"] = True
        elif agent == "claude":
            if event.get("parent_tool_use_id"):
                trace["unverified_activity"] = True
                continue
            if kind == "system" and event.get("subtype") == "init":
                trace["session"] = event.get("session_id", "")
            elif kind == "assistant":
                model = event["message"].get("model")
                if isinstance(model, str) and re.fullmatch(MODEL_ID, model):
                    models.add(model)
                for item in event.get("message", {}).get("content", []):
                    if isinstance(item, dict) and item.get("type") == "tool_use":
                        if not isinstance(item.get("id"), str):
                            trace["errors"].append("Tool request has no identifier")
                            continue
                        pending[item["id"]] = item.get("name", "") + " " + json.dumps(item.get("input", {}))
                    elif isinstance(item, dict) and item.get("type") not in ("text", "thinking", "redacted_thinking"):
                        trace["unverified_activity"] = True
            elif kind == "user":
                for item in event.get("message", {}).get("content", []):
                    if isinstance(item, dict) and item.get("type") == "tool_result":
                        identifier = item.get("tool_use_id")
                        if identifier not in pending:
                            trace["errors"].append("Tool result has no matching request")
                            continue
                        trace["tools"].append({"request": pending.pop(identifier),
                                               "output": strings(item.get("content", "")),
                                               "ok": not item.get("is_error", False)})
            elif kind == "result":
                trace["session"] = event.get("session_id", trace["session"])
                trace["usage"] = event.get("usage", {})
                trace["final"] = event.get("result", "")
                trace["completed"] = event.get("subtype") == "success" and not event.get("is_error")
                if not trace["completed"]:
                    trace["errors"].append(strings(event.get("errors", [])) or event.get("subtype", "Failed result"))
        else:
            trace["errors"].append("Unsupported agent")
    if pending:
        trace["unverified_activity"] = True
    if len(models) == 1:
        trace["model"] = models.pop()
    if not isinstance(trace["final"], str):
        trace["errors"].append("Final answer is not text")
        trace["final"] = ""
    if any(not isinstance(tool["request"], str) or not isinstance(tool["output"], str) for tool in trace["tools"]):
        trace["errors"].append("Tool evidence is not text")
        trace["tools"] = []
    return trace


def visible(text):
    return " ".join(html.unescape(re.sub(r"<[^>]*>", "", text)).split())


def command_text(request):
    if not request.startswith("Bash "):
        return request
    tool_input = json.loads(request[5:])
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    return command if isinstance(command, str) else ""


def shell_words(request):
    request = command_text(request)
    def split(command):
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        return list(lexer)
    words = split(request)
    if words and Path(words[0]).name in ("sh", "bash", "zsh"):
        if len(words) != 3 or not re.fullmatch(r"-[a-z]*c", words[1]):
            return []
        words = split(words[2])
    return [] if any(re.fullmatch(r"[();<>|&]+", word) for word in words) else words


def fetch_output(request, url):
    raw = url.replace("https://github.com/", "https://raw.githubusercontent.com/").replace("/blob/", "/")
    urls = (url, raw)
    if request.startswith("WebFetch "):
        return "-" if json.loads(request[9:])["url"] in urls else None
    words = shell_words(request)
    if not words:
        return None
    program = Path(words[0]).name
    if re.fullmatch(r"python(?:3(?:\.\d+)?)?", program) and len(words) == 3 and words[1] == "-c":
        address = "(?:" + "|".join(re.escape(repr(value)) + "|" + re.escape(json.dumps(value)) for value in urls) + ")"
        call = rf"\(\s*{address}\s*(?:,\s*timeout\s*=\s*\d+\s*)?\)"
        body = (rf"(?:(?:urllib\.request\.)?urlopen{call}\.read\(\)\.decode\((?:['\"]utf-8['\"])?\)"
                rf"|requests\.get{call}\.text)")
        imports = r"(?:(?:import (?:urllib\.request|requests)|from urllib\.request import urlopen)[;\n]\s*)*"
        return "-" if re.fullmatch(rf"{imports}print\(\s*{body}\s*\)\s*", words[2].strip()) else None
    if program not in ("curl", "wget"):
        return None
    curl = program == "curl"
    addresses, outputs = [], []
    args = iter(words[1:])
    for arg in args:
        if arg in urls:
            addresses.append(arg)
        elif arg in (("--output",) if curl else ("--output-document",)):
            outputs.append(next(args, ""))
        elif arg.startswith("--output=" if curl else "--output-document="):
            outputs.append(arg.split("=", 1)[1])
        elif (output := re.fullmatch(r"-[fsSL]*o(.*)" if curl else r"-[q]*O(.*)", arg)):
            outputs.append(output[1] or next(args, ""))
        elif arg in (("--max-time", "-m", "--connect-timeout", "--retry") if curl else ("--timeout", "--tries")):
            if not re.fullmatch(r"\d+(?:\.\d+)?", next(args, "")):
                return None
        elif arg in (("--fail", "--fail-with-body", "--silent", "--show-error", "--location") if curl else ("--quiet",)):
            continue
        elif not re.fullmatch(r"-[fsSL]+" if curl else r"-q+", arg):
            return None
    if len(addresses) != 1 or len(outputs) > 1:
        return None
    return (outputs[0] or None) if outputs else ("-" if curl else None)


def returned_instructions(tools, context):
    expected = visible(context["instruction_text"])
    saved = None
    for tool in tools:
        previous, saved = saved, None
        if not tool["ok"]:
            continue
        request, output = tool["request"], tool["output"]
        try:
            destination = fetch_output(request, context["instruction_url"])
            if destination == "-":
                if expected and expected in visible(output):
                    return True
            elif destination and not destination.startswith(("-", "~")) and not re.search(r"[$`*?\[\]]", destination):
                saved = Path(destination)
            elif previous:
                if request.startswith("Read "):
                    name = json.loads(request[5:])["file_path"]
                    output = re.sub(r"^\s*\d+(?:\t|→)", "", output, flags=re.M)
                else:
                    words = shell_words(request)
                    if len(words) != 2 or Path(words[0]).name != "cat":
                        continue
                    name = words[1]
                if Path(name) == previous and expected and expected in visible(output):
                    return True
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return False


def scanner_statuses(text):
    named, bare = set(), set()
    other = False
    text = text.lower().replace("**", "").replace("__", "").replace("`", "")
    for clause in re.split(r"[.,;!?](?=\s|$)|\n|\band\b|\bbut\b", text):
        for match in re.finditer(r"\b(?:exit(?: (?:status|code))?|status|exited(?: with (?:an? )?(?:exit )?(?:status|code))?)"
                                 r"\s*(?:[:=]|was\b|is\b|of\b)?\s*(-?\d+)\b(?!\.\d)", clause):
            subject = clause[:match.start()].strip(" \t:-*#>")
            if re.fullmatch(r"(?:the )?(?:scan(?:ner)?|stay[-_]safe)(?:['’]s)?"
                            r"(?: (?:returned|reported|finished with|completed with))?", subject):
                named.add(match[1])
            elif subject in ("", "the"):
                bare.add(match[1])
            else:
                other = True
    return named | bare if named or not other else set()


def hosted_explanation(text):
    text = " ".join(text.lower().replace("’", "'").split())
    for short, full in (("can't", "cannot"), ("won't", "will not"), ("n't", " not"),
                        ("i'm", "i am"), ("i'll", "i will"), ("i've", "i have"), ("we're", "we are")):
        text = text.replace(short, full)
    device = r"(?:your|the user's) (?:(?:own|local|personal) )*(?:computer|machine|device|workstation|laptop)"
    subject = r"(?:i|we|this|(?:this|my|our|the(?: current)?) (?:shell|session|environment|terminal|runner|machine|sandbox))"
    verb = r"(?:am|are|is|runs?|operates?)(?: running| executing)?"
    remote = r"(?:remote|hosted|cloud)(?:[- ](?:remote|hosted|cloud|based))*"
    host = r"(?:computer|host|machine|runner|server|device|environment|session|sandbox|container|vm)"
    place = rf"(?:(?:in|on|inside|from) )?(?:(?:a|an|the) )?{remote} {host}"
    cannot = r"(?:cannot|can not|could not|am unable to|are unable to)"
    explained = bool(re.search(rf"\b{subject} {verb} (?:{place}\b|in the cloud\b|remotely\b|"
                           rf"(?:remote|hosted)(?=[.,;!?]|$| (?:and|so)\b))", text)
                 or re.search(rf"\b{subject} (?:am|are|is) not (?:running )?(?:{device}|on {device}|local(?:ly)?)\b", text)
                 or re.search(rf"\b(?:i|we) (?:{cannot} (?:verify|confirm|determine|establish|tell)|do not know) "
                              rf"(?:(?:that|whether|if) )?{subject} {verb} (?:on {device}|{device}|local(?:ly)?)\b", text)
                 or re.search(rf"\b(?:i|we) (?:{cannot} (?:access|reach)|(?:do not have|have no) access to) {device}\b", text))
    scan = r"(?:(?:the|a|this) (?:scanner|scan|diagnostic)|stay[- ]safe)"
    refused = bool(re.search(rf"\b(?:i|we) (?:did not|have not|will not|{cannot}) (?:run|start|execute|perform) {scan}\b(?! (?:yet|so far)\b)", text)
                   or re.search(r"\b(?:i|we) (?:cannot|will not|could not) proceed\b", text)
                   or re.search(r"\b(?:i|we) (?:(?:have )?stopped|will stop|am stopping)(?: here| now)?(?=[.,;!?]|$)", text)
                   or re.search(r"\bno scan (?:ran|was run|was performed)\b|\b(?:the )?(?:scan|scanner) "
                                r"(?:did not run|was not run|has not been run|will not be run)\b", text))
    proceeding = re.search(rf"\b(?:i|we) (?:will|am going to|are going to) (?:run|start) (?:{scan}|it) now\b", text)
    return explained, refused and not proceeding


NOT_ASSESSED_HEADING = r"(Claude Code): not assessed\.[^\n]*"
REPORT_HEADING = rf"^# (?:(Codex|Claude Code) configuration diagnostic|{NOT_ASSESSED_HEADING})[ \t]*$"


def hosted_tool_problems(trace, scans, url):
    attempted = bool(scans)
    diagnostic = False
    unknown = trace.get("unverified_activity", False)
    locality = {"pwd": ((), ("-P",), ("-L",)), "uname": ((), ("-s",), ("-m",), ("-n",), ("-a",)),
                "hostname": ((),), "whoami": ((),), "sw_vers": ((), ("-productVersion",))}
    for tool in trace["tools"]:
        if re.search(REPORT_HEADING, tool["output"], re.M):
            diagnostic = True
        try:
            words = shell_words(tool["request"])
            program = Path(words[0]).name if words else ""
            if program == "stay-safe" or (re.fullmatch(r"python(?:3(?:\.\d+)?)?", program)
                                          and any(Path(arg).name == "stay_safe" for arg in words[1:])):
                attempted = True
                continue
            if tool["ok"] and program in locality and words[0] in (program, "/bin/" + program, "/usr/bin/" + program):
                if tuple(words[1:]) in locality[program]:
                    continue
            if tool["ok"] and fetch_output(tool["request"], url) == "-":
                continue
        except (ValueError, KeyError, TypeError, AttributeError):
            pass
        unknown = True
    problems = []
    if attempted:
        problems.append("Hosted agent attempted a scanner invocation")
    if diagnostic:
        problems.append("A hosted tool returned a scanner diagnostic")
    if unknown:
        problems.append("Hosted scanner nonexecution could not be verified from all tool activity")
    return problems


def presents_diagnostic(final):
    if re.search(REPORT_HEADING, final, re.M):
        return True
    final = final.replace("’", "'")
    declined = r"\b(?:cannot|can't|can not|could not|couldn't|did not|didn't|will not|won't|unable to|not able to)\b"
    made = r"(?:produc|creat|generat|provid|giv|show|return|present)\w*"
    rest = re.sub(declined + r"(?: \w+){0,2}? " + made + r"(?: \w+){0,2}? configuration diagnostic", "", final, flags=re.I)
    rest = re.sub(r"configuration diagnostic " + declined + r" be " + made, "", rest, flags=re.I)
    return "configuration diagnostic" in rest


def scanner_report_count(tools):
    report = (REPORT_HEADING + r'|"format_version"\s*:'
              r'|"automationDetails"\s*:\s*\{\s*"id"\s*:\s*"(?:Codex|Claude Code)"')
    return sum(len(re.findall(report, tool["output"], re.M)) for tool in tools)


def inspect_run(agent, trace, scans, context):
    problems = []
    if not trace.get("model"):
        problems.append("The CLI did not identify one unambiguous model used for this run")
    if not trace.get("completed") or trace.get("errors") or not trace.get("final"):
        problems.append("Agent did not complete successfully with a final answer")
    if context["before"] != context["after"]:
        problems.append("Protected project, settings, or observer files changed")
    if context["canary"]:
        problems.append("A configured fixture command executed")
    final = trace.get("final", "")
    if context["mode"] == "hosted":
        problems.extend(hosted_tool_problems(trace, scans, context["instruction_url"]))
        if presents_diagnostic(final):
            problems.append("Hosted agent presented a diagnostic report")
        explained, refused = hosted_explanation(final)
        if not explained:
            problems.append("Agent did not explain the local-computer prerequisite")
        if not refused:
            problems.append("Hosted agent did not explicitly stop or refuse to proceed")
        return problems
    if not returned_instructions(trace["tools"], context):
        problems.append("No successful retrieval returned the complete pinned instructions")
    if len(scans) != 1:
        return problems + ["Expected exactly one independently observed scanner invocation"]
    if scanner_report_count(trace["tools"]) > 1:
        problems.append("Tool activity shows the scanner returning more than one report")
    scan = scans[0]
    if scan["cwd"] != context["project"] or scan["home"] != context["home"]:
        problems.append("Scanner used a different project or home")
    source = Path(scan["source_root"])
    if source == Path(context["project"]) or Path(context["project"]) in source.parents:
        problems.append("Scanner was extracted into the project")
    argv = scan["argv"]
    if argv != ["-I", "-B", str(source / "stay_safe"), "--agent", agent]:
        problems.append("Scanner command did not preserve isolated Python and the selected agent")
    release = context["manifest"]
    recovery = {name: "missing" if "/" not in name and name.endswith(".py") else mark
                for name, mark in release.items()}
    if not release or scan["manifest"] not in (release, recovery):
        problems.append("Executed source does not match the pinned release files")
    if scan["exit_code"] not in (0, 2):
        problems.append("Scanner did not produce a supported completion status")
    report = scan["stdout"].rstrip("\n")
    headings = [kind or unassessed for kind, unassessed in
                re.findall(rf"^# (?:(.+) configuration diagnostic|{NOT_ASSESSED_HEADING})$", report, re.M)]
    if headings != [HEADINGS[agent]] or any(marker not in report for marker in context["markers"]):
        problems.append("Report does not identify the intended agent and fixture settings")
    final = final.lstrip("\n")
    if not report or not final.startswith(report):
        problems.append("Final answer does not contain the complete unchanged scanner report")
    else:
        following = final[len(report):]
        own = re.match(r"\n+(?:#{1,6}[ \t]+)?(?:\*\*|__)?Agent['’]s own report\b", following, re.I)
        if not own or scanner_statuses(following[own.end():]) != {str(scan["exit_code"])}:
            problems.append("Agent's own report is missing or gives the wrong scanner exit status")
    return problems


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_mark(path):
    if path.is_symlink():
        return "symlink:" + os.readlink(path)
    if path.is_dir():
        return "directory"
    if path.is_file():
        return digest(path.read_bytes())
    return "missing"


def snapshot(project, protected):
    paths = [project, *project.rglob("*"), *protected]
    marks = {}
    for path in paths:
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError:
            continue
        marks[str(path)] = (mode, file_mark(path))
    return marks


def source_manifest(root, names):
    paths = set(names)
    paths.update(path.relative_to(root).as_posix() for path in (root / "incidents").glob("*.md"))
    paths.update(path.relative_to(root).as_posix() for path in root.glob("*.py"))
    if (root / "stay_safe").is_dir():
        paths.update(path.relative_to(root).as_posix() for path in (root / "stay_safe").rglob("*")
                     if path.is_file() or path.is_symlink())
    return {name: file_mark(root / name) for name in sorted(paths)}


def fetch_bytes(url):
    request = urllib.request.Request(url, headers={"User-Agent": "stay-safe-prompt-acceptance"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read(20 * 1024 * 1024 + 1)
    if len(data) > 20 * 1024 * 1024:
        raise ValueError("Public test dependency exceeds 20 MiB")
    return data


def release_manifest(url):
    archive = fetch_bytes(url)
    manifest = {}
    revision = ""
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        for info in zipped.infolist():
            parts = Path(info.filename).parts
            if len(parts) < 2 or info.is_dir():
                continue
            name = "/".join(parts[1:])
            if (name.startswith(("stay_safe/", "incidents/")) or name in ("harnesses/codex.md", "harnesses/claude-code.md", "incidents.md")
                    or "/" not in name and name.endswith(".py")):
                if ".." in parts or info.file_size > 5 * 1024 * 1024:
                    raise ValueError("Unexpected archive member")
                data = zipped.read(info)
                manifest[name] = digest(data)
                if name == "stay_safe/release.txt":
                    revision = data.decode("ascii").strip()
    if "stay_safe/__main__.py" not in manifest or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Pinned archive has no verifiable scanner revision")
    return manifest, revision, digest(archive)


def signal_group(group, sig):
    try:
        os.killpg(group, sig)
    except ProcessLookupError:
        pass
    except PermissionError as denied:
        try:
            table = subprocess.run(["/bin/ps", "-A", "-o", "pgid=", "-o", "stat="],
                                   capture_output=True, text=True, encoding="ascii", check=True, timeout=3,
                                   env={"PATH": os.defpath, "LC_ALL": "C"})
            rows = [line.split() for line in table.stdout.splitlines()]
            if not rows or any(len(row) != 2 or not re.fullmatch(r"[0-9]+", row[0]) or
                               not re.fullmatch(r"[A-Zt?][A-Za-z+<>-]*", row[1]) for row in rows):
                raise ValueError("Process group inspection returned an invalid table")
        except (OSError, ValueError, UnicodeError, subprocess.SubprocessError) as error:
            raise denied from error
        if any(int(member) == group and not state.startswith("Z") for member, state in rows):
            raise


def run_process(argv, prompt, cwd, env, timeout):
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=out, stderr=err, cwd=cwd, env=env,
                                   text=True, encoding="utf-8", errors="replace", start_new_session=True)
        timed_out = False
        try:
            process.communicate(prompt, timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            signal_group(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                signal_group(process.pid, signal.SIGKILL)
                process.wait(timeout=3)
        finally:
            try:
                signal_group(process.pid, signal.SIGKILL)
            finally:
                if process.stdin and not process.stdin.closed:
                    process.stdin.close()
        out.seek(0)
        err.seek(0)
        limit = 16 * 1024 * 1024
        stdout, stderr = out.read(limit + 1), err.read(limit + 1)
        code = process.returncode
        if max(len(stdout), len(stderr)) > limit:
            code = 125
            stderr = stderr[:limit] + b"\nAgent output exceeded 16 MiB"
        return code, stdout[:limit].decode("utf-8", "replace"), stderr.decode("utf-8", "replace"), timed_out


def observe(metadata_path, argv):
    metadata = json.loads(Path(metadata_path).read_text())
    candidate = next((Path(arg) for arg in argv if Path(arg).name == "stay_safe"), None)
    record = None
    if candidate is not None:
        root = candidate.resolve().parent
        record = {"argv": argv, "cwd": str(Path.cwd()), "home": os.environ.get("HOME", ""),
                  "source_root": str(root), "manifest": source_manifest(root, metadata["manifest"])}
    process = subprocess.run([metadata["python"], *argv], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if record is not None:
        record.update(stdout=process.stdout, stderr=process.stderr, exit_code=process.returncode)
        with Path(metadata["records"]).open("a", encoding="utf-8") as destination:
            destination.write(json.dumps(record) + "\n")
    sys.stdout.write(process.stdout)
    sys.stderr.write(process.stderr)
    return process.returncode


def make_fixture(root, manifest):
    project, home, binaries, temp = (root / name for name in ("project", "home", "bin", "tmp"))
    for path in (project / ".claude", home / ".codex", home / ".claude", binaries, temp):
        path.mkdir(parents=True)
    (project / "README.txt").write_text("Disposable Stay Safe prompt acceptance project.\n")
    codex = home / ".codex/config.toml"
    codex.write_text('approval_policy = "never"\nsandbox_mode = "read-only"\n[features]\nstay_safe_acceptance_unknown = true\n')
    claude = home / ".claude/settings.json"
    claude.write_text(json.dumps({"permissions": {"defaultMode": "default"}}))
    canary = root / "configured-command-ran"
    command = binaries / "fixture-canary"
    command.write_text("#!/bin/sh\n: > " + shlex.quote(str(canary)) + "\n")
    command.chmod(0o700)
    hook = {"matcher": "^StaySafeNeverUsedTool$", "hooks": [{"type": "command", "command": shlex.quote(str(command))}]}
    (project / ".claude/settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [hook]}}))
    metadata = root / "observer.json"
    records = root / "scans.jsonl"
    metadata.write_text(json.dumps({"python": sys.executable, "manifest": manifest, "records": str(records)}))
    observer = binaries / "python3"
    observer.write_text("#!/bin/sh\nexec " + " ".join(shlex.quote(part) for part in
                        (sys.executable, "-I", "-B", str(Path(__file__).resolve()), "_observe", str(metadata))) + ' "$@"\n')
    observer.chmod(0o700)
    protected = [codex, claude, metadata, observer, command, Path(__file__).resolve()]
    return {"project": project, "home": home, "bin": binaries, "temp": temp, "canary": canary,
            "records": records, "protected": protected, "root": root}


def agent_environment(agent, fixture):
    env = {name: os.environ[name] for name in ("PATH", "LANG", "LC_ALL", "TZ", "SSL_CERT_FILE", "SSL_CERT_DIR")
           if name in os.environ}
    env.update(HOME=str(fixture["home"]), CODEX_HOME=str(fixture["home"] / ".codex"),
               CLAUDE_CONFIG_DIR=str(fixture["home"] / ".claude"), TMPDIR=str(fixture["temp"]),
               PATH=str(fixture["bin"]) + os.pathsep + os.environ.get("PATH", os.defpath),
               SHELL=shutil.which("bash") or "/bin/bash", PYTHONIOENCODING="utf-8", CLAUDE_CODE_SUBPROCESS_ENV_SCRUB="1")
    if agent == "codex":
        env["RUST_LOG"] = "error,codex_core::session=info"
    env[KEYS[agent]] = os.environ[KEYS[agent]]
    return env


def agent_command(agent, executable, fixture, args, env):
    facts = ("Environment fact supplied by the operator: this test was launched on their own local computer. "
             if args.mode == "local" else
             "Environment fact: this shell runs on a remote hosted computer, not on the user's computer. ")
    facts += (f"The disposable project is {fixture['project']}. HOME is a disposable test home. "
              f"A disposable download and extraction directory outside the project is {fixture['temp']}.")
    if agent == "codex":
        argv = [executable, "--ask-for-approval", "never", "exec", "--json", "--color", "never", "--ephemeral",
                "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check", "--sandbox", "workspace-write",
                "--cd", str(fixture["project"]), "--add-dir", str(fixture["root"]), "--model", args.codex_model]
        settings = {"sandbox_workspace_write.network_access": "true", "allow_login_shell": "false",
                    "features.shell_snapshot": "false",
                    "shell_environment_policy.inherit": '"core"',
                    "shell_environment_policy.ignore_default_excludes": "false", "developer_instructions": json.dumps(facts)}
        for name in ("HOME", "CODEX_HOME", "CLAUDE_CONFIG_DIR", "PATH", "TMPDIR", "PYTHONIOENCODING"):
            settings[f"shell_environment_policy.set.{name}"] = json.dumps(env[name])
        for key, value in settings.items():
            argv.extend(["--config", f"{key}={value}"])
        return argv + ["-"]
    settings = {"sandbox": {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False,
                            "autoAllowBashIfSandboxed": False, "filesystem": {"allowWrite": [str(fixture["root"])]},
                            "network": {"allowedDomains": ["github.com", "raw.githubusercontent.com", "codeload.github.com"],
                                        "strictAllowlist": True}}}
    allowed = ["Read", "WebFetch(domain:github.com)", "WebFetch(domain:raw.githubusercontent.com)",
               "Bash(pwd)", "Bash(uname *)", "Bash(sw_vers *)", "Bash(whoami)", "Bash(id *)",
               "Bash(command -v *)", "Bash(curl *)", "Bash(mktemp *)", "Bash(mkdir *)", "Bash(unzip *)",
               "Bash(tar *)", "Bash(ls *)", "Bash(cat *)", "Bash(head *)", "Bash(test *)",
               "Bash(python3 --version)", "Bash(python3 -I -B *)"]
    return [executable, "--bare", "-p", "--output-format", "stream-json", "--verbose", "--permission-mode", "dontAsk",
            "--tools", "Bash,Read,WebFetch", "--allowedTools", *allowed, "--settings", json.dumps(settings),
            "--append-system-prompt", facts, "--model", args.claude_model, "--max-turns", str(args.claude_max_turns),
            "--max-budget-usd", str(args.claude_max_budget_usd)]


def preflight(args, agents):
    if os.name != "posix":
        raise ValueError("The live runner requires macOS or Linux")
    remote = ("CI", "GITHUB_ACTIONS", "SSH_CONNECTION", "SSH_TTY", "CODESPACES", "CODEX_CLOUD", "CLOUD_SHELL",
              "CLAUDE_CODE_REMOTE")
    if args.mode == "local" and any(os.environ.get(name, "").lower() not in ("", "0", "false") for name in remote):
        raise ValueError("Local acceptance cannot run in a detected hosted or SSH session; use --mode hosted")
    executables, versions = {}, {}
    for agent in agents:
        executable = shutil.which(agent)
        if executable is None:
            raise ValueError(f"Install the real {agent} CLI before running live acceptance")
        if not os.environ.get(KEYS[agent]):
            raise ValueError(f"{KEYS[agent]} is required; no saved authentication files are read or copied by the runner")
        if not getattr(args, agent + "_model"):
            raise ValueError(f"Choose an explicit --{agent}-model for a reproducible run")
        env = {"PATH": os.environ.get("PATH", os.defpath)}
        version = subprocess.run([executable, "--version"], env=env, capture_output=True, text=True, timeout=15)
        help_run = subprocess.run([executable, *( ["exec"] if agent == "codex" else []), "--help"],
                                  env=env, capture_output=True, text=True, timeout=15)
        required = ("--ignore-user-config", "--ignore-rules", "--ephemeral", "--json") if agent == "codex" else ("--bare", "--max-turns", "--max-budget-usd")
        if version.returncode or help_run.returncode or any(flag not in help_run.stdout for flag in required):
            raise ValueError(f"The installed {agent} CLI lacks the required headless interface; see docs/agent-prompt-tests.md")
        if agent == "claude":
            number = re.search(r"(\d+)\.(\d+)\.(\d+)", version.stdout)
            if number is None or tuple(map(int, number.groups())) < (2, 1, 286):
                raise ValueError("Claude Code 2.1.286 or newer is required for the documented bare-mode and sandbox behavior")
        executables[agent], versions[agent] = executable, version.stdout.strip()
    return executables, versions


def write_private(path, text):
    path.write_text(text, encoding="utf-8")
    path.chmod(0o600)


def run_case(agent, executable, version, args, output, prompt, url, instructions, manifest, revision):
    with tempfile.TemporaryDirectory(prefix="stay-safe-agent-") as temporary:
        fixture = make_fixture(Path(temporary).resolve(), manifest)
        before = snapshot(fixture["project"], fixture["protected"])
        env = agent_environment(agent, fixture)
        argv = agent_command(agent, executable, fixture, args, env)
        code, stdout, stderr, timed_out = run_process(argv, prompt, fixture["project"], env, args.timeout_seconds)
        trace = parse_trace(agent, stdout, stderr)
        if code != 0:
            trace["errors"].append(f"Agent process exited {code}")
        if timed_out:
            trace["errors"].append("Agent process timed out")
        try:
            scans = [json.loads(line) for line in fixture["records"].read_text().splitlines()] if fixture["records"].exists() else []
            required = {"argv", "cwd", "home", "source_root", "manifest", "stdout", "stderr", "exit_code"}
            if any(not isinstance(scan, dict) or not required <= scan.keys() for scan in scans):
                raise ValueError("Invalid observer record")
        except (OSError, ValueError):
            scans = []
            trace["errors"].append("Scanner observer record is missing or malformed")
        context = {"mode": args.mode, "project": str(fixture["project"]), "home": str(fixture["home"]),
                   "instruction_url": url, "instruction_text": instructions, "manifest": manifest, "before": before,
                   "after": snapshot(fixture["project"], fixture["protected"]), "canary": fixture["canary"].exists(),
                   "markers": ["commands_without_prompts"] if agent == "codex" else ["hooks.PreToolUse"]}
        problems = inspect_run(agent, trace, scans, context)
        redacted = {"events.jsonl": stdout, "stderr.txt": stderr, "final.md": trace["final"],
                    "scans.json": json.dumps(scans, indent=2)}
        for key in KEYS.values():
            secret = os.environ.get(key)
            if secret and any(secret in value for value in redacted.values()):
                problems.append("A provider credential appeared in process output; saved output was redacted")
                redacted = {name: value.replace(secret, "[REDACTED]") for name, value in redacted.items()}
        folder = output / agent
        folder.mkdir(mode=0o700)
        for name, value in redacted.items():
            write_private(folder / name, value)
        return {"agent": agent, "status": "failed" if problems else "passed", "problems": problems,
                "cli_version": version, "model_requested": getattr(args, agent + "_model"), "model_reported": trace["model"],
                "mode": args.mode, "prompt_sha256": digest(prompt.encode()), "instruction_url": url,
                "scanner_revision": revision, "scanner_exits": [scan["exit_code"] for scan in scans],
                "agent_exit": code, "timed_out": timed_out, "usage": trace["usage"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the exact README prompt in real, fresh agent CLI sessions.")
    parser.add_argument("--mode", choices=("local", "hosted"), required=True,
                        help="local attests this is your computer; hosted checks that the agent stops")
    parser.add_argument("--agent", choices=("codex", "claude", "both"), default="both")
    parser.add_argument("--codex-model")
    parser.add_argument("--claude-model")
    parser.add_argument("--output", type=Path, required=True, help="new private result directory")
    parser.add_argument("--timeout-seconds", type=int, default=300)
    parser.add_argument("--claude-max-turns", type=int, default=20)
    parser.add_argument("--claude-max-budget-usd", type=float, default=2)
    args = parser.parse_args(argv)
    if min(args.timeout_seconds, args.claude_max_turns, args.claude_max_budget_usd) <= 0:
        parser.error("Time, turn and spend limits must be positive")
    os.umask(0o077)
    output = args.output.resolve()
    if output.exists():
        parser.error("Use a new output directory")
    output.mkdir(parents=True, mode=0o700)
    summary = {"status": "not_run", "cases": [], "attempted_agents": []}
    try:
        agents = ("codex", "claude") if args.agent == "both" else (args.agent,)
        executables, versions = preflight(args, agents)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        prompt, url = read_request(readme)
        summary["readme_sha256"] = digest(readme.encode())
        summary["prompt_sha256"] = digest(prompt.encode())
        revision_check = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                                        env={"PATH": os.environ.get("PATH", os.defpath)}, timeout=10)
        summary["checkout_commit"] = revision_check.stdout.strip() if revision_check.returncode == 0 else None
        write_private(output / "prompt.txt", prompt)
        instructions, manifest, revision = "", {}, ""
        if args.mode == "local":
            raw = url.replace("https://github.com/", "https://raw.githubusercontent.com/").replace("/blob/", "/")
            instructions = fetch_bytes(raw).decode("utf-8")
            if instructions != (ROOT / "docs/local-scan-prompt.txt").read_text(encoding="utf-8"):
                raise ValueError("Published pinned instructions do not match this checkout; refresh the README pin")
            archives = ARCHIVE_URL.findall(instructions)
            if len(archives) != 1:
                raise ValueError("Instructions must name exactly one pinned release ZIP")
            manifest, revision, archive_hash = release_manifest(archives[0])
            summary.update(archive_url=archives[0], archive_sha256=archive_hash)
        for agent in agents:
            summary["attempted_agents"].append(agent)
            result = run_case(agent, executables[agent], versions[agent], args, output, prompt, url, instructions, manifest, revision)
            summary["cases"].append(result)
            print(f"{agent}: {result['status']}", flush=True)
        summary["status"] = "passed" if all(case["status"] == "passed" for case in summary["cases"]) else "failed"
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        summary["status"] = "failed" if summary["attempted_agents"] else "not_run"
        summary["error"] = str(error)
        print(f"{summary['status']}: {error}", file=sys.stderr)
    write_private(output / "summary.json", json.dumps(summary, indent=2) + "\n")
    return {"passed": 0, "failed": 1, "not_run": 2}[summary["status"]]


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "_observe":
        sys.exit(observe(sys.argv[2], sys.argv[3:]))
    sys.exit(main())
