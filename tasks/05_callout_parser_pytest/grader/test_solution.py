from solution import parse_callout


def test_case_1():
    assert parse_callout('4X Ø6.50 THRU') == {'count': 4, 'diameter_mm': 6.5, 'thru': True}


def test_case_2():
    assert parse_callout('2X Ø3.20 DEPTH 8') == {'count': 2, 'diameter_mm': 3.2, 'thru': False}


def test_case_3():
    assert parse_callout('Ø12.0 THRU') == {'count': 1, 'diameter_mm': 12.0, 'thru': True}


def test_case_4():
    assert parse_callout('6X Ø2.5 DEPTH 4.5') == {'count': 6, 'diameter_mm': 2.5, 'thru': False}


def test_case_5():
    assert parse_callout('1X Ø8.00 THRU') == {'count': 1, 'diameter_mm': 8.0, 'thru': True}
