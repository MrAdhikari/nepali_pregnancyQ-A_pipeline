from src.search import contains_pattern


def test_contains_pattern_escapes_like_wildcards():
    assert contains_pattern("pregnancy_50%!") == "%pregnancy!_50!%!!%"
