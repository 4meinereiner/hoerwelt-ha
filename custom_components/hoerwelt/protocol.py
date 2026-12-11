"""Pure validators shared by the adapter and local contract fixtures."""

import json
import math
import re


def device_id(prefix: str) -> str:
    if len(prefix) > 350 or any(c in prefix for c in ("#", "+", "\x00")):
        raise ValueError("Invalid MQTT prefix")
    levels = prefix.split("/")
    if len(levels) < 2 or any(not part for part in levels):
        raise ValueError("Missing MQTT prefix")
    match = re.fullmatch(r"hoerwelt-([A-Fa-f0-9]{16}_hw03(?:_test)?|[A-Fa-f0-9-]{36}_hw03(?:_test)?)", levels[-1])
    if not match:
        raise ValueError("Missing Hörwelt device identifier")
    return match.group(1)


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def _invalid_constant(_value):
    raise ValueError("Non-finite JSON constant")


def decode(payload: str) -> dict:
    if not isinstance(payload, str) or len(payload) > 32768:
        return {}
    try:
        data = json.loads(payload, object_pairs_hook=_unique_fields, parse_constant=_invalid_constant)
    except (ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def number(value, lower=0, upper=math.inf):
    if type(value) not in (int, float):
        return None
    try:
        return value if math.isfinite(value) and lower <= value <= upper else None
    except OverflowError:
        return None


def seconds(value):
    valid = number(value)
    return valid / 1000 if valid is not None else None


ANDROID_ACTIONS = {"stop": 1, "pause": 2, "play": 4, "previous": 16, "next": 32, "seek": 256}


def can_dispatch(snapshot, action):
    actions = snapshot.get("supported_actions")
    return (
        snapshot.get("allow_control") is True
        and type(actions) is int and actions >= 0
        and bool(actions & ANDROID_ACTIONS[action])
        and (action in ("pause", "stop") or snapshot.get("play_allowed") is True)
    )
