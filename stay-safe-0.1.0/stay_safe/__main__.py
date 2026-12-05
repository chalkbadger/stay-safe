import argparse
import os
from pathlib import Path
import sys

from .report import inspect, render


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid arguments. Use --help.\n")


def codex_home():
    """Select the directory Codex's find_codex_home selects, or return the gap that stops Codex."""
    value = os.environ.get("CODEX_HOME", "")
    if value:
        try:
            if Path(value).is_dir():
                return Path(value), None
        except OSError:
            pass
        return None, ("Codex home: CODEX_HOME is set but is missing, not a directory or cannot be checked; "
                      "Codex would not start, so no default files were inspected.")
    if os.environ.get("HOME") != "":
        try:
            return Path.home() / ".codex", None
        except RuntimeError:
            pass
    return None, ("Codex home: CODEX_HOME is unset and the home directory cannot be determined; "
                  "no default files were inspected.")


def hooks_json(home):
    """Codex loads hooks.json beside config.toml when Rust's Path::is_file is true; errors count as false."""
    try:
        return (home / "hooks.json").is_file()
    except OSError:
        return False


def main(argv=None):
    parser = Parser(description="Read Codex configuration files and print a shareable report.")
    parser.add_argument("--config", action="append", metavar="FILE", help="Inspect this file independently; repeat for more files.")
    parser.add_argument("--rules", action="append", metavar="FILE", help="Inspect one saved-rules file independently.")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = parser.parse_args(argv)
    if args.rules and len(args.rules) != 1:
        parser.error("Only one rules file may be selected.")
    paths = [Path(p) for p in args.config or []]
    rules = Path(args.rules[0]) if args.rules else None
    defaults = not args.config and not args.rules
    gaps = []
    if defaults:
        home, gap = codex_home()
        if home is None:
            paths, rules, gaps = [], None, [gap]
        else:
            paths = [home / "config.toml"]
            rules = home / "rules" / "default.rules"
            if hooks_json(home):
                gaps.append("Codex home: hooks.json exists and was not inspected.")
    result = inspect(paths, rules_path=rules, discovered=defaults, gaps=gaps)
    sys.stdout.write(render(result, args.format))
    return 2 if result["inspection_gaps"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
