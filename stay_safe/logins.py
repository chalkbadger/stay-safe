from datetime import datetime, timezone
import os
from pathlib import Path
import stat


LOCATIONS = (
    "AppData/Roaming/GitHub CLI/hosts.yml" if os.name == "nt" else ".config/gh/hosts.yml",
    ".git-credentials",
    ".config/git/credentials",
    ".npmrc",
    ".pypirc",
    ".docker/config.json",
    ".ssh/id_rsa",
    ".ssh/id_dsa",
    ".ssh/id_ecdsa",
    ".ssh/id_ecdsa_sk",
    ".ssh/id_ed25519",
    ".ssh/id_ed25519_sk",
    ".netrc",
) + (("_netrc",) if os.name == "nt" else ())

STEPS = """Check your accounts
Start with logins that still work. Revoke those you don't recognize or need.
Review tokens with no expiry, broad access or no recorded use first.
Expired tokens can wait. Deleting a local file does not revoke a copy.
For other services and SSH keys, remove access wherever you granted it.

GitHub
Look past the first page. Check each token's permissions before trusting its name.
  Classic tokens          https://github.com/settings/tokens
  Fine-grained tokens     https://github.com/settings/personal-access-tokens
  GitHub Apps             https://github.com/settings/apps/authorizations
  SSH keys                https://github.com/settings/keys
  GitHub CLI logout       gh auth logout  https://cli.github.com/manual/gh_auth_logout
  OAuth apps (also for older versions of GitHub CLI)  https://github.com/settings/applications

npm
Run npm token list. To cancel a token, run npm token revoke <id> with its ID.
E401 means the local login failed. Check your account for tokens at https://www.npmjs.com/settings/~/tokens"""


def logins():
    home = Path.home()
    gaps = []
    files = []
    for name in LOCATIONS:
        label = f"~/{name}"
        try:
            relative = Path(name)
            for parent in reversed(relative.parents):
                if parent.parts and not stat.S_ISDIR((home / parent).lstat().st_mode):
                    raise ValueError
            info = (home / relative).lstat()
            if not stat.S_ISREG(info.st_mode):
                raise ValueError
            changed = datetime.fromtimestamp(info.st_mtime_ns // 1_000_000_000, timezone.utc)
        except FileNotFoundError:
            continue
        except (OSError, ValueError, OverflowError):
            gaps.append(label)
            continue
        files.append(f"{label}  {changed.year:04d}-{changed.month:02d}")

    print("Files that may hold a login  (file last changed, UTC)")
    print("\n".join(files) or "No familiar files found.")
    print("\nNot checked")
    for label in gaps:
        print(label)
    print("macOS Keychain and other system credential stores\n")
    print(STEPS)
    return 0
