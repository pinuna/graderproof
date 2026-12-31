"""Reference solution for h04."""


def mean_reading(values):
    if not values:
        return 0.0
    return round(sum(values) / len(values), 6)
