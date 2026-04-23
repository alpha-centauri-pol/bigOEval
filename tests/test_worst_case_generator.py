from __future__ import annotations

from bigobench.worst_case_generator import available_categories, factory, worst_case


def test_sorting_is_reverse_sorted():
    arr = worst_case("sorting", 10)
    assert arr == sorted(arr, reverse=True)


def test_graph_is_dense():
    g = worst_case("graph", 5)
    assert len(g) == 5
    assert all(len(row) == 4 for row in g)


def test_search_target_absent():
    inp = worst_case("search", 100)
    assert inp["target"] not in inp["nums"]


def test_factory_returns_callable_by_size():
    f = factory("sorting")
    assert f(20) == list(range(20, 0, -1))


def test_all_categories_produce_inputs():
    for cat in available_categories():
        val = worst_case(cat, 8)
        assert val is not None
