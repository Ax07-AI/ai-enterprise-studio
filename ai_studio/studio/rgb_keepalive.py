"""Opt-in de qualification : HTTP/1.1 seulement pour les réponses sample RGB valides."""
from contextlib import contextmanager
import re
from threading import Lock

IDLE_SECONDS = 3
MAX_RESPONSES = 128
_STATS_LOCK = Lock()


def eligible(handler, sampled, sid):
    # Le caller sample a déjà consommé exactement le corps JSON et vérifié
    # propriétaire, révision, position et intégrité RGB. Aucun accès alternatif.
    if not sampled or not getattr(handler.server, "native_rgb_keepalive", False):
        return False
    if (handler.command != "POST" or handler.request_version != "HTTP/1.1"
            or handler.protocol_version != "HTTP/1.0"
            or handler.path != f"/api/studio-edit/native-monitor/{sid}/sample"):
        return False
    headers = handler.headers
    if headers.defects:
        return False
    lengths = headers.get_all("Content-Length") or []
    if (len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,10}", lengths[0])
            or not 0 < int(lengths[0]) <= 100_000):
        return False
    if any(headers.get_all(name) for name in
           ("Transfer-Encoding", "Expect", "Upgrade", "Proxy-Connection")):
        return False
    connections = headers.get_all("Connection") or []
    if connections and (len(connections) != 1 or connections[0].strip().lower() != "keep-alive"):
        return False
    return getattr(handler, "_rgb_responses", 0) < MAX_RESPONSES - 1


@contextmanager
def sample_keepalive(handler, sampled, sid):
    """Le writer annonce keep-alive mais ne réouvre qu'après le corps complet."""
    if not eligible(handler, sampled, sid):
        yield
        return
    original = handler.protocol_version
    handler.protocol_version = "HTTP/1.1"
    handler.close_connection = True
    try:
        yield
        handler.connection.settimeout(IDLE_SECONDS)
        count = getattr(handler, "_rgb_responses", 0)
        handler._rgb_responses = count + 1
        stats = getattr(handler.server, "native_rgb_keepalive_stats", None)
        if stats is not None:
            with _STATS_LOCK:
                stats["persistent_responses"] += 1
                if count:
                    stats["reused_responses"] += 1
        handler._rgb_idle = True
        handler.close_connection = False
    except BaseException:
        handler.close_connection = True
        raise
    finally:
        handler.protocol_version = original
