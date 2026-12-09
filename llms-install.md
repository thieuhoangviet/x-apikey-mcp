# Cline One-Click Installation Guide (`x-apikey-mcp`)

Follow these exact steps to install and configure the official **X-APIKEY MCP Server** (`https://github.com/thieuhoangviet/x-apikey-mcp`) in Cline.

## Prerequisites

- Python `3.10+` installed (`python3 --version` or `python --version`). No third-party pip dependencies are required (100% Python standard library).
- An API key from **[https://x-apikey.com](https://x-apikey.com)** (`XAPIKEY_API_KEY` — self-serve Pay-As-You-Go starting from `~$1 USD`, `1 credit = 1,000 VND`, no monthly subscription lock-in).

## Option 1 — Zero-Install via `uvx` (Recommended if `uv` is installed)

Add the following entry to Cline's `cline_mcp_settings.json`:

```json
{
  "mcpServers": {
    "x-apikey": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/thieuhoangviet/x-apikey-mcp",
        "x-apikey-mcp"
      ],
      "env": {
        "XAPIKEY_API_KEY": "YOUR_XAPIKEY_API_KEY"
      }
    }
  }
}
```

## Option 2 — Clone & Run Directly with System Python (Works Everywhere)

1. Clone the repository into Cline's MCP servers directory:
   ```bash
   git clone https://github.com/thieuhoangviet/x-apikey-mcp.git
   cd x-apikey-mcp
   pip install -e .
   ```
2. Ask the user for their `XAPIKEY_API_KEY` (generated at `https://x-apikey.com`) and add this block to `cline_mcp_settings.json`:
   ```json
   {
     "mcpServers": {
       "x-apikey": {
         "command": "x-apikey-mcp",
         "args": [],
         "env": {
           "XAPIKEY_API_KEY": "YOUR_XAPIKEY_API_KEY"
         }
       }
     }
   }
   ```

## Verification

Call the keyless `xapikey_list_live_models` tool first — it requires no API key and returns the live active LLM, 4K Image, Embedding, and SystemOne models directly from `https://x-apikey.com/api/pricing`.
