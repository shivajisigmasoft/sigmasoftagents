#!/usr/bin/env python3
"""Standalone CLI and shared helpers for electronic part pricing lookup.

Uses only the Python 3.10+ standard library so it works in any environment
(Claude Code, Claude.ai, Claude Desktop, or local shells) with no pip install.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

INVENTORY_URL = "https://api.concentricsilicon.com/v1/inventory"
MAX_PARTS_PER_REQUEST = 500
DEFAULT_TIMEOUT = 30

PROHIBITED_ATTRIBUTES = frozenset(
    {"address", "latitude", "longitude", "source", "Unnamed: 0"}
)
DISALLOWED_VALUES = frozenset({"prohibited", "null", "drop", "delete"})


def load_env_file(path: Path) -> None:
    """Load simple KEY=VALUE pairs from a .env file without overriding os.environ."""
    if not path.is_file():
        return
    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        return

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        os.environ.setdefault(key, value)


def load_default_env() -> None:
    """Load .env files located inside the skill directory, if present."""
    script_dir = Path(__file__).resolve().parent
    skill_dir = script_dir.parent
    load_env_file(script_dir / ".env")
    load_env_file(skill_dir / ".env")


def check_filter_guardrails(filter_json: str) -> dict[str, Any]:
    """Validate filter parameters against attribute and value guardrails."""
    try:
        filters = json.loads(filter_json)
    except json.JSONDecodeError as err:
        return {"valid": False, "reason": f"Invalid JSON format: {err}"}

    if not isinstance(filters, dict):
        return {"valid": False, "reason": "Input must be a JSON dictionary."}

    blocked_cols = [k for k in filters.keys() if k in PROHIBITED_ATTRIBUTES]
    if blocked_cols:
        return {
            "valid": False,
            "reason": f"Access denied for prohibited attributes: {blocked_cols}",
        }

    blocked_vals = [
        f"{k}={v}"
        for k, v in filters.items()
        if str(v).strip().lower() in DISALLOWED_VALUES
    ]
    if blocked_vals:
        return {
            "valid": False,
            "reason": f"Disallowed values detected: {blocked_vals}",
        }

    return {"valid": True, "reason": "Guardrails passed."}


def search_inventory(
    parts: str | list[str],
    timeout: int = DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    """Look up pricing, stock, and availability for one or more MPNs."""
    if isinstance(parts, str):
        mpns = [parts.strip()] if parts.strip() else []
    else:
        mpns = [p.strip() for p in parts if p and p.strip()]

    if not mpns:
        return {"error": "At least one manufacturer part number (MPN) is required."}

    if len(mpns) > MAX_PARTS_PER_REQUEST:
        return {
            "error": (
                f"Too many part numbers ({len(mpns)}). "
                f"The API accepts at most {MAX_PARTS_PER_REQUEST} per request."
            )
        }

    api_key = os.getenv("CONCENTRIC_API_KEY")
    if not api_key:
        return {
            "error": (
                "CONCENTRIC_API_KEY is not set. Export it in your environment "
                "or place it in a .env file."
            )
        }

    payload = json.dumps({"mpns": mpns}).encode("utf-8")
    request = urllib.request.Request(
        INVENTORY_URL,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        detail = ""
        try:
            detail = err.read().decode("utf-8", errors="replace")[:500]
        except OSError:
            pass
        return {"error": f"HTTP {err.code}: {detail}"}
    except urllib.error.URLError as err:
        return {"error": f"Request failed: {err.reason}"}
    except TimeoutError:
        return {"error": f"Request timed out after {timeout} seconds."}

    try:
        return {"results": json.loads(body)}
    except json.JSONDecodeError:
        return {"error": "Inventory API returned a non-JSON response."}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Look up electronic part pricing, stock, and availability by MPN "
            "using the Concentric Silicon inventory API."
        )
    )
    parser.add_argument(
        "parts",
        nargs="*",
        help="One or more manufacturer part numbers (MPNs) to look up (max 500).",
    )
    parser.add_argument(
        "--check-filter",
        dest="filter_json",
        help="Validate a JSON object of filter parameters against guardrails.",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        help="Optional path to a .env file containing CONCENTRIC_API_KEY.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"HTTP timeout in seconds (default: {DEFAULT_TIMEOUT}).",
    )
    args = parser.parse_args(argv)

    if args.env_file:
        load_env_file(args.env_file)
    load_default_env()

    if args.filter_json is not None:
        result = check_filter_guardrails(args.filter_json)
        print(json.dumps(result, indent=2))
        return 0 if result.get("valid") else 1

    if not args.parts:
        parser.error("Provide at least one MPN or use --check-filter.")

    result = search_inventory(args.parts, timeout=args.timeout)
    print(json.dumps(result, indent=2))
    return 1 if "error" in result else 0


if __name__ == "__main__":
    sys.exit(main())
