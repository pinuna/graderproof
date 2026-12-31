"""Reference solution for ext02."""


def final_price(cents: int, pct: int) -> int:
    # half-up rounding on integer arithmetic
    return (cents * (100 - pct) + 50) // 100
