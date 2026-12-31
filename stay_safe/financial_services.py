from . import mcp_read_only

CHECKED = "2026-12-31"
SERVICES = (
    {"name": "Alpaca", "matches": ("pypi:alpaca-mcp-server",),
     "sources": ("https://docs.alpaca.markets/us/docs/trading-api-mcp",), "checked": CHECKED},
    {"name": "Brex", "matches": ("remote:api.brex.com",),
     "sources": ("https://developer.brex.com/docs/mcp",), "checked": CHECKED},
    {"name": "Coinbase", "matches": ("remote:agents.coinbase.com", "remote:wallet-mcp.coinbase.com",
                                     "npm:@coinbase/coinbase-cli", "npm:@coinbase/cdp-cli"),
     "sources": ("https://docs.cdp.coinbase.com/ai-agents/overview",), "checked": CHECKED},
    {"name": "Mercury", "matches": ("remote:mcp.mercury.com",),
     "sources": ("https://docs.mercury.com/docs/connecting-mercury-mcp",), "checked": CHECKED},
    {"name": "PayPal", "matches": ("remote:mcp.paypal.com", "npm:@paypal/mcp"),
     "sources": ("https://developer.paypal.com/ai-tools/mcp-server",), "checked": CHECKED},
    {"name": "Plaid", "matches": ("remote:api.dashboard.plaid.com",),
     "sources": ("https://plaid.com/docs/resources/mcp/",), "checked": CHECKED},
    {"name": "QuickBooks", "matches": ("remote:mcp.quickbooks.intuit.com",),
     "sources": ("https://developer.intuit.com/app/developer/qbo/docs/get-started/develop-your-mcp-app/mcp-tools",),
     "checked": CHECKED},
    {"name": "Ramp", "matches": ("remote:mcp.ramp.com",),
     "sources": ("https://docs.ramp.com/llms-guides/ramp-mcp.txt",), "checked": CHECKED},
    {"name": "Robinhood", "matches": ("remote:agent.robinhood.com", "remote:banking-agent.robinhood.com"),
     "sources": ("https://robinhood.com/us/en/support/articles/onboarding-an-external-agent/",
                 "https://robinhood.com/us/en/support/articles/agentic-credit-card/"), "checked": CHECKED},
    {"name": "Stripe", "matches": ("remote:mcp.stripe.com", "npm:@stripe/mcp"),
     "sources": ("https://docs.stripe.com/mcp",
                 "https://github.com/stripe/ai/blob/18b34650dd46dfe366d6c07e8f6eaad4f41ed8f8/README.md#L7-L10"),
     "checked": CHECKED},
)
KEY = "financial_services"


def service(tool=None, url=None):
    if tool and tool["package"]:
        key = mcp_read_only.catalog_key(tool["ecosystem"], tool["package"])
    elif endpoint := mcp_read_only.remote_endpoint(url):
        key = mcp_read_only.catalog_key("remote", endpoint.hostname)
    else:
        return None
    return next((item["name"] for item in SERVICES if key in item["matches"]), None)


def ordered(names):
    return [item["name"] for item in SERVICES if item["name"] in names]


def report_field(entries):
    names = ordered({entry["facts"].get("financial_service") for entry in entries
                     if entry["kind"] == "MCP server" and not entry.get("state_note")})
    return {KEY: names} if names else {}


def line(names):
    if len(names) == 1:
        return f"Your agent is set up to use a financial service: {names[0]}. Stay Safe hasn't checked what it can do with your money."
    return (f"Your agent is set up to use financial services: {', '.join(names)}. "
            "Stay Safe hasn't checked what they can do with your money.")


def combined(reports):
    return ordered({name for report in reports for name in report.get(KEY, ())})


def markdown_lines(report, stories):
    if not report.get(KEY) or stories.get(KEY) == ():
        return []
    names = stories.get(KEY, report[KEY])
    stories[KEY] = ()
    return [line(names), ""]
