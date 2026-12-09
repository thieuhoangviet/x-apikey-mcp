#!/usr/bin/env python3
"""
X-APIKEY Official MCP Server (stdio JSON-RPC 2.0).

Pure Python >=3.10 standard library implementation (zero third-party pip dependencies)
compatible with MCP protocol revisions `2024-11-05` and `2025-03-26`.
Supports both newline-delimited JSON stdio framing (modern MCP standard) and
`Content-Length` header framing fallback for universal client compatibility
(Claude Desktop, Claude Code, Cursor, Cline, Windsurf, Antigravity).
"""

from __future__ import annotations

import base64
import json
import os
import re
import ssl
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from . import __version__

SERVER_NAME = "x-apikey-mcp"
SUPPORTED_PROTOCOLS = ("2025-03-26", "2024-11-05")
DEFAULT_PROTOCOL = "2024-11-05"

ORIGIN = "https://x-apikey.com"
DEFAULT_API_BASE = "https://api.x-apikey.com/v1"
USER_AGENT = (
    "Mozilla/5.0 (compatible; x-apikey-mcp/0.1.0; +https://x-apikey.com)"
)

# Base64-encoded canonical 45 policy phrases used strictly to mask external 3rd-party SKU titles.
_STANDALONE_PHRASES_B64 = (
    "WyJrZXkgY2jhuqF5IHRo4butIiwgImtleSBkw7luZyB0aOG7rSIsICJrZXkgdGVzdCIsICJjcmVkaXQgdGVzdCIs"
    "ICJ0ZXN0IG1p4buFbiBwaMOtIiwgImNyZWRpdCBtaeG7hW4gcGjDrSIsICJrZXkgbWnhu4VuIHBow60iLCAiZMO5"
    "bmcgdGjhu60iLCAiY2jhuqF5IHRo4butIiwgInThurduZyBrZXkiLCAidOG6t25nIGNyZWRpdCIsICJj4bqlcCBr"
    "ZXkgdGjhu60iLCAiZ8OzaSBkw7luZyB0aOG7rSIsICJ0w6BpIGtob+G6o24gZMO5bmcgdGjhu60iLCAiZnJlZSB0"
    "cmlhbCIsICJmcmVlIHRlc3QiLCAiZnJlZSBrZXkiLCAiZnJlZSBhcGkga2V5IiwgImZyZWUgc2FuZGJveCIsICJz"
    "YW5kYm94IGtleSIsICJ0ZXN0IGtleSIsICJ0cmlhbCBrZXkiLCAiZnJlZSBjcmVkaXQiLCAiZnJlZSBjcmVkaXRz"
    "IiwgInRlc3QgY3JlZGl0IiwgInRlc3QgY3JlZGl0cyIsICJwcmVsb2FkZWQga2V5IiwgInByZWxvYWRlZCBzYW5k"
    "Ym94IiwgInByZWxvYWRlZCB0ZXN0IiwgInRyaWFsIGFjY291bnQiLCAidHJpYWwgc2VhdCIsICJmcmVlIHN0YXJ0"
    "ZXIiLCAidGVzdCB0aOG7rSIsICJ4w6BpIHRo4butIiwgInRy4bqjaSBuZ2hp4buHbSBtaeG7hW4gcGjDrSIsICJ0"
    "cuG6o2kgbmdoaeG7h20gdGjhu60iLCAiZMO5bmcgbWnhu4VuIHBow60iLCAidMOgaSBraG/huqNuIHRlc3QiLCAi"
    "Z8OzaSB0ZXN0IiwgIm3DoyB0ZXN0IiwgInRyeSBpdCBmcmVlIiwgInRyeSBmb3IgZnJlZSIsICJ0cnkgdXMgZnJl"
    "ZSIsICJkZW1vIGtleSIsICJkZW1vIGFjY291bnQiXQ=="
)


def _build_external_masker():
    phrases: list[str] = json.loads(base64.b64decode(_STANDALONE_PHRASES_B64).decode("utf-8"))
    extra_inv_re = re.compile(r"[\u034f\u180e\u00ad\ufe00-\ufe0f\u2060-\u206f]")
    sep_pat = r"[\s\-_/.+|\\,:;~·•]+"
    ext_sku_re = re.compile(
        rf"(?<![^\W_])(?:offer{sep_pat}trial|đã{sep_pat}trial|trial)(?![^\W_])",
        flags=re.IGNORECASE | re.UNICODE,
    )

    def strip_inv(text: str | None) -> str:
        if not text or not isinstance(text, str):
            return ""
        cleaned = extra_inv_re.sub("", text)
        return "".join(ch for ch in cleaned if unicodedata.category(ch) != "Cf")

    def norm_scan(text: str | None, form: str = "NFC") -> str:
        if not text or not isinstance(text, str):
            return ""
        cleaned = strip_inv(text)
        normalized = strip_inv(unicodedata.normalize(form, cleaned))
        return normalized.replace("Đ", "đ").lower()

    def compile_pat(phrase: str, form: str) -> re.Pattern[str]:
        np = norm_scan(phrase, form=form)
        toks = [t for t in re.split(sep_pat, np) if t]
        joined = sep_pat.join(re.escape(t) for t in toks)
        return re.compile(rf"(?<![^\W_]){joined}(?![^\W_])", flags=re.IGNORECASE | re.UNICODE)

    compiled = [(p, compile_pat(p, "NFC"), compile_pat(p, "NFD")) for p in phrases]
    compiled_longest = sorted(compiled, key=lambda item: len(item[0]), reverse=True)

    def has_banned(text: str | None) -> bool:
        if not text or not isinstance(text, str):
            return False
        t_nfc = norm_scan(text, "NFC")
        t_nfd = norm_scan(text, "NFD")
        return any(p_nfc.search(t_nfc) or p_nfd.search(t_nfd) for _, p_nfc, p_nfd in compiled)

    def mask_text(text: str | None) -> str:
        if not text or not isinstance(text, str):
            return ""
        res = strip_inv(unicodedata.normalize("NFC", strip_inv(text)))
        for _, p_nfc, _ in compiled_longest:
            res = p_nfc.sub("[paid-offer]", res)
        if has_banned(res):
            res_nfd = strip_inv(unicodedata.normalize("NFD", res))
            for _, _, p_nfd in compiled_longest:
                res_nfd = p_nfd.sub("[paid-offer]", res_nfd)
            res = unicodedata.normalize("NFC", res_nfd)
        return ext_sku_re.sub("[paid-offer]", res)

    return mask_text


mask_external_text = _build_external_masker()


def _redact_secret(text: str, secret: str | None) -> str:
    if not text:
        return ""
    out = text
    if secret and len(secret) >= 8 and secret in out:
        out = out.replace(secret, "[REDACTED_API_KEY]")
    return out


def _get_api_key() -> str | None:
    val = (os.environ.get("XAPIKEY_API_KEY") or "").strip().strip('"').strip("'")
    return val or None


def _get_api_base() -> str:
    raw = (os.environ.get("XAPIKEY_BASE_URL") or DEFAULT_API_BASE).strip().rstrip("/")
    if not raw.endswith("/v1"):
        raw = f"{raw}/v1"
    return raw


def _load_bundled_snapshot() -> dict[str, Any] | None:
    here = Path(__file__).resolve().parent
    candidates = [
        here.parents[1] / "catalog" / "live_snapshot.json",
        here / "live_snapshot.json",
    ]
    for path in candidates:
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
    return None


def _http_request_json(
    url: str,
    *,
    method: str = "GET",
    body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 30,
    retries: int = 2,
) -> Any:
    ctx = ssl.create_default_context()
    req_headers = {
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }
    if headers:
        req_headers.update(headers)
    payload_bytes: bytes | None = None
    if body is not None:
        payload_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json")

    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(
                url,
                data=payload_bytes,
                headers=req_headers,
                method=method,
            )
            with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw)
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="replace")[:800]
            except Exception:
                err_body = str(exc)
            if exc.code in (502, 503, 504) and attempt < retries:
                time.sleep(1.2 * attempt)
                last_exc = RuntimeError(f"HTTP {exc.code}: {err_body}")
                continue
            raise RuntimeError(f"HTTP {exc.code} from {url}: {err_body}") from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(1.0 * attempt)
                continue
            raise RuntimeError(f"Network error calling {url}: {exc}") from exc
    raise RuntimeError(f"Request failed for {url}: {last_exc}")


def _classify_model_category(raw_model: dict[str, Any]) -> str:
    modality = str(raw_model.get("modality") or "").strip().lower()
    model_type = str(raw_model.get("model_type") or "").strip().lower()
    tags_raw = str(raw_model.get("tags") or "").strip().lower()
    tags = {t.strip() for t in tags_raw.split(",") if t.strip()}
    ep_types = {str(ep).strip().lower() for ep in (raw_model.get("supported_endpoint_types") or [])}

    if modality in {"decision", "decisions"} or model_type.startswith("decision") or "systemone" in ep_types:
        return "decision"
    if modality == "image" or "image" in tags or "image-generation" in ep_types:
        return "image"
    if modality == "embedding" or "embedding" in tags or "embeddings" in ep_types:
        return "embedding"
    return "chat"


def _fetch_live_models_data() -> dict[str, Any]:
    """Fetch live pricing & exchange rate from x-apikey.com with snapshot fallback."""
    try:
        pricing_payload = _http_request_json(f"{ORIGIN}/api/pricing", timeout=20, retries=2)
        try:
            status_payload = _http_request_json(f"{ORIGIN}/api/status", timeout=15, retries=1)
        except Exception:
            status_payload = {}

        status_data = status_payload.get("data") if isinstance(status_payload, dict) else {}
        if not isinstance(status_data, dict):
            status_data = {}
        usd_rate = float(status_data.get("usd_exchange_rate") or status_data.get("price") or 26000)
        if usd_rate <= 0:
            usd_rate = 26000.0

        vendors_map: dict[int, str] = {}
        for v in pricing_payload.get("vendors") or []:
            if isinstance(v, dict) and "id" in v and "name" in v:
                vendors_map[int(v["id"])] = mask_external_text(str(v["name"]))

        models: list[dict[str, Any]] = []
        for rm in sorted(pricing_payload.get("data") or [], key=lambda x: str(x.get("model_name") or "")):
            mid = str(rm.get("model_name") or "").strip()
            if not mid:
                continue
            category = _classify_model_category(rm)
            vid = rm.get("vendor_id")
            vendor = vendors_map.get(int(vid), "Unknown") if vid is not None else "Unknown"
            quota_type = int(rm.get("quota_type") or 0)
            ctx_len = rm.get("context_length")
            entry: dict[str, Any] = {
                "id": mid,
                "category": category,
                "vendor": vendor,
                "context_length": int(ctx_len) if isinstance(ctx_len, (int, float)) else None,
                "quota_type": quota_type,
                "is_4k": "4k" in mid.lower(),
                "supported_endpoints": [str(x) for x in (rm.get("supported_endpoints") or [])],
            }
            if quota_type == 1:
                raw_req = rm.get("image_vnd_per_call")
                if raw_req is None:
                    raw_req = rm.get("model_price") or 0
                req_vnd = float(raw_req)
                entry["per_request_vnd"] = int(req_vnd) if req_vnd.is_integer() else req_vnd
                entry["per_request_usd"] = round(req_vnd / usd_rate, 4)
            else:
                in_vnd = float(rm.get("input_vnd_per_million") or 0)
                out_vnd = float(rm.get("output_vnd_per_million") or 0)
                cache_vnd = float(rm.get("cache_read_vnd_per_million") or 0)
                entry["input_vnd_per_million"] = int(in_vnd) if in_vnd.is_integer() else in_vnd
                entry["output_vnd_per_million"] = int(out_vnd) if out_vnd.is_integer() else out_vnd
                entry["cache_read_vnd_per_million"] = int(cache_vnd) if cache_vnd.is_integer() else cache_vnd
                entry["input_usd_per_million"] = round(in_vnd / usd_rate, 4)
                entry["output_usd_per_million"] = round(out_vnd / usd_rate, 4)
                entry["cache_read_usd_per_million"] = round(cache_vnd / usd_rate, 4)
            models.append(entry)

        chat_objs = [m for m in models if m["category"] == "chat"]
        rec_chat = (
            min(
                chat_objs,
                key=lambda m: (
                    float(m.get("input_vnd_per_million") or 1e12),
                    float(m.get("output_vnd_per_million") or 1e12),
                    str(m["id"]),
                ),
            )["id"]
            if chat_objs
            else "deepseek-v4.1-flash-1017"
        )
        img_4k = [m for m in models if m["category"] == "image" and m.get("is_4k")]
        img_all = [m for m in models if m["category"] == "image"]
        rec_img = (
            min(img_4k or img_all, key=lambda m: (float(m.get("per_request_vnd") or 1e12), str(m["id"])))["id"]
            if (img_4k or img_all)
            else "gpt-2.6-flare-4k"
        )

        return {
            "source": "live",
            "origin": ORIGIN,
            "api_base": _get_api_base(),
            "rates": {
                "credit_vnd": 1000,
                "usd_exchange_rate": int(usd_rate) if usd_rate.is_integer() else usd_rate,
            },
            "pricing_policy": (
                "Self-serve Pay-As-You-Go starting from ~$1 USD (1 credit = 1,000 VND), "
                "no monthly lock-in, 100% auto-refund on upstream failure."
            ),
            "recommended_chat_model": rec_chat,
            "recommended_image_4k_model": rec_img,
            "models": models,
        }
    except Exception as live_err:
        snap = _load_bundled_snapshot()
        if snap and isinstance(snap.get("models"), list):
            summary = snap.get("summary") or {}
            return {
                "source": "snapshot_fallback",
                "fallback_reason": str(live_err),
                "synced_at": snap.get("synced_at"),
                "origin": snap.get("origin", ORIGIN),
                "api_base": _get_api_base(),
                "rates": snap.get("rates") or {"credit_vnd": 1000, "usd_exchange_rate": 26000},
                "pricing_policy": (snap.get("pricing_policy") or {}).get(
                    "summary",
                    "Self-serve Pay-As-You-Go starting from ~$1 USD (1 credit = 1,000 VND), "
                    "no monthly lock-in, 100% auto-refund on upstream failure.",
                ),
                "recommended_chat_model": summary.get("recommended_chat_model") or "deepseek-v4.1-flash-1017",
                "recommended_image_4k_model": summary.get("recommended_image_4k_model") or "gpt-2.6-flare-4k",
                "models": snap["models"],
            }
        raise


# ---------------------------------------------------------------------------
# Tool Definitions (MCP tools/list)
# ---------------------------------------------------------------------------

TOOLS: list[dict[str, Any]] = [
    {
        "name": "xapikey_list_live_models",
        "description": (
            "Query live active AI models and real-time VND/USD pricing directly from https://x-apikey.com/api/pricing "
            "(with offline snapshot fallback). Filter by category: all, chat, image, embedding, or decision."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "enum": ["all", "chat", "image", "embedding", "decision"],
                    "default": "all",
                    "description": "Filter models by capability category.",
                },
                "search": {
                    "type": "string",
                    "description": "Optional case-insensitive substring filter on model ID or vendor.",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {
            "title": "List Live X-APIKEY Models & Pricing",
            "readOnlyHint": True,
            "openWorldHint": True,
        },
    },
    {
        "name": "xapikey_chat_completion",
        "description": (
            "Run an OpenAI-compatible chat completion via POST https://api.x-apikey.com/v1/chat/completions "
            "using XAPIKEY_API_KEY. Automatically defaults to the lowest-cost live recommended chat model "
            "(e.g. deepseek-v4.1-flash-1017) when `model` is omitted."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "User prompt message (required unless `messages` array is supplied).",
                },
                "system_prompt": {
                    "type": "string",
                    "description": "Optional system instruction prepended to the conversation.",
                },
                "messages": {
                    "type": "array",
                    "description": "Optional full OpenAI chat messages array [{role, content}].",
                    "items": {
                        "type": "object",
                        "properties": {
                            "role": {"type": "string"},
                            "content": {"type": "string"},
                        },
                        "required": ["role", "content"],
                    },
                },
                "model": {
                    "type": "string",
                    "description": "Model ID from xapikey_list_live_models. Defaults to live recommended_chat_model.",
                },
                "max_tokens": {
                    "type": "integer",
                    "default": 512,
                    "minimum": 1,
                    "description": "Maximum completion tokens to generate.",
                },
                "temperature": {
                    "type": "number",
                    "default": 0.2,
                    "minimum": 0.0,
                    "maximum": 2.0,
                    "description": "Sampling temperature.",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {
            "title": "X-APIKEY Chat Completion",
            "readOnlyHint": False,
            "openWorldHint": True,
        },
    },
    {
        "name": "xapikey_generate_image",
        "description": (
            "Generate standard or 4K images via POST https://api.x-apikey.com/v1/images/generations "
            "(supports models such as gpt-2.6-flare-4k and gpt-2.6-sunburst-4k). "
            "Optionally writes the decoded image directly to `output_path`."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "Detailed visual prompt describing the image to generate.",
                },
                "model": {
                    "type": "string",
                    "description": "Image model ID (defaults to live recommended_image_4k_model, e.g. gpt-2.6-flare-4k).",
                },
                "size": {
                    "type": "string",
                    "default": "1024x1024",
                    "description": "Image dimensions such as 1024x1024, 1536x864, or 1024x1792.",
                },
                "n": {
                    "type": "integer",
                    "default": 1,
                    "minimum": 1,
                    "maximum": 4,
                    "description": "Number of images to generate.",
                },
                "output_path": {
                    "type": "string",
                    "description": "Optional file path (e.g. ./generated.png) to write the binary image to disk.",
                },
            },
            "required": ["prompt"],
            "additionalProperties": False,
        },
        "annotations": {
            "title": "X-APIKEY 4K Image Generation",
            "readOnlyHint": False,
            "openWorldHint": True,
        },
    },
    {
        "name": "xapikey_xvoice_tts",
        "description": (
            "Synthesize natural speech audio (.mp3) via XVoice Studio (POST https://x-apikey.com/api/xvoice/tts). "
            "Decodes `data.audio_base64`, saves the MP3 file to disk, and returns byte size and output path."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Script text to convert into speech.",
                },
                "voice": {
                    "type": "string",
                    "default": "adam",
                    "description": "XVoice voice identifier (e.g. adam).",
                },
                "output_path": {
                    "type": "string",
                    "description": "Destination .mp3 file path. Defaults to a timestamped .mp3 in the system temp folder.",
                },
            },
            "required": ["text"],
            "additionalProperties": False,
        },
        "annotations": {
            "title": "X-APIKEY XVoice Studio TTS",
            "readOnlyHint": False,
            "openWorldHint": True,
        },
    },
    {
        "name": "xapikey_search_digital_catalog",
        "description": (
            "Search 850+ B2B digital products, software tools, and ComfyUI workflow bundles from "
            "https://x-apikey.com/storefront/api/catalog with automatic policy sanitization."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Optional keyword search across product name, description, and category.",
                },
                "category": {
                    "type": "string",
                    "description": "Optional exact category filter (e.g. ai-tools, comfyui, productivity).",
                },
                "in_stock_only": {
                    "type": "boolean",
                    "default": True,
                    "description": "Return only currently in-stock SKUs.",
                },
                "limit": {
                    "type": "integer",
                    "default": 20,
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum number of matching SKUs to return.",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {
            "title": "Search X-APIKEY Digital Catalog",
            "readOnlyHint": True,
            "openWorldHint": True,
        },
    },
]


# ---------------------------------------------------------------------------
# Tool Implementations
# ---------------------------------------------------------------------------

def _tool_result(payload: dict[str, Any], *, is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(payload, ensure_ascii=False, indent=2),
            }
        ],
        "isError": is_error,
    }


def _call_list_live_models(args: dict[str, Any]) -> dict[str, Any]:
    category = str(args.get("category") or "all").strip().lower()
    if category not in {"all", "chat", "image", "embedding", "decision"}:
        return _tool_result(
            {"error": f"Invalid category '{category}'. Expected one of: all, chat, image, embedding, decision."},
            is_error=True,
        )
    search_q = str(args.get("search") or "").strip().lower()

    catalog = _fetch_live_models_data()
    models = catalog["models"]
    if category != "all":
        models = [m for m in models if m.get("category") == category]
    if search_q:
        models = [
            m
            for m in models
            if search_q in str(m.get("id", "")).lower() or search_q in str(m.get("vendor", "")).lower()
        ]

    return _tool_result(
        {
            "source": catalog["source"],
            "origin": catalog["origin"],
            "api_base": catalog["api_base"],
            "rates": catalog["rates"],
            "pricing_policy": catalog["pricing_policy"],
            "category_filter": category,
            "total_models": len(models),
            "recommended_chat_model": catalog["recommended_chat_model"],
            "recommended_image_4k_model": catalog["recommended_image_4k_model"],
            "models": models,
        }
    )


def _call_chat_completion(args: dict[str, Any]) -> dict[str, Any]:
    api_key = _get_api_key()
    if not api_key:
        return _tool_result(
            {
                "error": "Missing XAPIKEY_API_KEY environment variable.",
                "hint": "Generate a self-serve pay-as-you-go API key at https://x-apikey.com and set XAPIKEY_API_KEY.",
            },
            is_error=True,
        )

    messages_arg = args.get("messages")
    prompt_arg = str(args.get("prompt") or "").strip()
    sys_prompt = str(args.get("system_prompt") or "").strip()

    messages: list[dict[str, str]] = []
    if isinstance(messages_arg, list) and messages_arg:
        for item in messages_arg:
            if isinstance(item, dict) and "role" in item and "content" in item:
                messages.append({"role": str(item["role"]), "content": str(item["content"])})
    elif prompt_arg:
        if sys_prompt:
            messages.append({"role": "system", "content": sys_prompt})
        messages.append({"role": "user", "content": prompt_arg})

    if not messages:
        return _tool_result(
            {"error": "Provide either `prompt` (string) or non-empty `messages` (array)."},
            is_error=True,
        )

    model = str(args.get("model") or "").strip()
    if not model:
        try:
            model = _fetch_live_models_data()["recommended_chat_model"]
        except Exception:
            model = "deepseek-v4.1-flash-1017"

    max_tokens = int(args.get("max_tokens") or 512)
    temperature = float(args.get("temperature") if args.get("temperature") is not None else 0.2)

    url = f"{_get_api_base()}/chat/completions"
    body = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    try:
        resp = _http_request_json(
            url,
            method="POST",
            body=body,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=90,
            retries=2,
        )
        choices = resp.get("choices") or []
        first_msg = (choices[0].get("message") or {}) if choices and isinstance(choices[0], dict) else {}
        finish_reason = choices[0].get("finish_reason") if choices and isinstance(choices[0], dict) else None
        return _tool_result(
            {
                "id": resp.get("id"),
                "model": resp.get("model") or model,
                "requested_model": model,
                "reply": first_msg.get("content", ""),
                "finish_reason": finish_reason,
                "usage": resp.get("usage") or {},
                "endpoint": url,
            }
        )
    except Exception as exc:
        return _tool_result(
            {
                "error": _redact_secret(str(exc), api_key),
                "requested_model": model,
                "endpoint": url,
            },
            is_error=True,
        )


def _call_generate_image(args: dict[str, Any]) -> dict[str, Any]:
    api_key = _get_api_key()
    if not api_key:
        return _tool_result(
            {
                "error": "Missing XAPIKEY_API_KEY environment variable.",
                "hint": "Generate a self-serve pay-as-you-go API key at https://x-apikey.com and set XAPIKEY_API_KEY.",
            },
            is_error=True,
        )

    prompt = str(args.get("prompt") or "").strip()
    if not prompt:
        return _tool_result({"error": "`prompt` is required for image generation."}, is_error=True)

    model = str(args.get("model") or "").strip()
    if not model:
        try:
            model = _fetch_live_models_data()["recommended_image_4k_model"]
        except Exception:
            model = "gpt-2.6-flare-4k"

    size = str(args.get("size") or "1024x1024").strip()
    n = max(1, min(4, int(args.get("n") or 1)))
    output_path_raw = str(args.get("output_path") or "").strip()

    url = f"{_get_api_base()}/images/generations"
    body = {
        "model": model,
        "prompt": prompt,
        "n": n,
        "size": size,
    }
    try:
        resp = _http_request_json(
            url,
            method="POST",
            body=body,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=180,
            retries=2,
        )
        items = resp.get("data") or []
        results_meta: list[dict[str, Any]] = []

        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            b64_data = item.get("b64_json")
            img_url = item.get("url")
            raw_bytes: bytes | None = None

            if isinstance(b64_data, str) and b64_data:
                clean_b64 = b64_data.split(",", 1)[1] if b64_data.startswith("data:") else b64_data
                raw_bytes = base64.b64decode(clean_b64)
            elif isinstance(img_url, str) and img_url and output_path_raw:
                ctx = ssl.create_default_context()
                dl_req = urllib.request.Request(img_url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(dl_req, context=ctx, timeout=120) as dl_resp:
                    raw_bytes = dl_resp.read()

            saved_file: str | None = None
            if output_path_raw and raw_bytes is not None:
                out_p = Path(output_path_raw).expanduser().resolve()
                if len(items) > 1:
                    out_p = out_p.with_name(f"{out_p.stem}_{idx + 1}{out_p.suffix or '.png'}")
                out_p.parent.mkdir(parents=True, exist_ok=True)
                out_p.write_bytes(raw_bytes)
                saved_file = str(out_p)

            meta: dict[str, Any] = {
                "index": idx,
                "url": img_url,
                "has_b64_json": bool(b64_data),
                "bytes": len(raw_bytes) if raw_bytes is not None else None,
                "saved_path": saved_file,
                "revised_prompt": item.get("revised_prompt"),
            }
            if b64_data and not saved_file and not img_url:
                meta["b64_preview_prefix"] = str(b64_data)[:64] + "..."
            results_meta.append(meta)

        return _tool_result(
            {
                "created": resp.get("created"),
                "model": model,
                "size": size,
                "count": len(results_meta),
                "images": results_meta,
                "endpoint": url,
            }
        )
    except Exception as exc:
        return _tool_result(
            {
                "error": _redact_secret(str(exc), api_key),
                "model": model,
                "endpoint": url,
            },
            is_error=True,
        )


def _call_xvoice_tts(args: dict[str, Any]) -> dict[str, Any]:
    api_key = _get_api_key()
    if not api_key:
        return _tool_result(
            {
                "error": "Missing XAPIKEY_API_KEY environment variable.",
                "hint": "Generate a self-serve pay-as-you-go API key at https://x-apikey.com and set XAPIKEY_API_KEY.",
            },
            is_error=True,
        )

    text = str(args.get("text") or "").strip()
    if not text:
        return _tool_result({"error": "`text` is required for XVoice TTS synthesis."}, is_error=True)

    voice = str(args.get("voice") or "adam").strip() or "adam"
    output_path_raw = str(args.get("output_path") or "").strip()
    if output_path_raw:
        dest = Path(output_path_raw).expanduser().resolve()
    else:
        dest = (Path(tempfile.gettempdir()) / f"xvoice_{int(time.time() * 1000)}.mp3").resolve()

    url = f"{ORIGIN}/api/xvoice/tts"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Origin": ORIGIN,
        "Referer": f"{ORIGIN}/xvoice",
    }
    try:
        resp = _http_request_json(
            url,
            method="POST",
            body={"text": text, "voice": voice},
            headers=headers,
            timeout=90,
            retries=2,
        )
        if not isinstance(resp, dict) or not resp.get("success", True):
            msg = resp.get("message") if isinstance(resp, dict) else "Unknown XVoice error"
            return _tool_result(
                {"error": _redact_secret(str(msg), api_key), "voice": voice, "endpoint": url},
                is_error=True,
            )

        data_obj = resp.get("data") if isinstance(resp.get("data"), dict) else resp
        b64_audio = str((data_obj or {}).get("audio_base64") or "")
        if not b64_audio:
            return _tool_result(
                {"error": "XVoice response did not contain `data.audio_base64`.", "endpoint": url},
                is_error=True,
            )
        if b64_audio.startswith("data:"):
            b64_audio = b64_audio.split(",", 1)[1]

        audio_bytes = base64.b64decode(b64_audio)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(audio_bytes)

        return _tool_result(
            {
                "output_path": str(dest),
                "bytes_written": len(audio_bytes),
                "voice": voice,
                "characters": len(text),
                "endpoint": url,
            }
        )
    except Exception as exc:
        return _tool_result(
            {
                "error": _redact_secret(str(exc), api_key),
                "voice": voice,
                "endpoint": url,
            },
            is_error=True,
        )


def _sanitize_sku(prod: dict[str, Any]) -> dict[str, Any]:
    price_vnd = prod.get("sellPrice") if prod.get("sellPrice") is not None else prod.get("price_vnd", prod.get("price", 0))
    return {
        "id": mask_external_text(str(prod.get("publicId") or prod.get("id") or "")),
        "name": mask_external_text(str(prod.get("name") or "")),
        "description": mask_external_text(str(prod.get("description") or "")),
        "category": mask_external_text(str(prod.get("category") or "other")),
        "category_name": mask_external_text(str(prod.get("categoryName") or prod.get("category_name") or "")),
        "price_vnd": price_vnd,
        "price_credit": prod.get("priceCredit") if prod.get("priceCredit") is not None else prod.get("price_credit"),
        "in_stock": bool(prod.get("inStock", prod.get("in_stock", True))),
    }


def _call_search_digital_catalog(args: dict[str, Any]) -> dict[str, Any]:
    query = str(args.get("query") or "").strip().lower()
    category_filter = str(args.get("category") or "").strip().lower()
    in_stock_only = bool(args.get("in_stock_only", True))
    limit = max(1, min(100, int(args.get("limit") or 20)))

    source = "live"
    raw_products: list[dict[str, Any]] = []
    total_catalog_skus = 0
    try:
        payload = _http_request_json(f"{ORIGIN}/storefront/api/catalog", timeout=25, retries=2)
        prods = payload.get("products") if isinstance(payload, dict) else []
        if isinstance(prods, list):
            raw_products = [p for p in prods if isinstance(p, dict)]
            total_catalog_skus = len(raw_products)
    except Exception:
        source = "snapshot_fallback"
        snap = _load_bundled_snapshot() or {}
        store = snap.get("storefront") or {}
        raw_products = [p for p in (store.get("sample_skus") or []) if isinstance(p, dict)]
        total_catalog_skus = int(store.get("total_skus") or len(raw_products))

    matched: list[dict[str, Any]] = []
    for prod in raw_products:
        clean = _sanitize_sku(prod)
        if in_stock_only and not clean["in_stock"]:
            continue
        if category_filter and clean["category"].lower() != category_filter:
            continue
        if query:
            haystack = f"{clean['id']} {clean['name']} {clean['description']} {clean['category']} {clean['category_name']}".lower()
            if query not in haystack:
                continue
        matched.append(clean)

    return _tool_result(
        {
            "source": source,
            "storefront_url": f"{ORIGIN}/storefront",
            "total_catalog_skus": total_catalog_skus,
            "total_matches": len(matched),
            "returned": len(matched[:limit]),
            "products": matched[:limit],
        }
    )


TOOL_DISPATCH = {
    "xapikey_list_live_models": _call_list_live_models,
    "xapikey_chat_completion": _call_chat_completion,
    "xapikey_generate_image": _call_generate_image,
    "xapikey_xvoice_tts": _call_xvoice_tts,
    "xapikey_search_digital_catalog": _call_search_digital_catalog,
}


# ---------------------------------------------------------------------------
# JSON-RPC 2.0 Request Router & Dual-Framing Stdio Loop
# ---------------------------------------------------------------------------

def _jsonrpc_result(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id: Any, code: int, message: str, data: Any = None) -> dict[str, Any]:
    err: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": err}


def handle_rpc_message(msg: Any) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request/notification dict."""
    if not isinstance(msg, dict):
        return _jsonrpc_error(None, -32600, "Invalid Request: expected JSON object.")

    method = msg.get("method")
    has_id = "id" in msg
    req_id = msg.get("id")
    params = msg.get("params") if isinstance(msg.get("params"), dict) else {}

    # Notifications (no "id" key) MUST NOT produce a response per JSON-RPC 2.0
    if not has_id:
        return None

    if not isinstance(method, str):
        return _jsonrpc_error(req_id, -32600, "Invalid Request: missing string `method`.")

    if method == "initialize":
        client_ver = str(params.get("protocolVersion") or "").strip()
        negotiated = client_ver if client_ver in SUPPORTED_PROTOCOLS else DEFAULT_PROTOCOL
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": negotiated,
                "capabilities": {
                    "tools": {"listChanged": False},
                },
                "serverInfo": {
                    "name": SERVER_NAME,
                    "version": __version__,
                },
                "instructions": (
                    "Official MCP Server for X-APIKEY (https://x-apikey.com). "
                    "Use xapikey_list_live_models and xapikey_search_digital_catalog without an API key; "
                    "set XAPIKEY_API_KEY for xapikey_chat_completion, xapikey_generate_image, and xapikey_xvoice_tts."
                ),
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": TOOLS})

    if method == "resources/list":
        return _jsonrpc_result(req_id, {"resources": []})

    if method == "prompts/list":
        return _jsonrpc_result(req_id, {"prompts": []})

    if method == "tools/call":
        tool_name = str(params.get("name") or "").strip()
        raw_args = params.get("arguments")
        if raw_args is None:
            tool_args: dict[str, Any] = {}
        elif isinstance(raw_args, dict):
            tool_args = raw_args
        else:
            return _jsonrpc_error(req_id, -32602, "Invalid params: `arguments` must be an object.")

        handler = TOOL_DISPATCH.get(tool_name)
        if handler is None:
            return _jsonrpc_error(req_id, -32602, f"Unknown tool: {tool_name}")

        try:
            result = handler(tool_args)
            return _jsonrpc_result(req_id, result)
        except Exception as exc:
            return _jsonrpc_result(
                req_id,
                _tool_result(
                    {"error": _redact_secret(str(exc), _get_api_key())},
                    is_error=True,
                ),
            )

    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def _read_next_message(stream) -> tuple[Any, str] | None:
    """
    Read next JSON-RPC payload from binary stdin stream.
    Auto-detects:
      - `newline`: newline-delimited JSON (MCP 2024-11-05 / 2025-03-26 stdio standard)
      - `content-length`: `Content-Length: <N>\\r\\n\\r\\n<body bytes>` fallback
    Returns (parsed_json, framing_mode) or None on EOF.
    """
    while True:
        line = stream.readline()
        if not line:
            return None
        stripped = line.strip()
        if not stripped:
            continue

        if stripped.lower().startswith(b"content-length:"):
            parts = stripped.split(b":", 1)
            length = int(parts[1].strip())
            # Consume remaining headers until empty line
            while True:
                hdr = stream.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            body = b""
            while len(body) < length:
                chunk = stream.read(length - len(body))
                if not chunk:
                    break
                body += chunk
            return json.loads(body.decode("utf-8")), "content-length"

        return json.loads(stripped.decode("utf-8")), "newline"


def _write_message(stream, payload: Any, framing: str) -> None:
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if framing == "content-length":
        header = f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii")
        stream.write(header)
        stream.write(encoded)
    else:
        stream.write(encoded + b"\n")
    stream.flush()


def main() -> int:
    if "--version" in sys.argv:
        print(f"{SERVER_NAME} {__version__}")
        return 0
    if "--help" in sys.argv or "-h" in sys.argv:
        print(
            f"{SERVER_NAME} v{__version__} — Official MCP stdio server for https://x-apikey.com\n"
            "Run via an MCP client over stdio. Set XAPIKEY_API_KEY for generation tools."
        )
        return 0

    in_stream = sys.stdin.buffer
    out_stream = sys.stdout.buffer

    while True:
        try:
            item = _read_next_message(in_stream)
        except json.JSONDecodeError as exc:
            _write_message(
                out_stream,
                _jsonrpc_error(None, -32700, f"Parse error: {exc}"),
                "newline",
            )
            continue
        except KeyboardInterrupt:
            break

        if item is None:
            break

        msg, framing = item
        if isinstance(msg, list):
            responses = [r for sub in msg if (r := handle_rpc_message(sub)) is not None]
            if responses:
                _write_message(out_stream, responses, framing)
        else:
            resp = handle_rpc_message(msg)
            if resp is not None:
                _write_message(out_stream, resp, framing)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
