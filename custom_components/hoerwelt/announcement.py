"""Wire contract for short, explicitly authorized parent speech."""
import hashlib
import hmac
import re
import time
from uuid import uuid4

KEY = re.compile(r"[0-9a-f]{64}")
ID = re.compile(r"[0-9a-f]{32}")
STATES = {"received", "started", "completed", "failed", "cancelled"}


def signed_order(prefix, action, key, *, text="", volume=0, beep=False, now=None, request_id=None):
    if not isinstance(key, str) or not KEY.fullmatch(key):
        raise ValueError("No device-specific announcement key")
    if type(beep) is not bool or type(volume) is not int or not 0 <= volume <= 100:
        raise ValueError("Invalid announcement options")
    if action == "speak":
        if not isinstance(text, str) or not text.strip() or len(text.encode("utf-16-le")) // 2 > 420:
            raise ValueError("Expected 1–420 characters")
    elif action != "stop" or text or volume or beep:
        raise ValueError("Invalid announcement action")
    identifier = request_id or uuid4().hex
    if not ID.fullmatch(identifier):
        raise ValueError("Invalid request ID")
    expires = (int(time.time() * 1000) if now is None else now) + 25_000
    framed = "\n".join(("hoerwelt-announcement-v1", prefix, action, identifier, str(expires),
                        str(volume), "1" if beep else "0", text))
    signature = hmac.new(bytes.fromhex(key), framed.encode("utf-8"), hashlib.sha256).hexdigest()
    return dict(id=identifier, expires_ms=expires, volume=volume, beep=beep, text=text, signature=signature)
