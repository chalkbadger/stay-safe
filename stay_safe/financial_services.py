from . import mcp_read_only

CHECKED = "2026-12-31"


def entry(name, matches, *sources):
    return {"name": name, "matches": matches, "sources": sources, "checked": CHECKED}


SERVICES = (
    entry("Alpaca", ("pypi:alpaca-mcp-server",), "https://docs.alpaca.markets/us/docs/trading-api-mcp"),
    entry("Brex", ("remote:api.brex.com",), "https://developer.brex.com/docs/mcp"),
    entry("Coinbase", ("remote:agents.coinbase.com", "remote:wallet-mcp.coinbase.com", "npm:@coinbase/coinbase-cli",
                       "npm:@coinbase/cdp-cli"), "https://docs.cdp.coinbase.com/ai-agents/overview"),
    entry("Mercury", ("remote:mcp.mercury.com",), "https://docs.mercury.com/docs/connecting-mercury-mcp"),
    entry("PayPal", ("remote:mcp.paypal.com", "npm:@paypal/mcp"), "https://developer.paypal.com/ai-tools/mcp-server"),
    entry("Plaid", ("remote:api.dashboard.plaid.com",), "https://plaid.com/docs/resources/mcp/"),
    entry("QuickBooks", ("remote:mcp.quickbooks.intuit.com",),
          "https://developer.intuit.com/app/developer/qbo/docs/get-started/develop-your-mcp-app/mcp-tools"),
    entry("Ramp", ("remote:mcp.ramp.com",), "https://docs.ramp.com/llms-guides/ramp-mcp.txt"),
    entry("Robinhood", ("remote:agent.robinhood.com", "remote:banking-agent.robinhood.com"),
          "https://robinhood.com/us/en/support/articles/onboarding-an-external-agent/",
          "https://robinhood.com/us/en/support/articles/agentic-credit-card/"),
    entry("Stripe", ("remote:mcp.stripe.com", "npm:@stripe/mcp"), "https://docs.stripe.com/mcp",
          "https://github.com/stripe/ai/blob/18b34650dd46dfe366d6c07e8f6eaad4f41ed8f8/README.md#L7-L10"),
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
    one = len(names) == 1
    return (f"Your agent is set up to use {'a financial service' if one else 'financial services'}: {', '.join(names)}. "
            f"Stay Safe hasn't checked what {'it' if one else 'they'} can do with your money.")


def combined(reports):
    return ordered({name for report in reports for name in report.get(KEY, ())})


def markdown_lines(report, stories):
    if not report.get(KEY) or stories.get(KEY) == ():
        return []
    names = stories.get(KEY, report[KEY])
    stories[KEY] = ()
    return [line(names), ""]
