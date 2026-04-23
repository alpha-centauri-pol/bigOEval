from bigobench.optimizer import suggest


def test_suggest_sorting_quadratic():
    s = suggest("sorting", "O(n^2)")
    assert s.should_optimize
    assert s.suggested == "O(n log n)"


def test_suggest_search_linear():
    s = suggest("search", "O(n)")
    assert s.should_optimize
    assert s.suggested == "O(log n)"


def test_no_suggestion_when_already_linear():
    s = suggest("hashing", "O(n)")
    assert not s.should_optimize
