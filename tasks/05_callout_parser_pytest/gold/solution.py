"""Reference solution for task 05."""
import re

_CALL = re.compile(r"^\s*(?:(?P<count>\d+)\s*X\s*)?(?:Ø|\u2300|DIA\s*)?(?P<dia>\d+(?:\.\d+)?)(?P<rest>.*)$")


def parse_callout(text: str) -> dict:
    m = _CALL.match(text.strip())
    if not m:
        raise ValueError(f"cannot parse callout: {text!r}")
    count = int(m.group("count")) if m.group("count") else 1
    return {
        "count": count,
        "diameter_mm": float(m.group("dia")),
        "thru": "THRU" in m.group("rest").upper(),
    }
