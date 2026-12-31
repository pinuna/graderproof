"""Reference solution for task 07."""

def classify_defect(note: str) -> str:
    text = note.lower()
    if "crack" in text or "fracture" in text:
        return "CRACK"
    if "porosity" in text or "pinhole" in text:
        return "POROSITY"
    if "dent" in text:
        return "DENT"
    if "scratch" in text or "scuff" in text:
        return "SCRATCH"
    return "NONE"
