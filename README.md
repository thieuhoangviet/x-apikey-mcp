# X-APIKEY MCP Server (`x-apikey-mcp`)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-thieuhoangviet-x-apikey-mcp-c0db003d/badge.svg)](https://www.tensorblock.co/mcp/servers/github-thieuhoangviet-x-apikey-mcp-c0db003d)
[![Listed in Awesome MCP Servers](https://sagargupta.online/awesome-mcp-servers/badge.svg)](https://github.com/Sagargupta16/awesome-mcp-servers)


[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![MCP Spec](https://img.shields.io/badge/MCP-2024--11--05%20%7C%202025--03--26-00A67E.svg)](https://modelcontextprotocol.io/)
[![X-APIKEY Gateway](https://img.shields.io/badge/Gateway-x--apikey.com-FF6B00.svg)](https://x-apikey.com)
[![Sync Live Catalog](https://github.com/thieuhoangviet/x-apikey-mcp/actions/workflows/sync-live-catalog.yml/badge.svg)](https://github.com/thieuhoangviet/x-apikey-mcp/actions/workflows/sync-live-catalog.yml)

<a href="https://glama.ai/mcp/servers/@thieuhoangviet/x-apikey-mcp">
  <img width="380" height="200" src="https://glama.ai/mcp/servers/@thieuhoangviet/x-apikey-mcp/badge" alt="X-APIKEY MCP Server" />
</a>

> **Official Model Context Protocol (MCP) Server for [X-APIKEY (`https://x-apikey.com`)](https://x-apikey.com)** — connect Claude Desktop, Claude Code, Cursor, Cline, and Google Antigravity to **unified OpenAI-compatible LLMs, 4K Image Generation, XVoice Studio TTS, ComfyUI Cloud Proxy, and an 850+ SKU B2B Digital Catalog** through a single **zero-dependency** Python package and one Pay-As-You-Go API key.

- **Glama Directory Listing:** [https://glama.ai/mcp/servers/@thieuhoangviet/x-apikey-mcp](https://glama.ai/mcp/servers/@thieuhoangviet/x-apikey-mcp)
- **Gateway Homepage & Dashboard:** [https://x-apikey.com](https://x-apikey.com)
- **OpenAI-Compatible Base URL:** `https://api.x-apikey.com/v1`

---

## Why `x-apikey-mcp`?

- **100% Pure Python Standard Library (`dependencies = []`):** Installs in under a second via `uvx` or `pip` with zero third-party dependency conflicts on Windows, macOS, and Linux.
- **Universal MCP Stdio Framing:** Supports both newline-delimited JSON-RPC 2.0 (`2024-11-05` / `2025-03-26`) and `Content-Length` header framing out of the box.
- **Always-Live Model Discovery:** Queries real-time active models and VND/USD token pricing directly from `https://x-apikey.com/api/pricing` (backed by a bundled snapshot refreshed every 6 hours via GitHub Actions).
- **Multimodal Production Stack:** Chat/Reasoning LLMs, 4K Image Generation (`gpt-2.6-flare-4k`, `gpt-2.6-sunburst-4k`), XVoice Studio neural speech synthesis (`.mp3`), and live B2B storefront catalog search.
- **Transparent Self-Serve Pay-As-You-Go Billing:** Start from **`~$1 USD`** (`1 credit = 1,000 VND`), zero monthly subscription lock-in, and **100% automatic credit refund** on upstream failure.
- **Daily Free Token:** Daily check-in at **[https://x-apikey.com/free-token](https://x-apikey.com/free-token)** (solve Captcha) unlocks the daily free token quota for `deepseek-v4.1-flash-1017` and `hy4-flash` — **100 requests/day**, **3,000,000 tokens/model/day** (resets `00:00 UTC+7`); invite friends for `+50 requests` and `+2,000,000 tokens` per successful invite. Use the auto-issued credential displayed on that page (`https://api.x-apikey.com/v1`).

---

## Included MCP Tools (5 Tools)

| Tool Name | Auth Required | Live Endpoint | Description |
| :--- | :---: | :--- | :--- |
| `xapikey_list_live_models` | Optional | `GET https://x-apikey.com/api/pricing` | Fetch active models and real-time VND/USD pricing filtered by `all`, `chat`, `image`, `embedding`, or `decision`. |
| `xapikey_chat_completion` | `XAPIKEY_API_KEY` | `POST https://api.x-apikey.com/v1/chat/completions` | Execute chat/reasoning completions; defaults to the lowest-cost live recommended chat model when `model` is omitted. |
| `xapikey_generate_image` | `XAPIKEY_API_KEY` | `POST https://api.x-apikey.com/v1/images/generations` | Generate standard or 4K artwork (`gpt-2.6-flare-4k`, `gpt-2.6-sunburst-4k`) and optionally save directly to `output_path`. |
| `xapikey_xvoice_tts` | `XAPIKEY_API_KEY` | `POST https://x-apikey.com/api/xvoice/tts` | Synthesize natural voice narration via XVoice Studio, decode `data.audio_base64`, and save a ready-to-play `.mp3` file. |
| `xapikey_search_digital_catalog` | Optional | `GET https://x-apikey.com/storefront/api/catalog` | Search 850+ B2B digital products, creative software tools, and ComfyUI workflow bundles. |

---

## Quick Installation & Client Setup

Get your Self-serve Pay-As-You-Go API key at **[https://x-apikey.com](https://x-apikey.com)** (top-up starting from `~$1 USD`, `1 credit = 1,000 VND`).

### Option A: Zero-Install via `uvx` (Recommended)

```bash
uvx --from git+https://github.com/thieuhoangviet/x-apikey-mcp x-apikey-mcp --version
```

### Option B: Standard `pip` Install

```bash
pip install git+https://github.com/thieuhoangviet/x-apikey-mcp.git
x-apikey-mcp --version
```

---

### 1. Claude Desktop (`claude_desktop_config.json`)

Add to `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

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

### 2. Claude Code (CLI)

```bash
claude mcp add x-apikey -e XAPIKEY_API_KEY=YOUR_XAPIKEY_API_KEY -- uvx --from git+https://github.com/thieuhoangviet/x-apikey-mcp x-apikey-mcp
```

### 3. Cursor (`.cursor/mcp.json`)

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

### 4. Cline (`cline_mcp_settings.json`)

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
      },
      "disabled": false,
      "autoApprove": [
        "xapikey_list_live_models",
        "xapikey_search_digital_catalog"
      ]
    }
  }
}
```

### 5. Google Antigravity (`mcp_config.json`)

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
*(After installing once via `pip install git+https://github.com/thieuhoangviet/x-apikey-mcp.git`, or use the `uvx` command above.)*

---

## Live X-APIKEY Model & Pricing Catalog (Auto-Synced Every 6 Hours)

<!-- LIVE_XAPIKEY_CATALOG_START -->
**Live Sync (UTC):** `2027-01-02T03:25:22Z` · **Gateway Base URL:** `https://api.x-apikey.com/v1`  
**Billing Policy:** Self-serve Pay-As-You-Go starting from ~$1 USD (1 credit = 1,000 VND), no monthly lock-in, 100% auto-refund on upstream failure.  
**Exchange Reference:** `1 credit = 1,000 VND` · `1 USD ≈ 26,000 VND`  
**Daily Free Token:** Daily check-in at https://x-apikey.com/free-token unlocks quota for `deepseek-v4.1-flash-1017` & `hy4-flash` (100 requests/day, 3,000,000 tokens/model/day, resets 00:00 UTC+7; invite bonus +50 requests and +2,000,000 tokens per successful invite).

### Active Token-Metered Models (Chat / Embedding / Decision)

| Model ID | Category | Vendor | Context | Input ($/1M) | Output ($/1M) | Cache Read ($/1M) | Input (VND/1M) | Output (VND/1M) |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `deepseek-v4-pro` | chat | DeepSeek | 1,048,576 | $0.3300 | $0.9900 | $0.0110 | 8,580 | 25,740 |
| `deepseek-v4-pro-0813` | chat | DeepSeek | 1,048,576 | $0.3300 | $0.9900 | $0.0110 | 8,580 | 25,740 |
| `deepseek-v4.1-flash-1017` | chat | DeepSeek | 1,048,576 | $0.0300 | $0.1200 | $0.0006 | 780 | 3,120 |
| `deepseek-v4.1-flash-1214` | chat | DeepSeek | 1,048,576 | $0.0300 | $0.1200 | $0.0006 | 780 | 3,120 |
| `deepseek-v4.1-flash-1214-jb` | chat | DeepSeek | 1,048,576 | $0.0360 | $0.1440 | $0.0007 | 936 | 3,744 |
| `deepseek-v4.1-flash-1214-uncensored` | chat | DeepSeek | 1,048,576 | $0.3000 | $1.2000 | $0.0060 | 7,800 | 31,200 |
| `deepseek-v4.1-flash-uncensored` | chat | DeepSeek | 1,048,576 | $0.4400 | $1.3200 | $0.0140 | 11,440 | 34,320 |
| `glm-5.3` | chat | Zhipu | 1,048,576 | $0.2800 | $0.8800 | $0.0520 | 7,280 | 22,880 |
| `glm-5.3-flash` | chat | Zhipu | 1,048,576 | $0.0450 | $0.1800 | $0.0090 | 1,170 | 4,680 |
| `glm-5.3-flash-jb` | chat | Unknown | 1,048,576 | $0.0450 | $0.1800 | $0.0090 | 1,170 | 4,680 |
| `glm-5.4` | chat | Zhipu | 1,048,576 | $0.3500 | $1.1000 | $0.0650 | 9,100 | 28,600 |
| `glm-5.4-jb` | chat | Unknown | 1,048,576 | $0.3500 | $1.1000 | $0.0650 | 9,100 | 28,600 |
| `gpt-6-astra` | chat | OpenAI | 1,048,576 | $0.4000 | $2.0000 | $0.0400 | 10,400 | 52,000 |
| `gpt-6-luna` | chat | OpenAI | 1,048,576 | $0.0200 | $0.1000 | $0.0020 | 520 | 2,600 |
| `gpt-6.1-sol` | chat | OpenAI | 1,048,576 | $0.1200 | $0.6000 | $0.0060 | 3,120 | 15,600 |
| `gpt-6.1-sol-jb` | chat | OpenAI | 1,048,576 | $0.1300 | $0.6500 | $0.0065 | 3,380 | 16,900 |
| `gpt-6.1-terra` | chat | OpenAI | 1,048,576 | $0.0600 | $0.3000 | $0.0030 | 1,560 | 7,800 |
| `gpt-6.2-astra` | chat | OpenAI | 1,048,576 | $0.3200 | $1.6000 | $0.0160 | 8,320 | 41,600 |
| `gpt-6.2-sol` | chat | OpenAI | 1,048,576 | $0.1200 | $0.6000 | $0.0060 | 3,120 | 15,600 |
| `gpt-6.3-astra` | chat | OpenAI | 1,048,576 | $0.3200 | $1.6000 | $0.0160 | 8,320 | 41,600 |
| `gpt-6.3-astra-jb` | chat | OpenAI | 1,048,576 | $0.3500 | $1.7600 | $0.0176 | 9,100 | 45,760 |
| `grok-video-3-720p` | chat | Anthropic | 8,000 | $0.1000 | $0.1000 | $0.1000 | 2,600 | 2,600 |
| `jev-1.13` | decision | Jev | 64,000 | $0.0420 | $0.0000 | $0.0000 | 1,092 | 0 |
| `jev-1.14` | decision | Jev | 64,000 | $0.0420 | $0.0000 | $0.0000 | 1,092 | 0 |
| `jev-1.16` | chat | Unknown | - | $0.0420 | $0.0000 | $0.0000 | 1,092 | 0 |
| `kimi-k3.1-pro` | chat | Moonshot | 1,048,576 | $0.6000 | $3.0000 | $0.0600 | 15,600 | 78,000 |
| `kimi-k3.2-flash` | chat | Unknown | 1,048,576 | $0.0900 | $0.3600 | $0.0018 | 2,340 | 9,360 |
| `kling-o1-1080p` | chat | Anthropic | 8,000 | $0.1400 | $0.1400 | $0.1400 | 3,640 | 3,640 |
| `kling-v3.0-pro-1080p` | chat | Anthropic | 8,000 | $0.3692 | $0.3692 | $0.3692 | 9,600 | 9,600 |
| `lipsync-studio-1080p` | chat | Anthropic | 8,000 | $0.1600 | $0.1600 | $0.1600 | 4,160 | 4,160 |
| `lipsync-studio-960p` | chat | Anthropic | 8,000 | $0.1600 | $0.1600 | $0.1600 | 4,160 | 4,160 |
| `ltx-2.3-1080p` | chat | Anthropic | 8,000 | $0.2080 | $0.2080 | $0.2080 | 5,408 | 5,408 |
| `magi-2-1080p` | chat | Anthropic | 8,000 | $0.2600 | $0.2600 | $0.2600 | 6,760 | 6,760 |
| `minimax-h3-1080p` | chat | Anthropic | 8,000 | $204.2553 | $204.2553 | $204.2553 | 5,310,638 | 5,310,638 |
| `minimax-h3-2k` | chat | Anthropic | 8,000 | $204.2553 | $204.2553 | $204.2553 | 5,310,638 | 5,310,638 |
| `minimax-h3-768p` | chat | Anthropic | 8,000 | $204.2553 | $204.2553 | $204.2553 | 5,310,638 | 5,310,638 |
| `minimax-m3.1-flash` | chat | MiniMax | 1,048,576 | $0.0450 | $0.1800 | $0.0045 | 1,170 | 4,680 |
| `minimax-m4` | chat | MiniMax | 1,048,576 | $0.3200 | $1.2400 | $0.0200 | 8,320 | 32,240 |
| `pixverse-v6-1080p` | chat | Anthropic | 8,000 | $0.1000 | $0.1000 | $0.1000 | 2,600 | 2,600 |
| `pixverse-v6-720p` | chat | Anthropic | 8,000 | $0.1000 | $0.1000 | $0.1000 | 2,600 | 2,600 |
| `qwen3.8-flash` | chat | Alibaba | 1,048,576 | $0.0960 | $0.2820 | $0.0096 | 2,496 | 7,332 |
| `qwen4-max` | chat | Alibaba | 1,048,576 | $0.4500 | $1.3500 | $0.0225 | 11,700 | 35,100 |
| `seedance-2.0-fast-1080p` | chat | Anthropic | 8,000 | $0.1200 | $0.1200 | $0.1200 | 3,120 | 3,120 |
| `seedance-2.0-fast-480p` | chat | Anthropic | 8,000 | $0.1200 | $0.1200 | $0.1200 | 3,120 | 3,120 |
| `seedance-2.0-fast-720p` | chat | Anthropic | 8,000 | $0.1200 | $0.1200 | $0.1200 | 3,120 | 3,120 |
| `text-embedding-3-large` | embedding | OpenAI | 8,192 | $0.1300 | $0.0000 | $0.0000 | 3,380 | 0 |
| `text-embedding-3-small` | embedding | OpenAI | 8,192 | $0.0200 | $0.0000 | $0.0000 | 520 | 0 |
| `video-magi-2-1080p` | chat | Anthropic | 8,000 | $0.1846 | $0.1846 | $0.1846 | 4,800 | 4,800 |
| `video-magi-2-ultra-i2v-1080p` | chat | Anthropic | 8,000 | $0.2308 | $0.2308 | $0.2308 | 6,000 | 6,000 |
| `wan-2.2-1080p` | chat | Anthropic | 8,000 | $0.1800 | $0.1800 | $0.1800 | 4,680 | 4,680 |
| `xmusic-plus` | chat | Anthropic | 8,000 | $0.0013 | $0.0013 | $0.0013 | 33 | 33 |
| `xmusic-pro` | chat | Anthropic | 8,000 | $0.0051 | $0.0051 | $0.0051 | 133 | 133 |
| `xvoice-plus` | chat | Anthropic | 8,000 | $0.0600 | $0.0600 | $0.0600 | 1,560 | 1,560 |
| `xvoice-pro` | chat | Anthropic | 8,000 | $0.1600 | $0.1600 | $0.1600 | 4,160 | 4,160 |
| `xvoice-pro-flash` | chat | Anthropic | 8,000 | $0.0800 | $0.0800 | $0.0800 | 2,080 | 2,080 |
| `xvoice-standard` | chat | Anthropic | 8,000 | $0.0300 | $0.0300 | $0.0300 | 780 | 780 |

### Active Per-Request Image Models

| Model ID | Vendor | 4K | Price ($/req) | Price (VND/req) |
| :--- | :--- | :---: | ---: | ---: |
| `f-2-dev-1080p` | Anthropic | Standard | $0.0400 | 1,040 |
| `flux.1-kontext-1080p` | Anthropic | Standard | $0.0400 | 1,040 |
| `gpt-2.6-flare` | OpenAI | Standard | $0.0038 | 99 |
| `gpt-2.6-flare-4k` | OpenAI | Yes | $0.0112 | 290 |
| `gpt-2.6-sunburst` | OpenAI | Standard | $0.0048 | 125 |
| `gpt-2.6-sunburst-4k` | OpenAI | Yes | $0.0123 | 320 |
| `jimeng-4.6-4k` | Anthropic | Yes | $0.0500 | 1,300 |
| `qwen-image-3.0-pro-2k` | Anthropic | Standard | $0.0300 | 780 |
| `rh-image-g2-4k` | Anthropic | Yes | $0.0400 | 1,040 |
| `seedream-v5-pro-2k` | Anthropic | Standard | $0.0400 | 1,040 |
| `z-image-turbo-1080p` | Anthropic | Standard | $0.0200 | 520 |

### Unified Multimodal Capabilities

- **Total Active Models:** `67` (Recommended low-cost chat: `xmusic-plus`, 4K image: `gpt-2.6-flare-4k`)
- **XVoice Studio (`studio` tier):** `$0.000243/credit (~6.32 VND/credit)` at `https://x-apikey.com/api/xvoice/tts` — enabled: `dialogue`, `dubbing`, `history`, `isolator`, `ivc`, `music`, `pronunciation_dictionaries`, `sfx`, `sts`, `stt`, `stt_realtime`, `tts`, `voice_changer`, `voice_design`, `voices`
- **ComfyUI Cloud Proxy:** `https://api.x-apikey.com/v1/xcomfy` (`6` workflow bundles)
- **Digital Storefront:** `944` active SKUs across `38` categories
<!-- LIVE_XAPIKEY_CATALOG_END -->

---

## Hướng dẫn Tiếng Việt (Dành cho Lập trình viên Việt Nam)

**`x-apikey-mcp`** là MCP Server chính thức kết nối trực tiếp hệ sinh thái **[X-APIKEY (`https://x-apikey.com`)](https://x-apikey.com)** vào mọi trình soạn thảo và tác nhân AI hỗ trợ chuẩn Model Context Protocol (Claude Desktop, Claude Code, Cursor, Cline, Antigravity).

### Điểm nổi bật

1. **0 phụ thuộc ngoài (`100% Python stdlib`):** Cài đặt tức thì bằng `uvx` hoặc `pip install`, không bao giờ xung đột thư viện.
2. **1 API Key duy nhất cho toàn bộ Multimodal:**
   - Gọi đầy đủ các dòng LLM/Reasoning tương thích chuẩn OpenAI qua `https://api.x-apikey.com/v1/chat/completions`.
   - Sinh ảnh chuẩn & ảnh độ phân giải **4K** (`gpt-2.6-flare-4k`, `gpt-2.6-sunburst-4k`) lưu thẳng ra ổ cứng.
   - Lồng tiếng tự nhiên **XVoice Studio** (`https://x-apikey.com/api/xvoice/tts`) xuất trực tiếp file `.mp3`.
   - Tra cứu tức thì danh mục **850+ sản phẩm số B2B & workflow ComfyUI** từ Storefront.
3. **Cơ chế thanh toán minh bạch (Self-serve Pay-As-You-Go):**
   - Nạp chủ động theo nhu cầu thực tế khởi điểm chỉ từ **`~$1 USD`** (`1 credit = 1.000 VNĐ`).
   - Không khóa gói thuê bao tháng, dùng bao nhiêu trả bấy nhiêu theo đơn giá token/request niêm yết trực tiếp.
   - **Tự động hoàn 100% credit** khi request gặp lỗi từ phía upstream.

### Cập nhật bảng giá tự động

Repository này được tích hợp GitHub Actions (`.github/workflows/sync-live-catalog.yml`) tự động quét các JSON endpoint công khai của `https://x-apikey.com` mỗi **6 giờ** để cập nhật `catalog/live_snapshot.json` và bảng giá trực tiếp ngay trong `README.md`. Bạn cũng có thể chạy thủ công bất cứ lúc nào:

```bash
python scripts/sync_live_catalog.py
```

---

## Environment Variables

| Variable | Required | Default | Description |
| :--- | :---: | :--- | :--- |
| `XAPIKEY_API_KEY` | For generation tools | *(none)* | Your Self-serve Pay-As-You-Go API key from [https://x-apikey.com](https://x-apikey.com). |
| `XAPIKEY_BASE_URL` | Optional | `https://api.x-apikey.com/v1` | Override the OpenAI-compatible gateway base URL if using a custom enterprise proxy. |

---

## License

Released under the [MIT License](LICENSE).
