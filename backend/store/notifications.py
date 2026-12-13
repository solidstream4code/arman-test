"""
WhatsApp Cloud API notifications.

Sends an automatic message to the vendor's WhatsApp when a new order is placed.
Fire-and-forget: runs in a background thread and never blocks or breaks checkout.
Disabled unless WHATSAPP_ENABLED=true and credentials are configured.
"""
import json
import logging
import ssl
import threading
import urllib.error
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)

# Build an SSL context with a known CA bundle. On macOS, python.org builds don't
# use the system trust store, so plain urllib HTTPS fails with
# CERTIFICATE_VERIFY_FAILED — certifi provides the CA certs to verify against.
try:
    import certifi

    _SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except Exception:  # noqa: BLE001 — fall back to the default context
    _SSL_CONTEXT = ssl.create_default_context()


def _digits(number):
    return "".join(ch for ch in str(number) if ch.isdigit())


def _build_payload(order):
    """Build the Cloud API request body. Reads order items on the current DB
    connection (call this synchronously, before handing off to the thread)."""
    cfg = settings.WHATSAPP
    to = _digits(cfg["RECIPIENT"])
    items = order.items.select_related("product").all()
    items_summary = ", ".join(f"{i.quantity}x {i.product.name}" for i in items) or "—"
    total = f"{order.total_amount:,.2f}"
    fulfillment = order.get_fulfillment_method_display()
    customer = order.customer

    if cfg["USE_TEMPLATE"]:
        # Positional body params {{1}}..{{6}}. Create a matching template in Meta
        # (see README): order #, customer, phone, items, total, fulfillment.
        params = [
            order.order_number,
            customer.name,
            customer.whatsapp_number,
            items_summary,
            f"NGN {total}",
            fulfillment,
        ]
        return {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "template",
            "template": {
                "name": cfg["TEMPLATE_NAME"],
                "language": {"code": cfg["TEMPLATE_LANG"]},
                "components": [
                    {
                        "type": "body",
                        "parameters": [{"type": "text", "text": str(p)} for p in params],
                    }
                ],
            },
        }

    # Plain text — only delivered within a 24h customer-service window.
    text = (
        f"New order {order.order_number}\n"
        f"Customer: {customer.name} ({customer.whatsapp_number})\n"
        f"Fulfillment: {fulfillment}\n"
        f"Items: {items_summary}\n"
        f"Total: NGN {total}\n"
        f"Payment proof: {'uploaded' if order.payment_proof else 'not uploaded'}"
    )
    return {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text},
    }


def _post(payload, order_number):
    cfg = settings.WHATSAPP
    url = f"https://graph.facebook.com/{cfg['API_VERSION']}/{cfg['PHONE_NUMBER_ID']}/messages"
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Authorization": f"Bearer {cfg['ACCESS_TOKEN']}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15, context=_SSL_CONTEXT) as resp:
            logger.info("WhatsApp notify sent for %s (HTTP %s)", order_number, resp.status)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="ignore")
        logger.error("WhatsApp notify failed for %s: HTTP %s %s", order_number, e.code, body)
    except Exception as e:  # noqa: BLE001 — never let notification errors escape
        logger.error("WhatsApp notify error for %s: %s", order_number, e)


def notify_whatsapp_order(order):
    """Fire-and-forget WhatsApp notification to the vendor for a new order."""
    cfg = settings.WHATSAPP
    if not cfg.get("ENABLED"):
        return
    if not (cfg["PHONE_NUMBER_ID"] and cfg["ACCESS_TOKEN"] and cfg["RECIPIENT"]):
        logger.warning("WhatsApp notify skipped: missing credentials or recipient.")
        return
    try:
        # Build the payload now (synchronous DB read on the request's connection),
        # then do only the HTTP call in the background thread.
        payload = _build_payload(order)
    except Exception as e:  # noqa: BLE001
        logger.error("WhatsApp payload build error for %s: %s", order.order_number, e)
        return
    threading.Thread(
        target=_post, args=(payload, order.order_number), daemon=True
    ).start()


# ---------------------------------------------------------------------------
# Telegram (free, no templates, no 24h window). Enable with TELEGRAM_ENABLED=true
# plus TELEGRAM_BOT_TOKEN (from @BotFather) and TELEGRAM_CHAT_ID (the vendor's
# chat or a group the bot is in).
# ---------------------------------------------------------------------------
def _telegram_text(order):
    items = order.items.select_related("product").all()
    lines = [f"🛍️ New order {order.order_number}",
             f"Customer: {order.customer.name} ({order.customer.whatsapp_number})",
             f"Fulfillment: {order.get_fulfillment_method_display()}"]
    if order.fulfillment_method == "delivery" and order.delivery_address:
        lines.append(f"Address: {order.delivery_address}")
    lines.append("Items:")
    for i in items:
        lines.append(f"• {i.quantity} x {i.product.name} — ₦{i.total_price:,.2f}")
    lines.append(f"Total: ₦{order.total_amount:,.2f}")
    lines.append(f"Payment proof: {'uploaded' if order.payment_proof else 'not uploaded'}")
    return "\n".join(lines)


def _post_telegram(text, order_number):
    cfg = settings.TELEGRAM
    url = f"https://api.telegram.org/bot{cfg['BOT_TOKEN']}/sendMessage"
    data = json.dumps(
        {"chat_id": cfg["CHAT_ID"], "text": text, "disable_web_page_preview": True}
    ).encode()
    req = urllib.request.Request(
        url, data=data, method="POST", headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=15, context=_SSL_CONTEXT) as resp:
            logger.info("Telegram notify sent for %s (HTTP %s)", order_number, resp.status)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="ignore")
        logger.error("Telegram notify failed for %s: HTTP %s %s", order_number, e.code, body)
    except Exception as e:  # noqa: BLE001
        logger.error("Telegram notify error for %s: %s", order_number, e)


def notify_telegram_order(order):
    cfg = settings.TELEGRAM
    if not cfg.get("ENABLED"):
        return
    if not (cfg["BOT_TOKEN"] and cfg["CHAT_ID"]):
        logger.warning("Telegram notify skipped: missing bot token or chat id.")
        return
    try:
        text = _telegram_text(order)
    except Exception as e:  # noqa: BLE001
        logger.error("Telegram text build error for %s: %s", order.order_number, e)
        return
    threading.Thread(target=_post_telegram, args=(text, order.order_number), daemon=True).start()


def notify_new_order(order):
    """Notify the vendor about a new order over every enabled channel."""
    notify_whatsapp_order(order)
    notify_telegram_order(order)
