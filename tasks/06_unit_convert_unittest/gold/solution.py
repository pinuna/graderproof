"""Reference solution for task 06."""
_FACTORS = {"mm": 1.0, "cm": 10.0, "in": 25.4, "ft": 304.8}


def convert(value: float, unit: str) -> float:
    if unit not in _FACTORS:
        raise ValueError(f"unknown unit: {unit!r}")
    return value / _FACTORS[unit]
