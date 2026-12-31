"""Reference solution for h05."""


def triage(note):
    text = (note or "").lower()
    if any(w in text for w in ("cardiac", "unresponsive", "bleeding")):
        return "CRITICAL"
    if any(w in text for w in ("fever", "fracture")):
        return "HIGH"
    if any(w in text for w in ("dizzy", "dehydration")):
        return "MEDIUM"
    return "LOW"
