# sigmasoftagents — Part Pricing & Inventory Lookup

<p align="center">
  <img src="./icon.png" alt="sigmasoftagents Icon" width="128" height="128" />
</p>

Look up electronic part pricing, stock, and availability by manufacturer part number (MPN) using the Concentric Silicon inventory API.

This repository works in **both** modes from a single source of truth:

* **Claude Code Plugin + MCP Server** — registers the `parts-search` FastMCP server (`scripts/search_parts.py`) and the `part-pricing-lookup` skill via `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`.
* **Standalone Claude Skill** — `skills/part-pricing-lookup/` is completely self-contained, with a zero-dependency Python 3.10+ CLI script (`scripts/lookup_part.py`) that works without MCP in Claude Code, Claude.ai, or Claude Desktop.

---

## Features

| Feature | Status |
| --- | --- |
| **Part lookup** — price, stock, incoming quantity, and availability for one or more exact MPNs (up to 500 per API call), formatted as a Markdown table | ✅ Available |
| **Filter guardrails** — rejects filters on prohibited attributes (`address`, `latitude`, `longitude`, `source`, `Unnamed: 0`) and disallowed values (`prohibited`, `null`, `drop`, `delete`) | ✅ Available |
| **Dual execution** — MCP server in Claude Code plugins, or standalone stdlib CLI in `skills/part-pricing-lookup/` | ✅ Available |

---

## Installation

### Option 1: Install as a Claude Code Plugin (with MCP server)

One-step install from GitHub (Claude Code 2.1.275 or later):

```text
/plugin install sigmasoftagents --marketplace shivajisigmasoft/sigmasoftagents
```

Or add the marketplace explicitly, then install:

```text
/plugin marketplace add shivajisigmasoft/sigmasoftagents
/plugin install sigmasoftagents@sigmasoftagents
```

For local development, point Claude Code at your clone:

```bash
git clone https://github.com/shivajisigmasoft/sigmasoftagents.git
claude --plugin-dir ./sigmasoftagents
```

### Option 2: Install as a Standalone Claude Skill (no MCP required)

The `skills/part-pricing-lookup/` folder is self-contained and only requires Python 3.10+ (standard library only).

* **Claude Code (personal / global skill):**

  ```bash
  cp -r skills/part-pricing-lookup ~/.claude/skills/
  ```

* **Claude Code (project skill):**

  ```bash
  mkdir -p .claude/skills
  cp -r skills/part-pricing-lookup .claude/skills/
  ```

* **Claude.ai / Claude Desktop:** Zip the `skills/part-pricing-lookup` folder and upload it in Settings / Plugins:

  ```bash
  cd skills && zip -r ../part-pricing-lookup.zip part-pricing-lookup
  ```

---

## Configuration & Requirements

### API key (`CONCENTRIC_API_KEY`)

Provide your Concentric Silicon API key in any of these ways (see [`.env.example`](./.env.example)):

1. **Shell environment variable (recommended):**

   ```bash
   export CONCENTRIC_API_KEY=your-key-here
   ```

2. **Plugin MCP server `.env`:** `scripts/.env`
3. **Standalone skill `.env`:** `skills/part-pricing-lookup/.env` (or `skills/part-pricing-lookup/scripts/.env`, or pass `--env-file /path/to/.env`)

`.env` files are ignored by `.gitignore`. Never commit your API key.

### Additional requirement for Plugin/MCP mode

* **[uv](https://docs.astral.sh/uv/)** on your `PATH` (`curl -LsSf https://astral.sh/uv/install.sh | sh`).

  `.mcp.json` launches the server with `uv run --no-project --python >=3.10 --with mcp>=1.27,<2`, so no virtualenv or manual `pip install` is needed. Standalone skill mode does not require `uv` or any third-party packages.

---

## Usage

Ask about a part in plain language and include the exact MPN:

* *"What's the price and stock for 0603YC104KAT4A?"*
* *"Is GRM188R71H104KA93D available, and what's the lead time?"*
* *"Compare pricing for 0603YC104KAT4A and CL10B104KB8NNNC."*

Lookups are by exact MPN; the API does not support keyword search (e.g. "Acme resistors"). Responses can take several seconds.

### MCP tools (Plugin mode)

| Tool | Arguments | Returns |
| --- | --- | --- |
| `search_inventory` | `part` — an MPN | `{"results": [...]}` or `{"error": "..."}` |
| `check_filter_guardrails` | `filter_json` — a JSON object of filters | JSON string `{"valid": true/false, "reason": "..."}` |

### CLI script (Standalone skill mode)

```bash
# Look up one or more MPNs (up to 500)
python3 skills/part-pricing-lookup/scripts/lookup_part.py 0603YC104KAT4A
python3 skills/part-pricing-lookup/scripts/lookup_part.py 0603YC104KAT4A CL10B104KB8NNNC

# Validate filter parameters
python3 skills/part-pricing-lookup/scripts/lookup_part.py --check-filter '{"mpn": "0603YC104KAT4A"}'

# Optionally specify a .env file or HTTP timeout
python3 skills/part-pricing-lookup/scripts/lookup_part.py --env-file scripts/.env --timeout 30 0603YC104KAT4A
```

---

## Verifying the Install

In a Claude Code session:

1. **(Plugin mode)** Run `/mcp` and verify `parts-search` is **connected** with `search_inventory` and `check_filter_guardrails`.
2. Type `/part-pricing-lookup` and verify the skill appears in autocomplete.
3. Ask for a known part number and verify a pricing table is returned.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `parts-search` shows as failed in `/mcp` | Verify `uv` is on your `PATH` (`which uv`), then run `uv run --no-project --python '>=3.10' --with 'mcp>=1.27,<2' scripts/search_parts.py` from the plugin folder to inspect errors. For local dev, launch with `claude --plugin-dir .` so `${CLAUDE_PLUGIN_ROOT}` is set. |
| Lookups return `CONCENTRIC_API_KEY is not set` | Export `CONCENTRIC_API_KEY` or create `scripts/.env` / `skills/part-pricing-lookup/.env`, then reconnect the MCP server via `/mcp` or restart Claude Code. |
| Lookups return `HTTP 401` or `HTTP 403` | The API key is invalid or revoked. |

---

## Repository Structure

```text
sigmasoftagents/
├── .claude-plugin/
│   ├── plugin.json                     # Claude Code plugin manifest
│   └── marketplace.json                # GitHub marketplace catalog
├── .mcp.json                           # Registers the parts-search MCP server
├── .env.example                        # Template for CONCENTRIC_API_KEY
├── scripts/
│   ├── search_parts.py                 # Thin FastMCP server (reuses lookup_part.py)
│   └── .env                            # Local API key (gitignored, not committed)
├── skills/
│   └── part-pricing-lookup/            # Self-contained Agent Skill folder
│       ├── SKILL.md                    # Skill instructions (MCP + CLI fallback)
│       └── scripts/
│           └── lookup_part.py          # Zero-dependency CLI & shared lookup logic
├── icon.png
├── LICENSE
└── README.md
```

Validate before pushing to GitHub:

```bash
claude plugin validate .
```

---

## License

MIT — see [LICENSE](./LICENSE).
