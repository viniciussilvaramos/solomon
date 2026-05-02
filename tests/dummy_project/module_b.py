from tests.dummy_project.module_a import Alpha, foo

def test_function():
    a = Alpha()
    res1 = a.method_a()
    res2 = foo()
    return res1, res2