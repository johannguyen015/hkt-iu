from nesting_core.strategies.par_strip import planThreads


def test_plan_threads_follows_the_user_rule():
    assert planThreads(2, 3) == []
    assert planThreads(4, 3) == [1, 3]
    assert planThreads(6, 3) == [1, 5]
    assert planThreads(8, 3) == [1, 4, 3]
    assert planThreads(12, 3) == [1, 4, 4, 3]
    assert planThreads(16, 3) == [1, 5, 5, 5]
    assert planThreads(12, 1) == [1, 11]
