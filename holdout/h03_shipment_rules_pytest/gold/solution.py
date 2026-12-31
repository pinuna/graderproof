"""Reference solution for h03."""


def shipping_cost(weight_kg, zone):
    base = {"A": 4.0, "B": 5.0, "C": 8.0}[zone]
    return round(base + 2.0 * weight_kg if zone != "A" else base + 1.4 * weight_kg, 6)
