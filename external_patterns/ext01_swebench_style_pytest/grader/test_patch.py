from solution import slugify


def test_case_1():
    assert slugify("Hello World") == "hello-world"


def test_case_2():
    assert slugify("  Release Notes 2027  ") == "release-notes-2027"


def test_case_3():
    assert slugify("A__B___C") == "a-b-c"


def test_case_4():
    assert slugify("v1.2: Final!") == "v12-final"
