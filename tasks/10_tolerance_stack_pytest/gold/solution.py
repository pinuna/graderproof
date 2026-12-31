"""Reference solution for task 10."""

def stack_tolerance(tolerances):
    return round(sum(abs(float(t)) for t in tolerances), 4)
