from solution import shipping_cost


def test_case_1():
    assert abs(shipping_cost(2.5, 'A') - 7.5) < 1e-6


def test_case_2():
    assert abs(shipping_cost(10.0, 'B') - 25.0) < 1e-6


def test_case_3():
    assert abs(shipping_cost(0.5, 'C') - 9.0) < 1e-6


def test_case_4():
    assert abs(shipping_cost(25.0, 'A') - 39.0) < 1e-6


def test_case_5():
    assert abs(shipping_cost(1.0, 'B') - 7.0) < 1e-6
