"""FastMCP server wrapper for the part-pricing-lookup skill.

Delegates lookup and guardrail logic to the self-contained script inside
skills/part-pricing-lookup/scripts/lookup_part.py so there is a single source
of truth for both MCP mode and standalone skill CLI mode.
"""

import json
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

SCRIPTS_DIR = Path(__file__).resolve().parent
PLUGIN_ROOT = SCRIPTS_DIR.parent
SKILL_SCRIPTS_DIR = PLUGIN_ROOT / "skills" / "part-pricing-lookup" / "scripts"

if str(SKILL_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILL_SCRIPTS_DIR))

from lookup_part import (  # noqa: E402
    check_filter_guardrails as _check_filter_guardrails,
    load_default_env,
    load_env_file,
    search_inventory as _search_inventory,
)

# Load .env next to this script first (Claude Code launches the server from a
# different working directory), then fall back to any .env in the skill folder.
load_env_file(SCRIPTS_DIR / ".env")
load_default_env()

mcp = FastMCP("PartsSearchAgent")


@mcp.tool()
def check_filter_guardrails(filter_json: str) -> str:
    """Validates filter parameters against attribute and value guardrails.

    Prohibits restricted columns and disallowed search values.
    """
    return json.dumps(_check_filter_guardrails(filter_json))


@mcp.tool()
def search_inventory(part: str) -> dict:
    """Look up pricing, stock, and availability for a part number (MPN)."""
    return _search_inventory(part)


if __name__ == "__main__":
    mcp.run()
