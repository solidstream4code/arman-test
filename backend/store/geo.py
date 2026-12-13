"""IP geolocation for visits — uses the free ip-api.com service in a background
thread, and reuses a prior lookup for the same IP to avoid repeat calls."""
import ipaddress
import json
import logging
import threading
import urllib.request

logger = logging.getLogger(__name__)

# Cap how many geolocation lookups can run at once. Each thread opens its own DB
# connection + an outbound HTTP call; under a crawler flood an unbounded number
# of them would exhaust memory and Postgres connections ("too many clients").
# Extra visits simply skip geo (they still get recorded) rather than pile up.
_GEO_SEMAPHORE = threading.BoundedSemaphore(4)


def is_public_ip(ip):
    try:
        addr = ipaddress.ip_address(ip)
        return not (addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved)
    except ValueError:
        return False


def get_client_ip(request):
    xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def _lookup(ip):
    url = f"http://ip-api.com/json/{ip}?fields=status,country,regionName,city,lat,lon"
    with urllib.request.urlopen(url, timeout=8) as resp:
        return json.loads(resp.read().decode())


def _geolocate(visit_id, ip):
    from django.db import connection
    from .models import Visit

    try:
        # Reuse a previous successful lookup for this IP (cuts API calls + rate limits).
        prior = (
            Visit.objects.filter(ip_address=ip, latitude__isnull=False)
            .exclude(pk=visit_id)
            .first()
        )
        if prior:
            data = {
                "country": prior.country,
                "region": prior.region,
                "city": prior.city,
                "lat": prior.latitude,
                "lon": prior.longitude,
            }
        else:
            res = _lookup(ip)
            if res.get("status") != "success":
                return
            data = {
                "country": res.get("country", ""),
                "region": res.get("regionName", ""),
                "city": res.get("city", ""),
                "lat": res.get("lat"),
                "lon": res.get("lon"),
            }
        Visit.objects.filter(pk=visit_id).update(
            country=data["country"],
            region=data["region"],
            city=data["city"],
            latitude=data["lat"],
            longitude=data["lon"],
        )
    except Exception as e:  # noqa: BLE001 — never let geo errors surface
        logger.warning("Geo lookup failed for %s: %s", ip, e)
    finally:
        # Release this thread's DB connection promptly so connections don't
        # accumulate on the Postgres server.
        connection.close()


def geolocate_visit_async(visit_id, ip):
    # Skip if too many geo lookups are already in flight — protects memory and
    # the DB connection pool. release() happens in the worker's finally block.
    if not _GEO_SEMAPHORE.acquire(blocking=False):
        return

    def _run():
        try:
            _geolocate(visit_id, ip)
        finally:
            _GEO_SEMAPHORE.release()

    threading.Thread(target=_run, daemon=True).start()
