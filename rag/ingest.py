"""Build the knowledge base: pull products from the store API, embed, upsert.

Runs at startup and on demand via /reindex. Only public (active + visible)
products are returned by the store API, so hidden/archived items never leak in.
"""
import logging
import re

import httpx

import config
import vectorstore

log = logging.getLogger("assistant.ingest")


def _strip_html(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def _abs_media(path):
    if not path:
        return ""
    if path.startswith("http"):
        return path
    return f"{config.STORE_API_URL}{path}"


def fetch_products():
    """Fetch every public product, following pagination."""
    items = []
    url = f"{config.STORE_API_URL}/api/products/"
    params = {"page_size": 1000}
    with httpx.Client(timeout=30) as cx:
        while url:
            r = cx.get(url, params=params)
            r.raise_for_status()
            data = r.json()
            items.extend(data.get("results", data if isinstance(data, list) else []))
            url = data.get("next") if isinstance(data, dict) else None
            params = None  # `next` already carries the query string
    return items


def _doc_text(p):
    """The text we embed for a product: name, category and clean description."""
    parts = [p.get("name", "")]
    if p.get("category_name"):
        parts.append(f"Category: {p['category_name']}")
    desc = _strip_html(p.get("description", ""))
    if desc:
        parts.append(desc)
    return ". ".join(part for part in parts if part)


def _row(p):
    price = p.get("current_price") or p.get("selling_price") or 0
    return {
        "product_id": int(p.get("id")),
        "name": p.get("name", ""),
        "category": p.get("category_name", "") or "",
        "description": _strip_html(p.get("description", ""))[:2000],
        "price": float(price),
        "image": _abs_media(p.get("image", "")),
        "in_stock": not p.get("is_out_of_stock", False),
        "on_discount": bool(p.get("is_on_discount", False)),
    }


def build_index():
    products = fetch_products()
    if not products:
        log.warning("No products returned from store API.")
        vectorstore.reindex([])
        return 0
    # Each row carries its metadata plus "_text" (what gets embedded). The
    # vector backend owns embedding — Upstash does it server-side, so nothing
    # heavy runs here.
    rows = [{**_row(p), "_text": _doc_text(p)} for p in products]
    log.info("Indexing %d products ...", len(rows))
    n = vectorstore.reindex(rows)
    log.info("Knowledge base built: %d products.", n)
    return n
