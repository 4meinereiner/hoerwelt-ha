"""Wire contract for short, explicitly authorized parent speech."""
import asyncio
import hashlib
import hmac
import json
import re
import time
from uuid import uuid4

from homeassistant.components import mqtt
from homeassistant.core import callback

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


def pairing_proof(prefix, key, request_id):
    """Authenticate an Android acknowledgement separately from the command."""
    framed = "\n".join(("hoerwelt-announcement-pairing-v1", prefix, request_id))
    return hmac.new(bytes.fromhex(key), framed.encode("utf-8"), hashlib.sha256).hexdigest()


async def verify_pairing(hass, prefix, key):
    """Send a short test and accept only a fresh authenticated acknowledgement."""
    order = signed_order(prefix, "speak", key, text="Hörwelt-Testdurchsage.", volume=25)
    expected = pairing_proof(prefix, key, order["id"])
    result = asyncio.Event()

    @callback
    def receive(message):
        if message.retain or not isinstance(message.payload, str) or len(message.payload) > 1024:
            return
        try:
            data = json.loads(message.payload)
        except (ValueError, RecursionError):
            return
        if not isinstance(data, dict) or data.get("id") != order["id"] or data.get("status") != "received":
            return
        proof = data.get("pairing_proof")
        if isinstance(proof, str) and KEY.fullmatch(proof) and hmac.compare_digest(expected, proof):
            result.set()

    async with asyncio.timeout(8):
        cancel = await mqtt.async_subscribe(hass, f"{prefix}/announcement/status", receive, qos=1)
        try:
            await mqtt.async_publish(hass, f"{prefix}/set/announcement/speak", json.dumps(order), qos=1, retain=False)
            await result.wait()
        finally:
            cancel()
