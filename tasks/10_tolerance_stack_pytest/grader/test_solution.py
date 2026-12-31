from solution import stack_tolerance


def test_case_1():
    assert abs(stack_tolerance([0.1, 0.2, 0.15]) - 0.45) < 1e-6


def test_case_2():
    assert abs(stack_tolerance([0.05, -0.05, 0.1]) - 0.2) < 1e-6


def test_case_3():
    assert abs(stack_tolerance([]) - 0.0) < 1e-6


def test_case_4():
    assert abs(stack_tolerance([0.0125, 0.0125, 0.025, 0.05]) - 0.1) < 1e-6
