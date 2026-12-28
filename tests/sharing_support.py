from tests.overview_lists_findings_first import test_web_approvals as web
from tests.report_support import OverviewCase


SHARE = "A hijacked agent could reach other people through your account."
SHORT = "Outside text could get Claude to run code."
NEAR = "One approval away: pushing or publishing."
SCRIPT = "Bash(python3:*)"
PUSH = "Bash(git push *)"
INSTALL = "Bash(npm install *)"


class SharingCase(OverviewCase):
    scan = web.WebApprovals.scan
    discovery = web.WebApprovals.discovery
GIT_OPTIONS = ["Bash(git -* push)", "Bash(git -* push *)"]
NPM_OPTIONS = ["Bash(npm -* publish)", "Bash(npm -* publish *)"]
PUBLISH = ["Bash(npm publish *)", *NPM_OPTIONS]
